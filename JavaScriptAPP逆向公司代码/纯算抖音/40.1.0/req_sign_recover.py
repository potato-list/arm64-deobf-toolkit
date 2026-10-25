"""
扩大候选空间反推 req_sign_ree 签名消息:
  组件(ticket/path/ts) x 分隔符 x 排列组合 碰撞 SHA256
"""
import base64
import hashlib
import itertools
from bd_ticket_guard import P256_N as N, CONST_R as R

TS = "1787914200"
TS_MS = "1787914200000"  # 未知的毫秒, 试占位
PATH_FULL = "/ecom/product/detail/stream/"
HOST = "ecom5-normal-m-hj.ecombdapi.com"
TOKEN_FULL = "00ee13ee12f018b0f94bfbddd5a0891bb7007cfce5cf4cf44efc52ca8ccfe66de8bc8ed72efdf10866049e328dfed522242f730482076f8eb8ea5b8617a1155e03f3e2a66de65200037044e154034785f07f53ba3087c91211a6781f7130e59512eb14215cc8bbdcb1d2664b305a05cd55424f08f70e4381be262521201a240f6de5d--0a490a2024e2a540d5655718241d8f9ba65b8db942da01575eaea432b6ab0769d15273e91220c56ae3f2a94d9069cc2214332c2c03c62bcd79e32d67147d6e7293fc4e52eccd18f6b4d309-3.0.3"
TOKEN_CORE = "ee13ee12f018b0f94bfbddd5a0891bb7"
D_TICKET = "2bd63884283e3d66cc35e2c1f2e3501808c87"

K = 743668571797215420741070007064129448756435696138044643769376068879811732177
D = 5173789670238538491172508198851931418949126641409912310579044244076256561055

REQ_SIGN_B64 = "G7/jhV33bZ5NSalGsq30xL1bfkxrdPpWYGZSHpVkUmY="
s = int.from_bytes(base64.b64decode(REQ_SIGN_B64), "big")
z = (s * K - R * D) % N
z_bytes = z.to_bytes(32, "big")
print(f"目标 z = {z_bytes.hex()}\n")

tickets = {
    "token_full": TOKEN_FULL,
    "token_core": TOKEN_CORE,
    "d_ticket": D_TICKET,
    "none": "",
}
paths = {
    "path": PATH_FULL,
    "path_ns": PATH_FULL.rstrip("/"),
    "path_noslash": PATH_FULL[1:],
    "host+path": HOST + PATH_FULL,
    "url": "https://" + HOST + PATH_FULL,
    "none": "",
}
tss = {"ts": TS, "ts_ms": TS_MS, "none": ""}

seps = ["", ",", "|", "\n", "\r\n", "/", ";", "&", " "]

found = []
count = 0
for t_name, p_name, s_name in itertools.product(tickets, paths, tss):
    if (t_name, p_name, s_name).count("none") == 3:
        continue
    comps = [tickets[t_name], paths[p_name], tss[s_name]]
    comps = [c for c in comps if c != ""]
    if not comps:
        continue
    for sep in seps:
        for perm in itertools.permutations(comps):
            msg = sep.join(perm)
            h = hashlib.sha256(msg.encode()).digest()
            count += 1
            if h == z_bytes:
                found.append((t_name, p_name, s_name, sep, perm, msg))
                print(f"命中! ticket={t_name} path={p_name} ts={s_name} sep={sep!r}")
                print(f"  perm={perm}")
                print(f"  msg={msg!r}")

# 单组件候选也补测 (method 前缀等)
extra = [
    "POST" + PATH_FULL + TS, "GET" + PATH_FULL + TS,
    "POST " + PATH_FULL, PATH_FULL + "\r\n" + TS,
    TS + "\r\n" + PATH_FULL, "POST\r\n" + PATH_FULL + "\r\n" + TS,
]
for msg in extra:
    h = hashlib.sha256(msg.encode()).digest()
    count += 1
    if h == z_bytes:
        found.append(("extra", "", "", "", (), msg))
        print(f"命中 extra: {msg!r}")

print(f"\n共测试 {count} 个候选, 命中 {len(found)} 个")
