import os
import re
# import time
import docker


# from pathlib import Path


def get_docker_client():
    try:
        # 默认尝试环境变量
        client = docker.from_env()
        # client = docker.DockerClient(base_url='tcp://host.docker.internal:2375')
        client.ping()
        print("Docker 连接成功（from_env）！")
        return client
    except Exception as e:
        print(f"无法连接 Docker：{e}")
        return None


# 将 Windows 路径转换为 Docker Desktop 可识别的格式
def windows_path_to_docker(path):
    # 1. 替换盘符，例如 C: -> /c
    new_path = re.sub(r'^([a-zA-Z]):', lambda m: '/' + m.group(1).lower(), path)
    # 2. 替换反斜杠 \ 为正斜杠 /
    new_path = new_path.replace('\\', '/')
    return new_path


# 运行docker命令
def run_docker_task(folderPath, format, service, report_name):
    docker_client = get_docker_client()

    if docker_client is None:
        return "无法连接 Docker，请确认Docker已启动。", "error"

    image_name = "xipu-21k:v1.3"

    newPath = windows_path_to_docker(folderPath)

    # 判断输入格式是否是fastq，从而判断是否需要转化格式
    isFastq = True if format == 'fastq' else False

    # 判断是否执行以下分析
    kinship = True if 'kinship' in service else False

    rCRS = True if 'rCRS' in service else False

    haplogrouper = True if 'haplogrouper' in service else False

    sex = True if 'sex' in service else False

    bloodType = True if 'bloodType' in service else False

    # 获取容器外的路径（也就是构建reference所在目录）
    host_path = os.getenv("HOST_PATH")
    host_ref = os.path.join(host_path, "reference")
    host_ref = windows_path_to_docker(host_ref)

    # 报告保存路径
    report_path = windows_path_to_docker(host_path)

    # 挂载宿主机路径到容器
    volumes = {
        newPath: {'bind': '/workdir', 'mode': 'rw'},
        report_path: {'bind': '/report_path', 'mode': 'rw'},
        host_ref: {"bind": "/reference", "mode": "ro"},
    }

    # 构建命令（根据你的镜像入口修改）
    command = f"bash /app/run_all.sh /workdir {isFastq} {kinship} {rCRS} {haplogrouper} {sex} {bloodType} {report_name}"

    # print(command)

    try:
        # 运行容器
        container = docker_client.containers.run(
            image=image_name,
            command=command,
            volumes=volumes,
            detach=True,  # 后台运行
            # remove=True  # 执行完自动删除容器，等价于 --rm
        )

        result = container.wait()
        # 获取容器执行的状态码
        status_code = result.get("StatusCode", -1)
        logs = container.logs().decode("utf-8", errors="ignore")
        container.remove()  # 最后手动删

        if status_code != 0:
            return f"分析失败\n{logs}", "error"
        return f"{report_name}", "success"
    except docker.errors.ImageNotFound:
        return f"未找到镜像 {image_name}，请先导入。", "error"
    except Exception as e:
        return f"Docker 执行出错：{str(e)}", "error"


def run_docker_task_pisnp(folderPath, fileName, report_name):
    docker_client = get_docker_client()

    if docker_client is None:
        return "无法连接 Docker，请确认Docker已启动。", "error"

    image_name = "xipu-21k:v1.3"

    newPath = windows_path_to_docker(folderPath)

    # 获取容器外的路径
    host_path = os.getenv("HOST_PATH")

    # 报告保存路径
    report_path = windows_path_to_docker(host_path)

    # 挂载宿主机路径到容器
    volumes = {
        newPath: {'bind': '/workdir', 'mode': 'rw'},
        report_path: {'bind': '/report_path', 'mode': 'rw'}
    }

    # 构建命令（根据你的镜像入口修改）
    command = f"python -u /app/PISNP41/pipeline41.py -f /workdir/{fileName} -o /report_path -r {report_name} -l"

    # print(command)

    try:
        # 运行容器
        container = docker_client.containers.run(
            image=image_name,
            command=command,
            volumes=volumes,
            detach=True,  # 后台运行
            # remove=True  # 执行完自动删除容器，等价于 --rm
        )

        result = container.wait()
        # 获取容器执行的状态码
        status_code = result.get("StatusCode", -1)
        logs = container.logs().decode("utf-8", errors="ignore")
        container.remove()  # 最后手动删

        if status_code != 0:
            return f"分析失败\n{logs}", "error"
        return f"{report_name}", "success"
    except docker.errors.ImageNotFound:
        return f"未找到镜像 {image_name}，请先导入。", "error"
    except Exception as e:
        return f"Docker 执行出错：{str(e)}", "error"