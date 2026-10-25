# -*- coding: utf-8 -*-
"""test_drop_hdr.py — 判别服务端是否强制要求 x-perseus / x-medusa。
基线: 静态 medusa/perseus + 动态(包时间)helios = 已验证 1105 受理。
用法: python test_drop_hdr.py perseus|medusa|both"""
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
from xhEncrypt import encrypt_helios
import zstandard as zstd
from curl_cffi import requests as cffi_requests

DROP = sys.argv[1] if len(sys.argv) > 1 else "perseus"
PKG_TS = 1788485496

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
headers["x-helios"] = encrypt_helios(PKG_TS)   # 已验证的动态 helios
if DROP in ("perseus", "both"):
    headers.pop("x-perseus", None)
if DROP in ("medusa", "both"):
    headers.pop("x-medusa", None)
print("[*] 实验组: 去掉 %s, 其余为已验证工作配置" % DROP)

resp = cffi_requests.post(
    REPLAY_URL, headers=headers, cookies=REPLAY_COOKIES, data=BODY,
    http_version=2, verify=False, timeout=20,
)
print("=" * 60)
print("状态码:", resp.status_code)
try:
    j = resp.json()
    print(">>> error_code =", j.get("data", {}).get("error_code"),
          "message =", j.get("message"))
except Exception:
    print("响应文本:", resp.text[:200])

