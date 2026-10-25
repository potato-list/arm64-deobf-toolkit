# -*- coding: utf-8 -*-
"""判别实验: 卖家 ref 测试设备 + 全新随机手机号 on query_account。"""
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

API = ("https://dps.kdlapi.com/api/getdps/?secret_id=oi8ju1u5zuqnjtnnnbmt"
       "&signature=cg0m1khczvq2sgaqxngygmjpm4tyuj8f&num=1&format=text&sep=1&f_auth=1&generateType=1")
ptext = std_requests.get(API, timeout=20).text.strip()
px = mod.build_proxy(ptext)
print("[*] kdlapi 代理:", ptext.split(":")[0])

host = "api5-normal-lq.amemv.com"


def run_case(name, dev_data, phone, version_400900=False):
    devices, dev = mod.build_device_from_data(dev_data)
    devices, dev = mod.normalize_app_version(devices, dev)
    if version_400900:
        # ref 抓包的版本号/UA 形态
        devices["version_code"] = "400900"
        dev["version_code"] = "400900"
        dev["version_name"] = "40.9.0"
        dev["manifest_version_code"] = "400901"
        dev["update_version_code"] = "40090500"
        dev["ua"] = "com.ss.android.ugc.aweme/400901 (Linux; U; Android 14; zh_CN; LE2110; Build/RKQ1.211119.001;)"
        devices["user-agent"] = dev["ua"]
        dev["device_type"] = "LE2110"
        dev["device_brand"] = "OnePlus"
        devices["device_type"] = "LE2110"
        devices["device_brand"] = "OnePlus"
        dev["os_version"] = "14"
        devices["os_version"] = "14"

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
        "mobile": mod.py_account_password(phone, "86"),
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
    }
    if devices.get("device_token"):
        headers["x-tt-dt"] = devices["device_token"]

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
        print(f"[{name}] {resp.text[:180]}")
    except Exception as e:
        print(f"[{name}] 异常: {e}")
    time.sleep(2)


# Case 1: 卖家 ref 测试设备 + ref 版本形态 + 随机手机号
ref_dev = {
    "iid": "17978832456789",
    "device_id": "3839455012295091",
    "cdid": "12345678-1234-1234-1234-123456789012",
    "openudid": "5269d4cb397e9e6d",
    "clientudid": "3a0d84b3-c83a-4365-8b12-afcda0963c2e",
    "channel": "huawei_1128_64",
    "os_version": "14",
    "os_api": 34,
    "device_model": "LE2110",
    "device_type": "LE2110",
    "device_brand": "OnePlus",
    "device_manufacturer": "OnePlus",
    "cpu_abi": "arm64-v8a",
    "density_dpi": 480,
    "display_density": "xxhdpi",
    "resolution": "1080*2400",
    "rom": "RKQ1.211119.001",
    "rom_version": "RKQ1.211119.001",
    "fingerprint": "OnePlus/LE2110/OP4F2F:14/RKQ1.211119.001/user/release-keys",
    "secDeviceToken": "",
    "device_token": "",
    "mcc_mnc": "46007",
}
run_case("ref设备+40.9+随机号", ref_dev, "13712345678", version_400900=True)

# Case 2: 抓包真实设备 + 全新随机手机号
run_case("抓包设备+全新号", mod.MANUAL_DEVICE_DATA, "19512345678")

