# 校验授权文件

import json
import hashlib
import uuid
import os
from datetime import datetime

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding


# 获取mac地址
# def get_local_mac():
#     mac = uuid.getnode()
#     mac_str = ':'.join(['{:02X}'.format((mac >> ele) & 0xFF)
#                         for ele in range(40, -1, -8)])
#     return mac_str

# 统一 MAC 格式
def normalize_mac(mac: str) -> str:
    """
    统一 MAC 格式：
    - 小写
    - 替换 - 为 :
    - 去掉前后空格
    """
    return mac.strip().lower().replace("-", ":")

# 生成 machine_code（只用 MAC 地址）
def generate_machine_code(mac_address: str):
    normalized_mac = normalize_mac(mac_address)
    return hashlib.sha256(normalized_mac.encode()).hexdigest()

# 校验license
def validate_license(license_file, public_key_file):
    try:
        with open(license_file, "r", encoding="utf-8") as f:
            license_data = json.load(f)

        # local_mac = get_local_mac()

        host_mac = os.environ.get("HOST_MAC")
        local_code = generate_machine_code(host_mac)

        # print(local_mac, local_code,type(local_code))
        # print(license_data["machine_codes"][1],type(license_data["machine_codes"][1]))

        # 1️⃣ 判断本机 MAC 是否在授权列表
        if local_code not in license_data["machine_codes"]:
            return f"MAC地址{host_mac}不在授权列表！", "error"

        # 2️⃣ 检查有效期
        if datetime.now() > datetime.fromisoformat(license_data["expire_date"]):
            return "License 已过期！", "error"

        # 3️⃣ 校验签名
        with open(public_key_file, "rb") as f:
            public_key = serialization.load_pem_public_key(f.read())

        sign_content = "".join(license_data["machine_codes"]) + license_data["expire_date"] + license_data[
            "license_type"]
        signature = bytes.fromhex(license_data["signature"])

        try:
            public_key.verify(
                signature,
                sign_content.encode(),
                padding.PKCS1v15(),
                hashes.SHA256()
            )
            return "License 验证成功", "success"
        except:
            return "License 签名无效！", "error"

    except Exception as e:
        # 捕获所有异常，返回统一格式
        return f"License 校验异常: {str(e)}", "error"
