# -*- coding: utf-8 -*-
"""REPLAY medusa 解码修正版:
hash_rand = 高16(plain[-2:] LE) << 16 | 低16(hdr[20:22] LE)  (gen 布局正确读法)
先试直接组合, 失败再正确地暴力高 16 位。"""
import base64
import io
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from decode_medusa import AES_KEY, AES_IV, xmxor_inv
from extra import AES_V3, get_key_hash

SIGN_KEY = bytes.fromhex("ac1adaae95a7af94a5114ab3b3a97dd80050aa0a39314c40528caec95256c28c")
MAGIC = bytes.fromhex("0a12f7e85ffa")

REPLAY_MEDUSA = ("fx+aahOFsUA6hDX7+dWYALopPpSKsAANbfVVCvoPQVLFAJtQNTUghiJ5AVIFGEz/"
                 "wK3Mliq9qFG3Beezuy0QzEg+XjcrQTVG7aFMV9HFpEGFp/UiCsb6OXxqi3eQeYS1Ba"
                 "FVin8FP8R5Qhe7DFZJh0Nv3peTOr11oWbOb60DYJeaHq4p5no08HR5TGM+npVWk5GE"
                 "+2/J5bDM2tTQVgpZw52UFJ0ZTm/L2J3rywAS8GVAaljyWP0L2ErV3ffcXEQcKC9zy5"
                 "USPX9ayxPZ0Zsmj7SsxAIPHJpSWj/CNzjGMVzXUtGukgiuD+aGYp2paqkZBc4v5+On"
                 "sRtSofh2+AcYbV+mCM1di6dEcov///+L////AHQ=")

blob = base64.b64decode(REPLAY_MEDUSA)
hdr, body = blob[:24], blob[24:]
khronos = int.from_bytes(hdr[0:4], "little") ^ 3
lo16 = int.from_bytes(hdr[20:22], "little")          # 0xb08a
mixed = bytearray(body[1:])
aes = AES_V3(AES_KEY, khronos)
keymat = bytearray(aes.sum_data(mixed))
keymat[31] = body[0]
plain = bytearray(aes.decrypt(bytes(keymat), AES_IV, bytes(mixed)))
hi16 = int.from_bytes(plain[-2:], "little")          # 0x7400
print("[*] khronos=%d lo16=%04x tail_hi16=%04x" % (khronos, lo16, hi16))

inner_src = bytes(plain[9:-2])


def pipeline(hr, drop=8, rev=True):
    key, seed = get_key_hash(SIGN_KEY, hr)
    data = bytearray(inner_src)
    for i in range(len(data)):
        data[i] ^= seed[~i & 3]
    if rev:
        data = data[::-1][drop:]
    proto = xmxor_inv(bytes(data), bytes(key))
    return proto


def probes_ok(p):
    if p[:4] == MAGIC:
        return True
    return (b"2825063062062503" in p or b"SM-G780G" in p
            or b"1588093228" in p or b"2838290851722867" in p)


# 1) 直接组合
hr0 = (hi16 << 16) | lo16
try:
    p = pipeline(hr0)
    print("[*] 直接 hash_rand=%08x -> head=%s 命中=%s"
          % (hr0, p[:16].hex(), probes_ok(p)))
    if probes_ok(p):
        open("_dbg_replay_proto.bin", "wb").write(p)
        print("[+] 已存 _dbg_replay_proto.bin")
        sys.exit(0)
except ValueError as e:
    print("[*] 直接组合 xmxor 失败:", e)

# 2) 暴力高 16 位 (lo 固定 0xb08a)
print("[*] 暴力高16位...")
for hi in range(0x10000):
    hr = (hi << 16) | lo16
    try:
        p = pipeline(hr)
    except ValueError:
        continue
    if probes_ok(p):
        print("[+] 命中! hash_rand=%08x" % hr)
        open("_dbg_replay_proto.bin", "wb").write(p)
        print("[*] head:", p[:24].hex())
        for probe in (b"2825063062062503", b"2838290851722867", b"SM-G780G",
                      b"samsung", b"1588093228", b"1128", b"AXYQ", b"Ai6s"):
            i = p.find(probe)
            if i >= 0:
                print("    %r @ %d" % (probe, i))
        sys.exit(0)
    if hi % 0x2000 == 0x1FFF:
        print("    ...%04x/10000" % (hi + 1))
print("[-] 高16位暴力未中")

