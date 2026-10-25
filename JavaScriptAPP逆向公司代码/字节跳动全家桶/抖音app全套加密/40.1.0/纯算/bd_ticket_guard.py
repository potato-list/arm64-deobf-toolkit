# -*- encoding: utf-8 -*-
"""
bd-ticket-guard 算法纯算封装 (抖音 40.1.0)
位置: libmetasec_ml.so sub_2E01B8
类型: 自定义 ECDSA P-256 变体 (固定 r 常量)
"""

import base64
import hashlib
import json
import time

P256_N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
CONST_R = 0xc4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d


def mod_inv(a, m=P256_N):
    return pow(a, -1, m)


def recover_k_d(z1, s1, z2, s2, r=CONST_R):
    s_diff = (s1 - s2) % P256_N
    z_diff = (z1 - z2) % P256_N
    k = (z_diff * mod_inv(s_diff)) % P256_N
    d = ((s1 * k - z1) * mod_inv(r)) % P256_N
    return k, d


def compute_s(z, k, d, r=CONST_R):
    k_inv = mod_inv(k)
    return (k_inv * (z + r * d)) % P256_N


def sha256_int(message):
    if isinstance(message, str):
        message = message.encode()
    return int.from_bytes(hashlib.sha256(message).digest(), "big")


def int_to_hex32(val):
    return format(val % (1 << 256), "064x")


class TicketGuard:
    """Ticket-Guard 40.1.0 动态签名生成器"""

    DEFAULT_K = 743668571797215420741070007064129448756435696138044643769376068879811732177
    DEFAULT_D = 5173789670238538491172508198851931418949126641409912310579044244076256561055
    DEFAULT_PUB_KEY = "BEerxuRd06rb+XV4bG4/kttR2juOqLeAwNfqKe04vFu5yKz5F2k4Ql/tPCJIP3BOStUHD4yRccujC0HxID24SBE="

    def __init__(self, k=None, d=None, public_key_b64=None):
        self.k = k or self.DEFAULT_K
        self.d = d or self.DEFAULT_D
        self.public_key_b64 = public_key_b64 or self.DEFAULT_PUB_KEY
        self.public_key_bytes = base64.b64decode(self.public_key_b64)

    def gen_ts_sign_ree(self, timestamp: int) -> str:
        z = sha256_int(str(timestamp))
        s = compute_s(z, self.k, self.d)
        return "ts.1." + int_to_hex32(s) + int_to_hex32(CONST_R)

    def gen_key_sign(self) -> str:
        z = sha256_int(self.public_key_bytes)
        s = compute_s(z, self.k, self.d)
        return int_to_hex32(s) + int_to_hex32(CONST_R)

    def gen_req_sign_ree(self, message: str) -> str:
        if not message:
            return ""
        z = sha256_int(message)
        s = compute_s(z, self.k, self.d)
        return base64.b64encode(s.to_bytes(32, "big")).decode()

    def build_client_data(self, timestamp: int, req_message: str = "") -> str:
        data = {
            "req_content": "ticket,path,timestamp",
            "timestamp": timestamp,
            "ts_sign": "",
            "ts_sign_ree": self.gen_ts_sign_ree(timestamp),
            "req_sign": "",
            "req_sign_ree": self.gen_req_sign_ree(req_message),
            "ree_opt_ab_group": "android_release_3960",
        }
        return base64.b64encode(json.dumps(data, separators=(",", ":")).encode()).decode()

    def get_headers(self, timestamp: int = None, req_message: str = "") -> dict:
        """
        生成注入 HTTP 请求中的 5 个 ticket-guard 相关头
        :param timestamp: 10位时间戳(秒)，默认当前时间
        :param req_message: 扩展校验串
        :return: 包含所有动态签名的头部字典
        """
        ts = int(timestamp or time.time())
        return {
            "bd-ticket-guard-client-data": self.build_client_data(ts, req_message),
            "bd-ticket-guard-version": "3",
            "bd-ticket-guard-ree-public-key": self.public_key_b64,
            "bd-ticket-guard-iteration-version": "3",
            "bd-ticket-guard-key-sign": self.gen_key_sign(),
        }


# 全局单例实例，方便外部直接调用
tg_signer = TicketGuard()


def generate_all_headers(timestamp=None, req_message=""):
    return tg_signer.get_headers(timestamp, req_message)


if __name__ == "__main__":
    now_ts = int(time.time())
    headers = tg_signer.get_headers(now_ts)
    print(f"[*] 动态生成时间戳 {now_ts} 的头部测试成功:")
    for k, v in headers.items():
        print(f"  {k}: {v}")
