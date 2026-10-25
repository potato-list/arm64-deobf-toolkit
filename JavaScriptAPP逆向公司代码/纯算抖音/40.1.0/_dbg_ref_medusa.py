# -*- coding: utf-8 -*-
"""调试: 解码 REF 真机 medusa (ref_output.json), 确认其 fix 字节格式与内容"""
import base64
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from decode_medusa import AES_KEY, AES_IV, xmxor_inv
from extra import AES_V3, get_key_hash

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "main_entry", "ref_output.json"), encoding="utf-8") as f:
    ref = json.load(f)
med = ref["output"]["X-Medusa"]
print("REF medusa len:", len(med))

blob = base64.b64decode(med)
hdr, body = blob[:24], blob[24:]
khronos = int.from_bytes(hdr[0:4], "little") ^ 3
hash_rand_hi = hdr[20:22]
print("khronos:", khronos, " hash_rand_hi:", hash_rand_hi.hex())

mixed = bytearray(body[1:])
aes = AES_V3(AES_KEY, khronos)
keymat = bytearray(aes.sum_data(mixed))
keymat[31] = body[0]
plain = bytearray(aes.decrypt(bytes(keymat), AES_IV, bytes(mixed)))
print("plain[0] fix: %02x  plain len: %d" % (plain[0], len(plain)))

# 已知内容探测
for probe in (b"AXYQ", b"Ai6s", b"3839455012295091", b"1588093228", b"1611921764",
              b"SM-", b"samsung", b"huawei", b"HUAWEI"):
    i = plain.find(probe)
    print("probe %r -> %s" % (probe, i))

# 标准 0x35 管线试解
if plain[0] in (0x35, 0xD5):
    xm_rand = int.from_bytes(plain[1:5], "little")
    check_bit = int.from_bytes(plain[5:9], "little")
    inner = bytearray(plain[9:-2])
    hash_rand = int.from_bytes(hash_rand_hi + plain[-2:], "little")
    key, seed = get_key_hash(
        b'\x8e\xbd\xfa8\x06\xec\xc5\xce\xe7\x94#\xe6\x02\x9e\xd8%'
        b'@\xbc"\x18\xbb~\xae\xf7\x1c\xb6\x91\xf7\xaa\x8a\xa2\xf5', hash_rand)
    for i in range(len(inner)):
        inner[i] ^= seed[~i & 3]
    xmxor_data = bytes(inner[::-1][8:])
    print("xm_rand=%08x check=%08x" % (xm_rand, check_bit))
    try:
        proto = xmxor_inv(xmxor_data, bytes(key))
        print("proto len:", len(proto), " head:", proto[:32].hex())
        for probe in (b"3839455012295091", b"1611921764", b"1588093228"):
            print("  proto probe %r -> %s" % (probe, proto.find(probe)))
        with open("_dbg_ref_proto.bin", "wb") as f2:
            f2.write(proto)
    except Exception as e:
        print("xmxor_inv 失败:", e)

