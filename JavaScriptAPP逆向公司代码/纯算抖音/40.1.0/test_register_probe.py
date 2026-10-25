# -*- coding: utf-8 -*-
"""探测 passport/device/register/: 验证 passport 域是否对未注册设备整体关闭,
还是只有 query_account 需要 valid 设备凭据。"""
import io
import sys
import time
import importlib
import random
import uuid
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

API = ("https://dps.kdlapi.com/api/getdps/?secret_id=oi8ju1u5zuqnjtnnnbmt"
       "&signature=cg0m1khczvq2sgaqxngygmjpm4tyuj8f&num=1&format=text&sep=1&f_auth=1&generateType=1")
ptext = std_requests.get(API, timeout=20).text.strip()
px = mod.build_proxy(ptext)
print("[*] kdlapi 代理:", ptext.split(":")[0])

host = "api5-normal-lq.amemv.com"
url = f"https://{host}/passport/device/register/"

ts = int(time.time())
cdid = str(uuid.uuid4())
openudid = uuid.uuid4().hex[:16]

params = {
    "passport-sdk-version": mod.PASSPORT_SDK_VERSION,
    "iid": "",
    "device_id": "",
    "ac": "wifi",
    "channel": "huawei_1128_64",
    "aid": "1128",
    "app_name": "aweme",
    "version_code": "400100",
    "version_name": "40.1.0",
    "device_platform": "android",
    "os": "android",
    "ssmix": "a",
    "device_type": "SM-G780G",
    "device_brand": "samsung",
    "language": "zh",
    "os_api": "33",
    "os_version": "13",
    "manifest_version_code": "400101",
    "resolution": "1080*2267",
    "dpi": "480",
    "update_version_code": "40109900",
    "_rticket": str(ts * 1000),
    "package": "com.ss.android.ugc.aweme",
    "first_launch_timestamp": str(ts),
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
    "cdid": cdid,
    "cronet_version": mod.CRONET_VERSION,
    "ttnet_version": mod.TTNET_VERSION,
}

body = {
    "bd_did": "",
    "cpuid": uuid.uuid4().hex[:32],
    "cpu_model": "Qualcomm Technologies, Inc SM7325",
    "device_id": "",
    "device_platform": "android",
    "device_type": "SM-G780G",
    "device_brand": "samsung",
    "device_manufacturer": "samsung",
    "language": "zh",
    "mc": "".join(random.choice("0123456789abcdef") for _ in range(12)),
    "openudid": openudid,
    "clientudid": str(uuid.uuid4()),
    "cdid": cdid,
    "os_api": "33",
    "os_version": "13",
    "resolution": "1080*2267",
    "dpi": "480",
    "rom_version": "TP1A.220624.014",
    "serial_number": "",
    "sim_serial_number": "",
    "channel": "huawei_1128_64",
    "aid": "1128",
    "app_name": "aweme",
    "version_code": "400100",
    "version_name": "40.1.0",
    "update_version_code": "40109900",
    "manifest_version_code": "400101",
    "build_serial": "",
    "is_preinstall": "0",
    "is_system_app": "0",
    "is_jailbreak": "0",
    "gaid": "",
    "android_set_id": uuid.uuid4().hex[:16],
    "sec_device_token": "",
    "region": "cn",
    "tz_name": "Asia/Shanghai",
    "tz_offset": "28800",
}
payload = urlencode(body).encode("utf-8")

devices = {
    "device_id": "",
    "iid": "",
    "cdid": cdid,
    "openudid": openudid,
    "device_platform": "android",
    "os_version": "13",
    "device_type": "SM-G780G",
    "device_brand": "samsung",
}
dev_ua = ("com.ss.android.ugc.aweme/400101 (Linux; U; Android 13; zh_CN_#Hans; "
          "SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:e6bfb5f9 2026-08-07 "
          "QuicVersion:92fba84e 2026-08-05)")
headers = {
    "host": host,
    "user-agent": dev_ua,
    "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
    "sdk-version": "2",
    "passport-sdk-version": mod.PASSPORT_SDK_VERSION,
    "x-vc-bdturing-sdk-version": mod.VERIFY_SDK_VERSION,
    "x-tt-request-tag": "s=0;p=0",
    "x-tt-ttnet-origin-host": host,
    "x-ss-dp": "1128",
    "x-bd-kmsv": "1",
    "accept-encoding": "gzip, deflate, br",
}
devices["user-agent"] = dev_ua

sign = generate_signatures(
    surl=url, params=params, devices=devices, data=payload,
    common=None, header=headers, lanusk="",
)
try:
    resp = cffi_requests.post(
        sign["signed_url"], headers=sign["headers"], data=payload,
        http_version=2, verify=False, proxies=px,
        impersonate="chrome99_android", timeout=25,
    )
    print("[=] register 探测:", resp.text[:600])
except Exception as e:
    print("[-] 异常:", e)

