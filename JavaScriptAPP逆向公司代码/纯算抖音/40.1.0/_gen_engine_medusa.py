# -*- coding: utf-8 -*-
"""生成引擎 medusa (freeze_ts=1788485500 与 REPLAY 同秒) 存盘, 供 D5 已知明文破解"""
import io
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from demo import gen_xperseus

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

print("[*] 引擎计算中 (约 25s)...")
sigs = gen_xperseus(URL, HEADERS, freeze_ts=1788485500)
with open("_engine_sigs.json", "w", encoding="utf-8") as f:
    json.dump(sigs, f, ensure_ascii=False, indent=1)
print("[*] 已存 _engine_sigs.json")
for k, v in (sigs or {}).items():
    print("  %s: %s" % (k, (v[:60] + "...") if isinstance(v, str) and len(v) > 60 else v))

