# -*- coding: utf-8 -*-
"""T2'-probe: 动态 helios(新鲜随机) + 包时间戳 1788485496。
理论: 服务端校验 helios 内嵌时间与信任包(bd-ticket-guard timestamp/x-bb-signal/
medusa/perseus 批次)一致性; T2 失败因用了当前时间。
用法: python test_helios_pkgt.py [helios_time]  (默认 1788485496)"""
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

PKG_TS = int(sys.argv[1]) if len(sys.argv) > 1 else 1788485496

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

# 动态 helios: 新鲜随机 + 包时间戳
h = encrypt_helios(PKG_TS)
headers["x-helios"] = h

# 自检: 解密确认内嵌内容
from decode_medusa import decrypt_helios_b64
rand, plain = decrypt_helios_b64(h)
print("[*] 动态 helios: rand=%s plain=%r" % (rand.hex(), plain))

resp = cffi_requests.post(
    REPLAY_URL, headers=headers, cookies=REPLAY_COOKIES, data=BODY,
    http_version=2, verify=False, timeout=20,
)
print("=" * 60)
print("状态码:", resp.status_code)
try:
    j = resp.json()
    print("响应JSON:", j)
    print(">>> error_code =", j.get("data", {}).get("error_code"), "message =", j.get("message"))
except Exception:
    print("响应文本:", resp.text[:200])

