# -*- coding: utf-8 -*-
"""判别实验: query_account 换 aweme.snssdk.com 域名 (search 探针已证明该域名风控放行)。"""
import io
import sys
import time
import importlib
from urllib.parse import urlencode

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import bd_ticket_guard as _bd
if not hasattr(_bd, "tg_signer"):
    _bd.tg_signer = None

mod = importlib.import_module("1")
import demo
demo.USE_TICKET_GUARD = False
from demo import generate_signatures

import requests as std_requests
from curl_cffi import requests as cffi_requests

devices, dev = mod.build_device_from_data(mod.MANUAL_DEVICE_DATA)
devices, dev = mod.normalize_app_version(devices, dev)

API = ("https://dps.kdlapi.com/api/getdps/?secret_id=oi8ju1u5zuqnjtnnnbmt"
       "&signature=cg0m1khczvq2sgaqxngygmjpm4tyuj8f&num=1&format=text&sep=1&f_auth=1&generateType=1")
ptext = std_requests.get(API, timeout=20).text.strip()
px = mod.build_proxy(ptext)
print("[*] kdlapi 代理:", ptext.split(":")[0])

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
    "mobile": mod.py_account_password("13797321993", "86"),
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

for host in ("aweme.snssdk.com", "api5-normal-lq.amemv.com"):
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
    headers = {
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
        "x-tt-dt": devices["device_token"],
    }
    sign = generate_signatures(
        surl=url, params=params, devices=devices, data=payload,
        common=None, header=headers, lanusk="",
    )
    try:
        resp = cffi_requests.post(
            sign["signed_url"], headers=sign["headers"], data=payload,
            http_version=2, verify=False, proxies=px,
            impersonate="chrome99_android", timeout=20,
        )
        print(f"[{host}] {resp.text[:180]}")
    except Exception as e:
        print(f"[{host}] 异常: {e}")
    time.sleep(2)

