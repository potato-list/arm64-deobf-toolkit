# -*- coding: utf-8 -*-
"""修正扫描: SM3 消息 (key32+rand4+key32) 填充后第二 key 副本被打断,
正确特征 = buf[i+36:i+64] == buf[i:i+28] (28B 部分重复)。
生成 medusa 后全可写内存扫描 + IV 现场 dump。"""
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
    hits = []
    dumps_saved = []
    for region in uc.mem_regions():
        rb, re_, perms = region[0], region[1], region[2]
        if not (perms & 2):
            continue
        try:
            sz = re_ - rb + 1
            data = bytes(uc.mem_read(rb, sz))
        except Exception:
            continue
        start = 0
        while True:
            i = data.find(CUST_IV, start)
            if i < 0:
                break
            iv_addrs.append(rb + i)
            start = i + 1
        # 28B 部分重复特征
        n = len(data)
        for i in range(0, n - 128):
            k0 = data[i:i + 4]                 # 前 4 字节锚 (避免全滑窗慢)
            if k0 == b"\x00\x00\x00\x00" or k0.count(0) == 4:
                continue
            if data[i + 36:i + 64] == data[i:i + 28]:
                hits.append((rb + i, data[i:i + 68]))
    print("[*] IV 现场: %s" % [hex(a) for a in iv_addrs])
    print("[*] 28B 部分重复消息: %d 处" % len(hits))
    seen = set()
    for addr, msg in hits[:30]:
        k = msg[:32]
        rand = msg[32:36]
        key_hex = k.hex()
        tag = "" if key_hex not in seen else " (同key)"
        seen.add(key_hex)
        print("  @%x key=%s rand=%s (LE=%08x)%s"
              % (addr, key_hex, rand.hex(),
                 int.from_bytes(rand, "little"), tag))
    for a in iv_addrs[:4]:
        try:
            dumps_saved.append((hex(a),
                                bytes(uc.mem_read(a - 0x400, 0x800)).hex()))
        except Exception:
            pass
    with open("_sm3_msgs.json", "w") as f:
        json.dump({"hits": [(hex(a), m.hex()) for a, m in hits[:60]],
                   "iv_dumps": dumps_saved}, f, indent=1)
    print("[*] 已存 _sm3_msgs.json")


if __name__ == "__main__":
    main()

