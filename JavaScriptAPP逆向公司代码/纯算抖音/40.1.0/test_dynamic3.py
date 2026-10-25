# -*- coding: utf-8 -*-
"""判别: 动态 medusa/helios/perseus 的哪个来源导致 error 7。
信号: 主号 13797321993 处于 1105 滑块冷却态 -> 返回 1105/success=组合被受理,
返回 7=组合被交叉校验拒绝。"""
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
    encrypt_gorgon, gen_xperseus, url_encode,
)
from xmEncrypt import gen_medusa
from xhEncrypt import encrypt_helios
import zstandard as zstd
from curl_cffi import requests as cffi_requests

DEVICES = {
    "device_id": "2825063062062503",
    "iid": "2838290851722867",
    "device_token": "AAATOH5IVZFNNUJZPFYAZVF7R63I3TLWMYVQ67BOVJBYR5PRTEGUWC7CF53EBCCKJZQ4KO65DDFRIBTL6GHDQJGXVKSNZ5VIKJTKNY4EIXXP6TMTFYBEVXC2C2RDYH74NEFAMSN2M34U3MY5KOINSPQ",
    "user-agent": "com.ss.android.ugc.aweme/400101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:e6bfb5f9 2026-08-07 QuicVersion:92fba84e 2026-08-05)",
    "device_platform": "android",
    "os_version": "13",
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


def run(name, medusa_src, helios_src, perseus_src):
    khronos = int(time.time())
    headers = dict(REPLAY_STATIC_HEADERS)
    headers["x-ss-stub"] = STUB
    headers["x-khronos"] = str(khronos)
    headers["x-gorgon"] = encrypt_gorgon(
        BODY, url_encode(URL_PARAMS), khronos, random.randint(0, 0xFFFF),
        headers["content-type"],
    )

    # 引擎一次算全套 (输入与发送头一致)
    ep = {k: str(v) for k, v in headers.items() if not k.startswith((
        "x-gorgon", "x-khronos", "x-ladon", "x-argus", "x-helios",
        "x-medusa", "x-perseus", "x-neptune",
    ))}
    eng = gen_xperseus(REPLAY_URL, ep, freeze_ts=khronos)

    headers["x-ladon"] = eng["x-ladon"]
    headers["x-argus"] = eng["x-argus"]

    if medusa_src == "pure":
        headers["x-medusa"] = gen_medusa(
            REPLAY_URL, URL_PARAMS, DEVICES, BODY, khronos, "",
            dataType=headers["content-type"],
        )
    elif medusa_src == "engine":
        headers["x-medusa"] = eng["x-medusa"]

    if helios_src == "pure":
        headers["x-helios"] = encrypt_helios(khronos, rand=0)
    elif helios_src == "engine":
        headers["x-helios"] = eng["x-helios"]

    if perseus_src == "engine":
        headers["x-perseus"] = eng["x-perseus"]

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


run("T7 全静态(对照组)", "static", "static", "static")

