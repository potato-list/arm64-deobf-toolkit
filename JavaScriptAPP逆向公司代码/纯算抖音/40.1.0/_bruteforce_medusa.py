# -*- coding: utf-8 -*-
"""暴力破解静态 REPLAY medusa (0xD5 格式) 的 hash_rand 低 16 位。
已知明文: proto 头 = 0a 12 f7 e8 5f fa (magic), 及 device_id 字符串。
对每个候选 hash_rand: get_key_hash -> seed XOR undo -> 去前缀 -> xmxor_inv -> 检查。
"""
import base64
import io
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from decode_medusa import AES_KEY, AES_IV, xmxor_inv
from extra import AES_V3, get_key_hash, rl8

REPLAY_MEDUSA = ("fx+aahOFsUA6hDX7+dWYALopPpSKsAANbfVVCvoPQVLFAJtQNTUghiJ5AVIFGEz/"
                 "wK3Mliq9qFG3Beezuy0QzEg+XjcrQTVG7aFMV9HFpEGFp/UiCsb6OXxqi3eQeYS1Ba"
                 "FVin8FP8R5Qhe7DFZJh0Nv3peTOr11oWbOb60DYJeaHq4p5no08HR5TGM+npVWk5GE"
                 "+2/J5bDM2tTQVgpZw52UFJ0ZTm/L2J3rywAS8GVAaljyWP0L2ErV3ffcXEQcKC9zy5"
                 "USPX9ayxPZ0Zsmj7SsxAIPHJpSWj/CNzjGMVzXUtGukgiuD+aGYp2paqkZBc4v5+On"
                 "sRtSofh2+AcYbV+mCM1di6dEcov///+L////AHQ=")

SIGN_KEY = (b'\x8e\xbd\xfa8\x06\xec\xc5\xce\xe7\x94#\xe6\x02\x9e\xd8%'
            b'@\xbc"\x18\xbb~\xae\xf7\x1c\xb6\x91\xf7\xaa\x8a\xa2\xf5')

blob = base64.b64decode(REPLAY_MEDUSA)
hdr, body = blob[:24], blob[24:]
khronos = int.from_bytes(hdr[0:4], "little") ^ 3
hash_rand_hi = hdr[20:22]          # 8a b0

mixed = bytearray(body[1:])
aes = AES_V3(AES_KEY, khronos)
keymat = bytearray(aes.sum_data(mixed))
keymat[31] = body[0]
plain = bytearray(aes.decrypt(bytes(keymat), AES_IV, bytes(mixed)))
print("[*] fix=%02x khronos=%d hash_rand_hi=%s plain_len=%d"
      % (plain[0], khronos, hash_rand_hi.hex(), len(plain)))

MAGIC = bytes.fromhex("0a12f7e85ffa")

def try_hash_rand(hr, inner_src, prefix_len):
    key, seed = get_key_hash(SIGN_KEY, hr)
    inner = bytearray(inner_src)
    for i in range(len(inner)):
        inner[i] ^= seed[~i & 3]
    xmxor_data = bytes(inner[::-1][prefix_len:])
    try:
        proto = xmxor_inv(xmxor_data, bytes(key))
    except ValueError:
        return None
    if proto[:4] == MAGIC or b"2825063062062503" in proto or b"SM-G780G" in proto:
        return proto
    return None

# 布局 A: data = plain[9:-2], 前缀 8 字节
inner_a = bytearray(plain[9:-2])
# 布局 B: 无 8 字节前缀
# 布局 C: 尾部含 hash_lo 在内 -> plain[9:]
found = None
print("[*] 布局A (plain[9:-2], 前缀8) 扫 hash_rand 低16位...")
for lo in range(0x10000):
    hr = int.from_bytes(hash_rand_hi + lo.to_bytes(2, "little"), "little")
    p = try_hash_rand(hr, inner_a, 8)
    if p:
        print("[+] 命中! hash_rand=%08x (lo=%04x) len=%d" % (hr, lo, len(p)))
        found = (hr, p)
        break
    if lo % 0x2000 == 0x2000 - 1:
        print("    ...%04x/10000" % (lo + 1))

if not found:
    print("[*] 布局A 未中, 试前缀0 (plain[9:-2])...")
    for lo in range(0x10000):
        hr = int.from_bytes(hash_rand_hi + lo.to_bytes(2, "little"), "little")
        p = try_hash_rand(hr, inner_a, 0)
        if p:
            print("[+] 命中! hash_rand=%08x len=%d" % (hr, len(p)))
            found = (hr, p)
            break

if not found:
    print("[*] 试布局C (plain[9:], 前缀8)...")
    inner_c = bytearray(plain[9:])
    for lo in range(0x10000):
        hr = int.from_bytes(hash_rand_hi + lo.to_bytes(2, "little"), "little")
        p = try_hash_rand(hr, inner_c, 8)
        if p:
            print("[+] 命中! hash_rand=%08x len=%d" % (hr, len(p)))
            found = (hr, p)
            break

if found:
    hr, proto = found
    with open("_dbg_replay_proto.bin", "wb") as f:
        f.write(proto)
    print("[*] proto 已存 _dbg_replay_proto.bin, head:", proto[:24].hex())
    for probe in (b"2825063062062503", b"2838290851722867", b"SM-G780G",
                  b"samsung", b"1588093228", b"1128", b"AXYQ", b"Ai6s"):
        i = proto.find(probe)
        if i >= 0:
            print("    %r @ %d" % (probe, i))
else:
    print("[-] 全部未中: 可能 hash_rand 高位不在 hdr[20:22], 或 xmxor 变体不同")

