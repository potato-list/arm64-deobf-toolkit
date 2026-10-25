# -*- coding: utf-8 -*-
"""生成 medusa 后, 在同一进程内扫描可写内存:
1) 自定义 SM3 IV (0x79e0f2fb...) / 标准 SM3 IV -> SM3 现场定位
2) 现场附近 dump, 找 32B 重复块 (key32+rand4+key32) -> 真实 sign key + hash_rand
"""
import io
import json
import os
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from xperseus import generate, _get_emu

CUST_IV = bytes.fromhex("fbf2e079")          # 0x79e0f2fb LE
STD_IV = bytes.fromhex("6f168073")           # 0x7380166f LE
T0 = bytes.fromhex("1945cc79")               # 0x79cc4519 LE (SM3 Tj)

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


def find_all(data, pat, base, limit=200):
    out, start = [], 0
    while True:
        i = data.find(pat, start)
        if i < 0:
            break
        out.append(base + i)
        start = i + 1
        if len(out) >= limit:
            break
    return out


def main():
    print("[*] 引擎初始化 + 生成 medusa (本进程)...")
    emu = _get_emu(verbose=False)
    uc = emu.uc
    sigs = generate(URL, HEADERS, freeze_ts=1788485500)
    with open("_engine_sigs.json", "w", encoding="utf-8") as f:
        json.dump(sigs, f, ensure_ascii=False, indent=1)
    med = sigs.get("x-medusa", "")
    print("[*] medusa %d chars: %s..." % (len(med), med[:48]))
    import base64
    blob = base64.b64decode(med)
    print("[*] medusa blob %d bytes, hdr: %s" % (len(blob), blob[:24].hex()))

    iv_cust, iv_std, iv_t = [], [], []
    results = {}
    for region in uc.mem_regions():
        rb, re_, perms = region[0], region[1], region[2]
        if not (perms & 2):        # 只扫可写 (UC_PROT_WRITE=2)
            continue
        try:
            data = bytes(uc.mem_read(rb, re_ - rb + 1))
        except Exception:
            continue
        base = rb
        for h, lst in ((CUST_IV, iv_cust), (STD_IV, iv_std), (T0, iv_t)):
            lst.extend(find_all(data, h, base))
    print("[*] 可写内存: 自定义IV %d 处, 标准IV %d 处, SM3-T0 %d 处"
          % (len(iv_cust), len(iv_std), len(iv_t)))
    results["cust_iv"] = [hex(a) for a in iv_cust[:50]]
    results["std_iv"] = [hex(a) for a in iv_std[:50]]

    # 在 IV 现场附近找 32B 重复块
    def dump_around(addr, before=0x300, after=0x300):
        try:
            return bytes(uc.mem_read(addr - before, before + after))
        except Exception:
            return b""

    key_hits = []
    for tag, ivs in (("CUST", iv_cust), ("STD", iv_std)):
        for a in ivs[:20]:
            buf = dump_around(a)
            n = len(buf)
            for i in range(0, n - 68):
                k1 = buf[i:i + 32]
                if k1 == buf[i + 36:i + 68] and k1.count(0) < 28:
                    key_hits.append((tag, a, i, k1, buf[i + 32:i + 36]))
                    if len(key_hits) > 20:
                        break
    print("[*] 32B 重复块命中 %d 处" % len(key_hits))
    seen = set()
    for tag, a, i, k1, rand in key_hits:
        kk = k1.hex()
        mark = "" if kk not in seen else " (重复)"
        seen.add(kk)
        print("  [%s] iv@%x buf@%x key=%s rand=%s (LE=%08x)%s"
              % (tag, a, a - 0x300 + i, kk[:32] + "...", rand.hex(),
                 struct.unpack("<I", rand)[0], mark))
    results["keys"] = [(t, hex(a), i, k.hex(), r.hex()) for t, a, i, k, r in key_hits]

    # 补充: 无 IV 锚点的全可写区 32B 重复扫描 (限 2MB/region, 已含 medusa 现场)
    if not key_hits:
        print("[*] IV 锚点未中 -> 全可写区 32B 重复扫描...")
        total = 0
        for region in uc.mem_regions():
            rb, re_, perms = region[0], region[1], region[2]
            if not (perms & 2):
                continue
            try:
                sz = re_ - rb + 1
                data = bytes(uc.mem_read(rb, min(sz, 2 << 20)))
            except Exception:
                continue
            b0 = rb
            for i in range(0, len(data) - 68, 1):
                k1 = data[i:i + 32]
                if k1 == data[i + 36:i + 68] and k1.count(0) < 28:
                    print("  @%x key=%s rand=%s"
                          % (b0 + i, k1.hex(), data[i + 32:i + 36].hex()))
                    key_hits.append(("ALL", b0 + i, i, k1, data[i + 32:i + 36]))
                    total += 1
                    if total > 15:
                        break
    with open("_sm3ctx_scan.json", "w") as f:
        json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()

