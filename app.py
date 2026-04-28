# import subprocess

from flask import Flask, request, jsonify, send_from_directory,send_file
from flask_cors import CORS
import os
import logging
import time
from datetime import datetime

from docker_runner import run_docker_task,run_docker_task_pisnp

from license_validator import validate_license


# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder="static", static_url_path='')

CORS(app)  # 允许所有来源的跨域请求


@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')


# 测试接口是否连通
@app.route('/test', methods=['POST'])
def hello_world():
    # 获取请求数据
    data = request.get_json()
    # 获取文件路径参数
    folderPath = data.get('folderPath')
    format = data.get('format')
    service = data.get('service')

    print(folderPath, format, service)

    return jsonify({
        'status': 'success',
        'message': '测试成功',
        # 'folderPath': folderPath,
        'timestamp': datetime.now().isoformat()
    }), 200


# 接收文件路径参数，调用Docker镜像处理任务（fastq转vcf、系谱、单倍群、线粒体比对）
@app.route('/api/process', methods=['POST'])
def process_file():
    try:
        # 获取请求数据
        data = request.get_json()

        if not data:
            return jsonify({
                'status': 'error',
                'message': '请求数据不能为空',
                'timestamp': datetime.now().isoformat()
            }), 400

        # 获取文件路径参数
        folderPath = data.get('folderPath')
        # 获取输入文件的格式（fastq/vcf）
        format = data.get('format')
        # 选择的分析类型（['kinship', 'rCRS', 'haplogrouper']）
        service = data.get('service')

        # 判断是否缺少参数
        required_params = ['folderPath', 'format', 'service']
        missing = [p for p in required_params if not data.get(p)]
        # []代表false
        if missing:
            return jsonify({
                'status': 'error',
                'message': "缺少必要参数",
                'timestamp': datetime.now().isoformat()
            }), 400

        # 检查文件路径是否存在
        # if not os.path.exists(folderPath):
        #     return jsonify({
        #         'status': 'error',
        #         'message': f'文件路径不存在: {folderPath}',
        #         'timestamp': datetime.now().isoformat()
        #     }), 400

        # 使用容器内路径
        host_path = "/workspace"

        # license文件所在位置
        license_file = os.path.join(host_path, "license.json")
        # 公钥文件所在位置
        public_key_file = os.path.join(host_path, "public_key.pem")

        # 校验license
        result1, status1 = validate_license(license_file, public_key_file)

        status_code = 200 if status1 == "success" else 500

        # 校验通过
        if status1== "success":
            # 设置生成的报告名称
            # 文件名带时间戳
            ts = time.strftime("%Y%m%d_%H%M%S")
            report_name = f"report_{ts}.docx"

            # 执行docker镜像
            result, status = run_docker_task(folderPath, format, service,report_name)

            # 根据 status 动态设置 HTTP 状态码
            http_code = 200 if status == "success" else 500

            return jsonify({
                "status": status,
                "message": result,
                'timestamp': datetime.now().isoformat()
            }), http_code
        else:
            return jsonify({
                "status": status1,  # "success" 或 "error"
                "message": result1,
                'timestamp': datetime.now().isoformat()
            }), status_code

    except Exception as e:
        logger.error(f"发生错误: {e}")
        return jsonify({
            'status': 'error',
            'message': f'服务器内部错误: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

# 色素判断
@app.route('/api/pisnp', methods=['POST'])
def process_pisnp():
    try:
        # 获取请求数据
        data = request.get_json()

        # print("请求数据:", data)

        if not data:
            return jsonify({
                'status': 'error',
                'message': '请求数据不能为空',
                'timestamp': datetime.now().isoformat()
            }), 400

        # 获取文件路径参数
        folderPath = data.get('folderPath')

        fileName = data.get('fileName')

        # 使用容器内路径
        host_path = "/workspace"

        # license文件所在位置
        license_file = os.path.join(host_path, "license.json")
        # 公钥文件所在位置
        public_key_file = os.path.join(host_path, "public_key.pem")

        # 校验license
        result1, status1 = validate_license(license_file, public_key_file)

        status_code = 200 if status1 == "success" else 500

        # 校验通过
        if status1== "success":
            # 设置生成的报告名称
            # 文件名带时间戳
            ts = time.strftime("%Y%m%d_%H%M%S")
            report_name = f"report_{ts}.docx"

            # 执行docker镜像
            result, status = run_docker_task_pisnp(folderPath, fileName,report_name)

            # 根据 status 动态设置 HTTP 状态码
            http_code = 200 if status == "success" else 500

            return jsonify({
                "status": status,
                "message": result,
                'timestamp': datetime.now().isoformat()
            }), http_code
        else:
            return jsonify({
                "status": status1,  # "success" 或 "error"
                "message": result1,
                'timestamp': datetime.now().isoformat()
            }), status_code

    except Exception as e:
        logger.error(f"发生错误: {e}")
        return jsonify({
            'status': 'error',
            'message': f'服务器内部错误: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

#  打开指定目录
@app.route('/api/pdf')
def open_folder():

    report_name = request.args.get("name")
    # 构建报告所在路径
    host_path = "/workspace"
    path = os.path.join(host_path, report_name)

    if not path or not os.path.exists(path):
        return jsonify({
            'status': 'error',
            'message': '文件不存在',
            'timestamp': datetime.now().isoformat()
        }), 400


    return send_file(path, as_attachment=False, mimetype="application/pdf")


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
