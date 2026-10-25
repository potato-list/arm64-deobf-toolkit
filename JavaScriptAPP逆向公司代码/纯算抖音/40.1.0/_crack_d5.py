# -*- coding: utf-8 -*-
"""用引擎 medusa (已知明文) 破解 0xD5 格式变换:
hash_rand 暴力 x 布局变体 (前缀长度/反转/xmxor有无/seed异或)。
命中后用同变换解 REPLAY 静态 medusa。"""
import base64
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from decode_medusa import AES_KEY, AES_IV, xmxor_inv
from extra import AES_V3, get_key_hash

SIGN_KEY = (b'\x8e\xbd\xfa8\x06\xec\xc5\xce\xe7\x94#\xe6\x02\x9e\xd8%'
            b'@\xbc"\x18\xbb~\xae\xf7\x1c\xb6\x91\xf7\xaa\x8a\xa2\xf5')
MAGIC = bytes.fromhex("0a12f7e85ffa")

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "_engine_sigs.json"), encoding="utf-8") as f:
    ENG = json.load(f)
with open(os.path.join(here, "main_entry", "ref_output.json"), encoding="utf-8") as f:
    REF = json.load(f)

SAMPLES = {
    "ENGINE": ENG["x-medusa"],
    "REF": REF["output"]["X-Medusa"],
    "REPLAY": ("fx+aahOFsUA6hDX7+dWYALopPpSKsAANbfVVCvoPQVLFAJtQNTUghiJ5AVIFGEz/"
               "wK3Mliq9qFG3Beezuy0QzEg+XjcrQTVG7aFMV9HFpEGFp/UiCsb6OXxqi3eQeYS1Ba"
               "FVin8FP8R5Qhe7DFZJh0Nv3peTOr11oWbOb60DYJeaHq4p5no08HR5TGM+npVWk5GE"
               "+2/J5bDM2tTQVgpZw52UFJ0ZTm/L2J3rywAS8GVAaljyWP0L2ErV3ffcXEQcKC9zy5"
               "USPX9ayxPZ0Zsmj7SsxAIPHJpSWj/CNzjGMVzXUtGukgiuD+aGYp2paqkZBc4v5+On"
               "sRtSofh2+AcYbV+mCM1di6dEcov///+L////AHQ="),
}
PROBES = {
    "ENGINE": [b"3839455012295091", b"1611921764", b"3019", MAGIC],
    "REF": [b"3839455012295091", b"1611921764", MAGIC],
    "REPLAY": [b"2825063062062503", b"SM-G780G", MAGIC],
}


def aes_plain(b64_str):
    blob = base64.b64decode(b64_str)
    hdr, body = blob[:24], blob[24:]
    khronos = int.from_bytes(hdr[0:4], "little") ^ 3
    mixed = bytearray(body[1:])
    if len(mixed) < 248:
        mixed = mixed + bytearray(248 - len(mixed))   # REF 短体零填充
    aes = AES_V3(AES_KEY, khronos)
    keymat = bytearray(aes.sum_data(mixed))
    keymat[31] = body[0]
    plain = bytearray(aes.decrypt(bytes(keymat), AES_IV, bytes(mixed)))
    return khronos, hdr, plain[:len(base64.b64decode(b64_str)) - 25]


def check(proto, probes):
    return any(p == MAGIC and proto[:6] == MAGIC or p != MAGIC and p in proto
               for p in probes)


def crack(name, b64_str):
    khronos, hdr, plain = aes_plain(b64_str)
    hi = hdr[20:22]
    print("[%s] khronos=%d fix=%02x len=%d hi=%s"
          % (name, khronos, plain[0], len(plain), hi.hex()))
    probes = PROBES[name]
    bodies = {
        "A: [9:-2] rev+drop8+xmxor": (bytes(plain[9:-2]), 8, True, True),
        "B: [9:] rev+drop8+xmxor": (bytes(plain[9:]), 8, True, True),
        "C: [9:-2] rev+xmxor(drop8 in xmxor)": (bytes(plain[9:-2]), 0, True, True),
        "D: [9:-2] seedxor only": (bytes(plain[9:-2]), 0, False, False),
        "E: [9:-2] rev seedxor only": (bytes(plain[9:-2]), 0, True, False),
        "F: [9:] seedxor only": (bytes(plain[9:]), 0, False, False),
    }
    for desc, (src, drop, rev, use_xmxor) in bodies.items():
        for lo in range(0x10000):
            hr = int.from_bytes(hi + lo.to_bytes(2, "little"), "little")
            key, seed = get_key_hash(SIGN_KEY, hr)
            data = bytearray(src)
            for i in range(len(data)):
                data[i] ^= seed[~i & 3]
            if rev:
                data = data[::-1]
                if use_xmxor and drop:
                    data = data[8:]
                elif not use_xmxor and drop:
                    data = data[8:]
            elif use_xmxor and drop:
                data = data[8:]
            if use_xmxor:
                try:
                    proto = xmxor_inv(bytes(data), bytes(key))
                except ValueError:
                    continue
            else:
                proto = bytes(data)
            if check(proto, probes):
                print("[+] %s 命中! hash_rand=%08x 布局=%s"
                      % (name, hr, desc))
                with open("_dbg_%s_proto.bin" % name.lower(), "wb") as f:
                    f.write(proto)
                return hr, desc, proto
    print("[-] %s 未中" % name)
    return None


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "ENGINE"
    crack(which, SAMPLES[which])

