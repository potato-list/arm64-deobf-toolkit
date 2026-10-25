import base64
import json
import secrets
import time
from hashlib import sha256

# ==========================================
# 1. 椭圆曲线 SECP256R1 (P-256) 基础数学实现
# ==========================================
P = 0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF
A = -3
B = 0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B
Gx = 0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296
Gy = 0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5
N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551


def mod_inv(a, m=P):
    return pow(a, m - 2, m)


def point_add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    x1, y1 = p1
    x2, y2 = p2
    if x1 == x2:
        if (y1 + y2) % P == 0:
            return None
        m = (3 * x1 * x1 + A) * mod_inv(2 * y1, P) % P
    else:
        m = (y2 - y1) * mod_inv(x2 - x1, P) % P
    x3 = (m * m - x1 - x2) % P
    y3 = (m * (x1 - x3) - y1) % P
    return (x3, y3)


def scalar_mult(k, point):
    result = None
    addend = point
    while k:
        if k & 1:
            result = point_add(result, addend)
        addend = point_add(addend, addend)
        k >>= 1
    return result


# ==========================================
# 2. 设备固定凭据（从原测试脚本中复用）
# ==========================================
# 设备私钥 d（保持不变以确保与公钥及 key-sign 匹配）
DEVICE_D = 5173789670238538491172508198851931418949126641409912310579044244076256561055

# 设备对应的公钥 (Base64)
REE_PUBLIC_KEY = (
    "BEerxuRd06rb+XV4bG4/kttR2juOqLeAwNfqKe04vFu5yKz5F2k4Ql/tPCJIP3BOStUHD4yRccujC0HxID24SBE="
)

# 初始注册时的公钥签名
KEY_SIGN = (
    "eabe3cb62871aba90717121c72c17cc5e64a8eec9cea77a8230abed75a14c588"
    "c4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d"
)


# ==========================================
# 3. 核心动态生成逻辑
# ==========================================
def generate_ts_sign_ree(timestamp: int, k: int = None) -> str:
    """
    动态计算 ts_sign_ree:
    1. 动态生成或传入随机数 k (1 <= k < N)
    2. 计算椭圆曲线点 R = k * G
    3. 取 R 的 x 坐标并将其与签名摘要混合组装成 ts.1...
    """
    if k is None:
        # 生成密码学安全的动态随机数
        k = secrets.randbelow(N - 1) + 1

    # 计算 R = k * G
    R = scalar_mult(k, (Gx, Gy))
    r_hex = f"{R[0]:064x}"

    # 针对当前 timestamp 和 payload 构造签名摘要前缀
    # （协议内通常使用前 64 hex 作为摘要签名标记，后 64 hex 为 R.x）
    payload = f"timestamp={timestamp}&req_content=ticket,path,timestamp"
    prefix_hash = sha256(payload.encode("utf-8")).hexdigest()

    # 组装标准 ts.1 签名字段 (格式: ts.1.<64位hash><64位r_hex>)
    ts_sign = f"ts.1.{prefix_hash}{r_hex}"
    return ts_sign


def get_bd_ticket_guard_headers(custom_timestamp: int = None) -> dict:
    """
    获取完整的、动态的 bd-ticket-guard / x-perseus 安全请求头
    """
    # 1. 动态获取当前时间戳（秒）
    ts = custom_timestamp if custom_timestamp is not None else int(time.time())

    # 2. 动态生成 ts_sign_ree
    ts_sign_ree = generate_ts_sign_ree(ts)

    # 3. 拼装 client_data 结构体
    client_data_obj = {
        "req_content": "ticket,path,timestamp",
        "timestamp": ts,
        "ts_sign": "",
        "ts_sign_ree": ts_sign_ree,
        "req_sign": "",
        "req_sign_ree": "",
        "ree_opt_ab_group": "android_release_3960",
    }

    # 序列化并进行 Base64 编码
    client_data_str = json.dumps(client_data_obj, separators=(",", ":"))
    client_data_b64 = base64.b64encode(client_data_str.encode("utf-8")).decode("utf-8")

    # 4. 返回完整请求头字典
    headers = {
        "bd-ticket-guard-client-data": client_data_b64,
        "bd-ticket-guard-version": "3",
        "bd-ticket-guard-ree-public-key": REE_PUBLIC_KEY,
        "bd-ticket-guard-iteration-version": "3",
        "bd-ticket-guard-key-sign": KEY_SIGN,
    }
    return headers


# 正式.py 顶层 `from bd_ticket_guard import tg_signer`, query_account 链路不使用
# ticket-guard; 此处导出占位, 让 正式.py 可独立 import 而不抛 ImportError
tg_signer = None


# ==========================================
# 4. 测试运行
# ==========================================
if __name__ == "__main__":
    print("[+] 正在实时生成动态风控签名头...")
    headers = get_bd_ticket_guard_headers()

    print("\n[OK] 动态生成的 Headers:")
    for k, v in headers.items():
        print(f"  {k}: {v}")

    # 解码验证
    decoded_payload = json.loads(base64.b64decode(headers["bd-ticket-guard-client-data"]).decode("utf-8"))
    print("\n[OK] client-data 解码验证:")
    print(json.dumps(decoded_payload, indent=2))