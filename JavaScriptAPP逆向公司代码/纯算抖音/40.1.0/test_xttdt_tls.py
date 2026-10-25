# -*- coding: utf-8 -*-
"""判别实验: x-tt-dt(设备token) 与 TLS/HTTP2 指纹 对 error_code 7 的影响。
全部走 kdlapi 独享代理, 同一代理内做 3 组对照, 只变单一变量。"""
import io
import json
import sys
import time
import importlib
from urllib.parse import urlencode

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import bd_ticket_guard as _bd
if not hasattr(_bd, "tg_signer"):
    _bd.tg_signer = None  # 正式.py 顶层 import 占位

mod = importlib.import_module("1")
import demo
demo.USE_TICKET_GUARD = False  # 与 正式.py 生产形态对齐: 不发 ticket-guard 头
from demo import generate_signatures

import requests as std_requests
from curl_cffi import requests as cffi_requests

# 真实抓包设备
devices, dev = mod.build_device_from_data(mod.MANUAL_DEVICE_DATA)
devices, dev = mod.normalize_app_version(devices, dev)

# kdlapi 独享代理 (同一代理跑完全部对照, 隔离 IP 变量)
API = ("https://dps.kdlapi.com/api/getdps/?secret_id=oi8ju1u5zuqnjtnnnbmt"
       "&signature=cg0m1khczvq2sgaqxngygmjpm4tyuj8f&num=1&format=text&sep=1&f_auth=1&generateType=1")
ptext = std_requests.get(API, timeout=20).text.strip()
px = mod.build_proxy(ptext)
print("[*] kdlapi 代理:", ptext.split(":")[0])

host = "api5-normal-lq.amemv.com"
url = f"https://{host}/passport/safe/query_account/"
ts = int(time.time())

params = {
    "passport-sdk-version": mod.PASSPORT_SDK_VERSION,
    "request_from_account_sdk": "1",
    "is_from_ttaccountsdk": "1",
    "iid": dev["iid"],
    "device_id": dev["device_id"],
    "ac": "wifi",
    "channel": dev["channel"],
    "aid": dev["aid"],
    "app_name": dev["app_name"],
    "version_code": dev["version_code"],
    "version_name": dev["version_name"],
    "device_platform": "android",
    "os": "android",
    "ssmix": "a",
    "device_type": dev["device_type"],
    "device_brand": dev["device_brand"],
    "language": "zh",
    "os_api": str(dev["os_api"]),
    "os_version": dev["os_version"],
    "mcc_mnc": dev["mcc_mnc"],
    "manifest_version_code": dev["manifest_version_code"],
    "resolution": dev["resolution"],
    "dpi": dev["dpi"],
    "update_version_code": dev["update_version_code"],
    "_rticket": str(ts * 1000),
    "package": "com.ss.android.ugc.aweme",
    "first_launch_timestamp": str(dev.get("first_launch_timestamp") or ts),
    "last_deeplink_update_version_code": "0",
    "cpu_support64": "true",
    "host_abi": "arm64-v8a",
    "is_guest_mode": "0",
    "app_type": "normal",
    "minor_status": "0",
    "appTheme": "light",
    "is_preinstall": "0",
    "need_personal_recommend": "1",
    "is_android_pad": "0",
    "is_android_fold": "0",
    "ts": str(ts),
    "cdid": dev["cdid"],
    "cronet_version": mod.CRONET_VERSION,
    "ttnet_version": mod.TTNET_VERSION,
    "use_store_region_cookie": "1",
}

body = {
    "is_vcd": "1",
    "reg_cookie_opt": "true",
    "ttnet_sdk_version": mod.TTNET_SDK_VERSION,
    "auth_sdk_version": mod.AUTH_SDK_VERSION,
    "enter_from": "recover",
    "hide_user_name_v3": "1",
    "mix_mode": "1",
    "area_code": "86",
    "account_app_language": "zh",
    "mobile": mod.py_account_password("13800138000", "86"),
    "language": "zh",
    "query_type": "0",
    "multi_login": "1",
    "account_api_standard": "emo_douyin_account_recover",
    "scene": "find_account",
    "sec_sdk_version": mod.SEC_SDK_VERSION,
    "account_sdk_source": "app",
    "passport_support_flow": mod.PASSPORT_SUPPORT_FLOW,
    "verify_sdk_version": mod.VERIFY_SDK_VERSION,
}
payload = urlencode(body).encode("utf-8")

base_headers = {
    "host": host,
    "user-agent": dev["ua"],
    "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
    "sdk-version": "2",
    "passport-sdk-version": mod.PASSPORT_SDK_VERSION,
    "x-vc-bdturing-sdk-version": mod.VERIFY_SDK_VERSION,
    "x-tt-request-tag": "s=0;p=0",
    "x-tt-ttnet-origin-host": host,
    "x-ss-dp": "1128",
    "x-bd-kmsv": "1",
    "accept-encoding": "gzip, deflate, br",
    "cookie": f"install_id={dev['iid']}; store-region=cn-hb;",
}

cases = [
    ("A: x-tt-dt有 + chrome99_android", True, "chrome99_android"),
    ("B: x-tt-dt无 + chrome99_android", False, "chrome99_android"),
    ("C: x-tt-dt有 + curl默认TLS", True, None),
]

for name, with_dt, imp in cases:
    headers = dict(base_headers)
    if with_dt and devices.get("device_token"):
        headers["x-tt-dt"] = devices["device_token"]

    sign = generate_signatures(
        surl=url, params=params, devices=devices, data=payload,
        common=None, header=headers, lanusk="",
    )
    try:
        kw = dict(
            url=sign["signed_url"], headers=sign["headers"], data=payload,
            http_version=2, verify=False, proxies=px, timeout=20,
        )
        if imp:
            kw["impersonate"] = imp
        resp = cffi_requests.post(**kw)
        out = resp.text[:220]
    except Exception as e:
        out = f"请求异常: {e}"
    print(f"[{name}] {out}")
    time.sleep(2)

