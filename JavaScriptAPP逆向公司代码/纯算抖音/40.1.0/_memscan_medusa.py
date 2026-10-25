# -*- coding: utf-8 -*-
"""引擎 medusa 内存取证:
1) 生成引擎 medusa (freeze_ts=1788485500)
2) 全内存扫描 SIGN_KEY SM3 输入缓冲 (68B: key+hash_rand+key) -> 真 hash_rand
3) 扫 proto magic -> 明文 proto
4) 用真 hash_rank + 已知变换管线验证引擎 medusa 输出
"""
import base64
import io
import json
import os
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from xperseus import generate, _get_emu
from decode_medusa import AES_KEY, AES_IV, xmxor_inv
from extra import AES_V3, get_key_hash

SIGN_KEY = (b'\x8e\xbd\xfa8\x06\xec\xc5\xce\xe7\x94#\xe6\x02\x9e\xd8%'
            b'@\xbc"\x18\xbb~\xae\xf7\x1c\xb6\x91\xf7\xaa\x8a\xa2\xf5')
MAGIC = bytes.fromhex("f7e85ffad7d7dc3bd62ac87057cf6118")

URL = ("https://aweme.snssdk.com/aweme/v1/general/search/single/"
       "?keyword=test&offset=0&count=10&device_id=2825063062062503"
       "&iid=2838290851722867&aid=1128&version_code=400100"
       "&version_name=40.1.0&device_type=SM-G780G&device_brand=samsung"
       "&ts=1788485500&_rticket=1788485500748")
HEADERS = {
    "host": "aweme.snssdk.com",
    "user-agent": ("com.ss.android.ugc.aweme/400101 (Linux; U; Android 13;"
                   " zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014;)"),
    "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
    "sdk-version": "2",
    "aid": "1128",
    "x-ss-dp": "1128",
}


def scan_pattern(uc, pat, ctx=96, limit=40):
    hits = []
    for region in uc.mem_regions():
        try:
            data = bytes(uc.mem_read(region.begin, region.end - region.begin + 1))
        except Exception:
            continue
        start = 0
        while True:
            i = data.find(pat, start)
            if i < 0:
                break
            abs_a = region.begin + i
            lo = max(0, i - ctx)
            hits.append((abs_a, data[lo:i + ctx]))
            start = i + 1
            if len(hits) >= limit:
                return hits
    return hits


def main():
    print("[*] 引擎初始化...")
    emu = _get_emu(verbose=False)
    uc = emu.uc
    print("[*] 生成 medusa (freeze=1788485500)...")
    sigs = generate(URL, HEADERS, freeze_ts=1788485500)
    med_b64 = sigs.get("x-medusa", "")
    print("[*] medusa: %s..." % med_b64[:60])
    with open("_engine_sigs.json", "w", encoding="utf-8") as f:
        json.dump(sigs, f, ensure_ascii=False, indent=1)

    # ---- 1) 扫 SIGN_KEY (SM3 输入缓冲) ----
    print("[*] 扫描 SIGN_KEY 缓冲...")
    hits = scan_pattern(uc, SIGN_KEY[:16], ctx=64, limit=60)
    print("    命中 %d 处" % len(hits))
    hrand_cands = []
    for addr, buf in hits:
        off = buf.find(SIGN_KEY[:16])
        # 68B 布局: key(32) + hash_rand(4) + key(32) -> key 前缀在偏移 0 或 36
        for koff in (0, 36):
            i0 = off - koff
            if 0 <= i0 and i0 + 68 <= len(buf):
                win = buf[i0:i0 + 68]
                if win[:16] == SIGN_KEY[:16] and win[36:52] == SIGN_KEY[:16]:
                    hr_le = int.from_bytes(win[32:36], "little")
                    hr_be = int.from_bytes(win[32:36], "big")
                    hrand_cands.append((addr, koff, hr_le, hr_be, win.hex()))
    for addr, koff, le, be, hexs in hrand_cands[:12]:
        print("    @%x koff=%d hash_rand LE=%08x BE=%08x" % (addr, koff, le, be))
    with open("_hrand_cands.json", "w") as f:
        json.dump([(hex(a), k, l, b, h) for a, k, l, b, h in hrand_cands], f, indent=1)

    # ---- 2) 扫 proto magic ----
    print("[*] 扫描 proto magic 明文...")
    mhits = scan_pattern(uc, MAGIC, ctx=512, limit=20)
    print("    命中 %d 处" % len(mhits))
    protos = []
    for addr, buf in mhits:
        off = buf.find(MAGIC)
        p = buf[max(0, off - 2):]
        protos.append((addr, p))
        print("    @%x head=%s" % (addr, p[:40].hex()))
    with open("_proto_dumps.json", "w") as f:
        json.dump([(hex(a), b.hex()) for a, b in protos], f, indent=1)

    # ---- 3) 用候选 hash_rand 验证管线 ----
    blob = base64.b64decode(med_b64)
    hdr, body = blob[:24], blob[24:]
    print("[*] 引擎 medusa hdr:", hdr.hex())
    mixed = bytearray(body[1:])
    if len(mixed) < 248:
        mixed += bytearray(248 - len(mixed))
    aes = AES_V3(AES_KEY, int.from_bytes(hdr[0:4], "little") ^ 3)
    keymat = bytearray(aes.sum_data(mixed))
    keymat[31] = body[0]
    plain = bytearray(aes.decrypt(bytes(keymat), AES_IV, bytes(mixed)))
    print("[*] plain fix=%02x len=%d" % (plain[0], len(plain)))
    with open("_eng_plain.bin", "wb") as f:
        f.write(bytes(plain))

    uniq = {}
    for _, koff, le, be, _h in hrand_cands:
        uniq[le] = koff
        uniq[be] = koff
    print("[*] 候选 hash_rand: %s" % [hex(x) for x in uniq])
    for hr in uniq:
        key, seed = get_key_hash(SIGN_KEY, hr)
        for src_name, src in (("A[9:-2]", bytes(plain[9:-2])),
                              ("B[9:]", bytes(plain[9:]))):
            data = bytearray(src)
            for i in range(len(data)):
                data[i] ^= seed[~i & 3]
            data = data[::-1]
            for drop in (8, 0):
                d = bytes(data[drop:])
                try:
                    proto = xmxor_inv(d, bytes(key))
                except ValueError:
                    continue
                ok = (proto[:4] == MAGIC[:4] or b"3839455012295091" in proto
                      or b"1611921764" in proto)
                print("    hr=%08x %s drop=%d -> %s head=%s"
                      % (hr, src_name, drop,
                         "命中!" if ok else "未中", proto[:16].hex()))
                if ok:
                    with open("_dbg_eng_proto.bin", "wb") as f:
                        f.write(proto)


if __name__ == "__main__":
    main()

