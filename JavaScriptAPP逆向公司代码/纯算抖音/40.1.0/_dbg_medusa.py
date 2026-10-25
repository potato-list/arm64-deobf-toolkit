# -*- coding: utf-8 -*-
"""调试: 静态 REPLAY medusa (0xD5 变体) 逐步解密, 检查 proto 内容"""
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
hash_rand_hi = hdr[20:22]
print("blob len:", len(blob), " body len:", len(body))
print("khronos:", khronos, " hdr hex:", hdr.hex())

mixed = bytearray(body[1:])
aes = AES_V3(AES_KEY, khronos)
keymat = bytearray(aes.sum_data(mixed))
keymat[31] = body[0]
plain = bytearray(aes.decrypt(bytes(keymat), AES_IV, bytes(mixed)))
print("plain[0] fix: %02x" % plain[0])
print("plain len:", len(plain))
print("plain head:", plain[:40].hex())
print("plain tail:", plain[-40:].hex())

# 已知内容探测: sec_device_token 基串
for probe in (b"AXYQ", b"Ai6s", b"2825063062062503", b"2838290851722867",
              b"SM-G780G", b"samsung", b"1588093228"):
    i = plain.find(probe)
    print("probe %r -> %s" % (probe, i))

# 0xD5 可能意味着整个布局右移/左移一位? 试 fix 占 2 字节 (0x35 + flag)
for skip in (0, 1):
    p = plain[skip:]
    xm_rand = int.from_bytes(p[1:5], "little")
    check_bit = int.from_bytes(p[5:9], "little")
    inner = bytearray(p[9:-2])
    hash_rand = int.from_bytes(hash_rand_hi + p[-2:], "little")
    key, seed = get_key_hash(SIGN_KEY, hash_rand)
    for i in range(len(inner)):
        inner[i] ^= seed[~i & 3]
    xmxor_data = bytes(inner[::-1][8:])
    try:
        proto = xmxor_inv(xmxor_data, bytes(key))
        ok = b"AXYQ" in proto or b"2825063062062503" in proto
        print("skip=%d xm_rand=%08x check=%08x proto_len=%d 命中=%s head=%s"
              % (skip, xm_rand, check_bit, len(proto), ok, proto[:24].hex()))
        if ok:
            with open("_dbg_proto.bin", "wb") as f:
                f.write(proto)
            print("proto saved -> _dbg_proto.bin")
    except Exception as e:
        print("skip=%d xmxor_inv 失败: %s" % (skip, e))

