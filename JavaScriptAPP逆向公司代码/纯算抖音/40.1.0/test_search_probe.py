# -*- coding: utf-8 -*-
"""判别实验: 用 ref 抓包同款 search 接口(轻风控业务接口)发自己的签名请求。
若返回业务数据/需登录等正常响应 -> 客户端栈正常, query_account 被单独收紧;
若同样被拒 -> 全局指纹级拒绝。"""
import io
import sys
import json
import time
import importlib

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

# kdlapi 独享代理
API = ("https://dps.kdlapi.com/api/getdps/?secret_id=oi8ju1u5zuqnjtnnnbmt"
       "&signature=cg0m1khczvq2sgaqxngygmjpm4tyuj8f&num=1&format=text&sep=1&f_auth=1&generateType=1")
ptext = std_requests.get(API, timeout=20).text.strip()
px = mod.build_proxy(ptext)
print("[*] kdlapi 代理:", ptext.split(":")[0])

# ref 抓包的 URL 与 cronet 头 (设备参数保持 ref 原值, ts 由签名器刷新)
url = ("https://aweme.snssdk.com/aweme/v1/general/search/single/?keyword=test&offset=0"
       "&count=10&search_source=normal_search&device_id=3839455012295091&iid=17978832456789"
       "&aid=1128&version_code=400900&device_type=LE2110&device_brand=OnePlus"
       "&ts=1788322000&_rticket=1788322000000&cdid=12345678-1234-1234-1234-123456789012")

headers = {
    "host": "aweme.snssdk.com",
    "user-agent": "com.ss.android.ugc.aweme/400901 (Linux; U; Android 14; zh_CN; LE2110; Build/RKQ1.211119.001;)",
    "accept-encoding": "gzip",
    "sdk-version": "2",
    "aid": "1128",
    "accept": "application/json",
    "content-type": "application/x-www-form-urlencoded",
    "x-ss-dp": "1128",
}

devices = {
    "device_id": "3839455012295091",
    "iid": "17978832456789",
    "device_platform": "android",
    "os_version": "14",
}

sign = generate_signatures(
    surl=url, params=None, devices=devices, data=None,
    common=None, header=headers, lanusk="",
)
print("[*] x-khronos:", sign["headers"].get("x-khronos"),
      "| x-argus:", sign["headers"].get("x-argus", "")[:20])

try:
    resp = cffi_requests.post(
        sign["signed_url"], headers=sign["headers"], data=b"",
        http_version=2, verify=False, proxies=px,
        impersonate="chrome99_android", timeout=20,
    )
    body = resp.text
    print("[=] HTTP", resp.status_code, "| 长度:", len(body))
    print(body[:500])
except Exception as e:
    print("[-] 请求异常:", e)

