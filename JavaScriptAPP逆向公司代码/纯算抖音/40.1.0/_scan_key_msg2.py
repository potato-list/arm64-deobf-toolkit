# -*- coding: utf-8 -*-
"""扫描 v2: 只扫 VM scratch/heap 高地址区, 过滤周期模式;
dump VM scratch IV 周边大块内存供离线分析。"""
import base64
import io
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from xperseus import generate, _get_emu

CUST_IV = bytes.fromhex("fbf2e079")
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


def periodic(b):
    for p in (1, 2, 4, 8):
        if len(b) % p == 0 and b[:p] * (len(b) // p) == b:
            return True
    return False


def main():
    emu = _get_emu(verbose=False)
    uc = emu.uc
    print("[*] 生成 medusa...")
    sigs = generate(URL, HEADERS, freeze_ts=1788485500)
    blob = base64.b64decode(sigs["x-medusa"])
    print("[*] hdr: %s" % blob[:24].hex())
    with open("_engine_sigs.json", "w", encoding="utf-8") as f:
        json.dump(sigs, f, ensure_ascii=False, indent=1)

    iv_addrs = []
    for region in uc.mem_regions():
        rb, re_, perms = region[0], region[1], region[2]
        if not (perms & 2) or rb < 0x1000000:
            continue
        try:
            data = bytes(uc.mem_read(rb, re_ - rb + 1))
        except Exception:
            continue
        start = 0
        while True:
            i = data.find(CUST_IV, start)
            if i < 0:
                break
            iv_addrs.append(rb + i)
            start = i + 1
    print("[*] scratch IV: %s" % [hex(a) for a in iv_addrs])

    # IV 周边大 dump (±0x2000)
    for j, a in enumerate(iv_addrs[:6]):
        try:
            buf = bytes(uc.mem_read(a - 0x2000, 0x4000))
            with open("_iv_dump_%d.bin" % j, "wb") as f:
                f.write(buf)
            print("[*] dump %d: @%x ±0x2000 -> _iv_dump_%d.bin"
                  % (j, a, j))
        except Exception as e:
            print("[-] dump fail @%x: %r" % (a, e))

    # 28B 部分重复 (只扫 IV 周边 ±0x8000 + 全高区限流)
    hits = []
    scan_zones = [(a - 0x8000, a + 0x8000) for a in iv_addrs]
    for region in uc.mem_regions():
        rb, re_, perms = region[0], region[1], region[2]
        if not (perms & 2) or rb < 0x1000000:
            continue
        try:
            data = bytes(uc.mem_read(rb, re_ - rb + 1))
        except Exception:
            continue
        n = len(data)
        for i in range(0, n - 128):
            k0 = data[i:i + 4]
            if k0.count(0) == 4:
                continue
            if data[i + 36:i + 64] == data[i:i + 28]:
                msg = data[i:i + 68]
                if periodic(msg[:32]) or periodic(msg[36:68]):
                    continue
                hits.append((rb + i, msg.hex()))
                if len(hits) >= 200:
                    break
        if len(hits) >= 200:
            break
    print("[*] 28B 部分重复: %d 处" % len(hits))
    seen = set()
    for addr, mh in hits:
        k = mh[:64]
        if k in seen:
            continue
        seen.add(k)
        print("  @%s key=%s rand=%s"
              % (addr, mh[:64], mh[64:68]))
    with open("_sm3_msgs2.json", "w") as f:
        json.dump(hits, f, indent=1)


if __name__ == "__main__":
    main()

