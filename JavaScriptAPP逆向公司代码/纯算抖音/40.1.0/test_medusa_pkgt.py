# -*- coding: utf-8 -*-
"""E1: 动态 medusa(信任包时间戳) + 静态 helios/perseus。
理论: 静态 medusa 内嵌 khronos=1788485500 (信任包批次), T1 失败因用了当前
时间 (差 2 天)。gen_medusa 改用 PKG_TS 后应被受理。
信号: 主号 13797321993 滑块冷却态 -> 1105=受理 / 7=拒绝。
用法: python test_medusa_pkgt.py [medusa_ts] [helios: static|dyn]"""
import io
import sys
import time
import random
import hashlib
import urllib.parse

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import demo
from demo import (
    REPLAY_URL, REPLAY_STATIC_HEADERS, REPLAY_COOKIES, encrypt_mobile,
    encrypt_gorgon, url_encode,
)
from xmEncrypt import gen_medusa
from xhEncrypt import encrypt_helios
from decode_medusa import decode_medusa
import zstandard as zstd
from curl_cffi import requests as cffi_requests

MEDUSA_TS = int(sys.argv[1]) if len(sys.argv) > 1 else 1788485496
HELIOS_MODE = sys.argv[2] if len(sys.argv) > 2 else "static"

DEVICES = {
    "device_id": "2825063062062503",
    "iid": "2838290851722867",
    "device_token": "AAATOH5IVZFNNUJZPFYAZVF7R63I3TLWMYVQ67BOVJBYR5PRTEGUWC7CF53EBCCKJZQ4KO65DDFRIBTL6GHDQJGXVKSNZ5VIKJTKNY4EIXXP6TMTFYBEVXC2C2RDYH74NEFAMSN2M34U3MY5KOINSPQ",
    "user-agent": "com.ss.android.ugc.aweme/400101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:e6bfb5f9 2026-08-07 QuicVersion:92fba84e 2026-08-05)",
    "device_platform": "android",
    "os_version": "13",
    "version_name": "40.1.0",
    "device_model": "SM-G780G",
    "device_brand": "samsung",
}

form = {
    "is_vcd": "1", "reg_cookie_opt": "true",
    "ttnet_sdk_version": "4.2.301.7-douyin",
    "auth_sdk_version": "4.7.7-rc.21", "enter_from": "recover",
    "hide_user_name_v3": "1", "mix_mode": "1", "area_code": "86",
    "account_app_language": "zh",
    "mobile": encrypt_mobile("+86 13797321993"),
    "language": "zh", "query_type": "0", "multi_login": "1",
    "account_api_standard": "emo_douyin_account_recover",
    "scene": "find_account", "sec_sdk_version": "67765248",
    "account_sdk_source": "app",
    "passport_support_flow": "choose_account,captcha,real_name_check,verify",
    "verify_sdk_version": "4.2.0.cn", "is_from_iesaccountsaas": "1",
}
BODY = zstd.ZstdCompressor().compress(urllib.parse.urlencode(form).encode())
STUB = hashlib.md5(BODY).hexdigest().upper()
URL_PARAMS = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(REPLAY_URL).query))

khronos = int(time.time())
headers = dict(REPLAY_STATIC_HEADERS)
headers["x-ss-stub"] = STUB
headers["x-khronos"] = str(khronos)
headers["x-gorgon"] = encrypt_gorgon(
    BODY, url_encode(URL_PARAMS), khronos, random.randint(0, 0xFFFF),
    headers["content-type"],
)

# 动态 medusa: 信任包时间戳
m = gen_medusa(REPLAY_URL, URL_PARAMS, DEVICES, BODY, MEDUSA_TS, "",
               dataType=headers["content-type"])
headers["x-medusa"] = m

# 自检: 解回 proto 确认内嵌时间
kh2, hr, xr, cb, proto = decode_medusa(m)
print("[*] 动态 medusa 自检: khronos=%d (期望 %d)" % (kh2, MEDUSA_TS))

if HELIOS_MODE == "dyn":
    h = encrypt_helios(MEDUSA_TS)
    headers["x-helios"] = h
    print("[*] 动态 helios: ts=%d" % MEDUSA_TS)
else:
    print("[*] helios 保持静态")

resp = cffi_requests.post(
    REPLAY_URL, headers=headers, cookies=REPLAY_COOKIES, data=BODY,
    http_version=2, verify=False, timeout=20,
)
print("=" * 60)
print("状态码:", resp.status_code)
try:
    j = resp.json()
    print("响应JSON:", j)
    print(">>> error_code =", j.get("data", {}).get("error_code"),
          "message =", j.get("message"))
except Exception:
    print("响应文本:", resp.text[:200])

