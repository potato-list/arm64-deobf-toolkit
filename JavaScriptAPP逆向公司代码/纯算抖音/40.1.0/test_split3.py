# -*- coding: utf-8 -*-
"""拆分定位: 动态 helios / 动态 medusa(重加密) 哪一件被服务端拒绝。
E1: helios 动态(包时间戳) + medusa 静态 + perseus 静态
E2: helios 静态 + medusa 动态重加密 + perseus 静态
T7: 全静态 (对照组, 预期 1105)"""
import io
import sys
import time
import random
import hashlib
import urllib.parse

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from demo import (
    REPLAY_URL, REPLAY_STATIC_HEADERS, REPLAY_COOKIES, REPLAY_TS,
    encrypt_mobile, encrypt_gorgon, gen_xperseus, url_encode,
)
from xhEncrypt import encrypt_helios
from decode_medusa import reencrypt_medusa
import zstandard as zstd
from curl_cffi import requests as cffi_requests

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

DYN_HELIOS = encrypt_helios(REPLAY_TS)
DYN_MEDUSA = reencrypt_medusa(REPLAY_STATIC_HEADERS["x-medusa"])


def run(name, helios, medusa):
    khronos = int(time.time())
    headers = dict(REPLAY_STATIC_HEADERS)
    headers["x-ss-stub"] = STUB
    headers["x-helios"] = helios
    headers["x-medusa"] = medusa
    headers["x-khronos"] = str(khronos)
    headers["x-gorgon"] = encrypt_gorgon(
        BODY, url_encode(URL_PARAMS), khronos, random.randint(0, 0xFFFF),
        headers["content-type"],
    )
    ep = {k: str(v) for k, v in headers.items() if not k.startswith((
        "x-gorgon", "x-khronos", "x-ladon", "x-argus", "x-helios",
        "x-medusa", "x-perseus", "x-neptune",
    ))}
    eng = gen_xperseus(REPLAY_URL, ep, freeze_ts=khronos)
    headers["x-ladon"] = eng["x-ladon"]
    headers["x-argus"] = eng["x-argus"]
    resp = cffi_requests.post(
        REPLAY_URL, headers=headers, cookies=REPLAY_COOKIES, data=BODY,
        http_version=2, verify=False, timeout=20,
    )
    import json
    try:
        code = resp.json().get("data", {}).get("error_code")
        msg = resp.json().get("message")
    except Exception:
        code, msg = "?", resp.text[:80]
    print(f"[{name}] error_code={code} message={msg}")
    time.sleep(3)


run("E1 helios动态+medusa静态", DYN_HELIOS, REPLAY_STATIC_HEADERS["x-medusa"])
run("E2 helios静态+medusa动态", REPLAY_STATIC_HEADERS["x-helios"], DYN_MEDUSA)
run("T7 全静态(对照)", REPLAY_STATIC_HEADERS["x-helios"],
    REPLAY_STATIC_HEADERS["x-medusa"])
