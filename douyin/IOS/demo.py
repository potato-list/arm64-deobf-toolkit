# -*- coding: utf-8 -*-
import json
import sys
from pathlib import Path

# Fix Windows console UTF-8 output encoding
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

import requests
from Encrypt import Encrypt

# Try loading active registered device, fallback to baseline
devices_dir = Path(__file__).parent / "devices"
default_file = devices_dir / "default.json"
if default_file.exists():
    with open(default_file, "r", encoding="utf-8") as f:
        dev_rec = json.load(f)
else:
    dev_rec = {
        "device_id": "1778360607839611",
        "install_id": "1778360607843707",
        "device_token": "AAAT7C26G7ESRQZLTQQLDDQCZ32LFDP765N6O46QFIUJ4EXYHY2MUMVCN2L3QEN2WOEKHMVXIJEWONT7T3S6AKIUR5BWRGXG4AGCFSQRQZNKYBV5GUO7SQ2WGAI3M",
        "odin_tt": "7ade0fc2f49da2aa61fc07e5397d59fd11ca7ee14f7c61a8a32fb5f1fcd306cfaf0fbf40dd2c2a3b1dc9dfdd490de31f04d6001dfedee87bec81cc1b8d71e973cf380964533972a8eaa55b56595233da",
        "profile": {
            "device_type": "iPhone15,2",
            "os_version": "17.4",
            "cdid": "DDCDAD5A-CD94-4D3C-9403-E75E3CB7F185",
            "screen_width": "1179",
            "user_agent": "Aweme 40.5.0 rv:400500 (iPhone; iOS 17.4; zh_CN) Cronet"
        }
    }

prof = dev_rec.get("profile", {})
device_id = str(dev_rec.get("device_id"))
install_id = str(dev_rec.get("install_id", dev_rec.get("iid")))
device_token = dev_rec.get("device_token")
odin_tt = dev_rec.get("odin_tt") or "612246d4d17008d750a8f256fb70fdc579b99c2e50951e308bc81359ecf6cdc53b64a93cd08672afe855c6319222d9fcf2d3b11a63a3d04ec28737bf21212037787f26b8b52cb97501f865e31a3a04fa"

device_info = {"devicetoken": device_token, "device_id": device_id}
encrypt = Encrypt(device_info)


def post():
    aweme_id = "7512447087637417251"
    url = "https://aweme.snssdk.com/aweme/v1/aweme/detail/"
    params = {
        "in_sp_time": "0",
        "need_personal_recommend": "1",
        "version_code": "40.5.0",
        "app_name": "aweme",
        "app_version": "40.5.0",
        "device_id": device_id,
        "channel": "App Store",
        "aid": "1128",
        "minor_status": "0",
        "screen_width": prof.get("screen_width", "1179"),
        "cdid": prof.get("cdid", "DDCDAD5A-CD94-4D3C-9403-E75E3CB7F185"),
        "os_api": "18",
        "ac": "wifi",
        "os_version": prof.get("os_version", "17.4"),
        "package": "com.ss.iphone.ugc.aweme",
        "device_platform": "iphone",
        "build_number": "400500",
        "iid": install_id,
        "device_type": prof.get("device_type", "iPhone15,2"),
        "is_guest_mode": "1",
        "appTheme": "light"
    }
    data = {
        "aweme_id": aweme_id,
        "aweme_type": "0",
        "link_id": "",
        "location_permission": "1",
        "request_source": "140",
        "sec_user_id": "",
        "share_source": "copy",
    }
    cookie_str = f"odin_tt={odin_tt}; install_id={install_id}; store-region=cn-sd; store-region-src=did"
    headers = {
        "Host": "aweme.snssdk.com",
        "Connection": "keep-alive",
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": prof.get("user_agent", "Aweme 40.5.0 rv:400500 (iPhone; iOS 17.4; zh_CN) Cronet"),
        "Sdk-Version": "2",
        "X-Tt-Dt": device_token,
        "X-Ss-Dp": "1128",
        "Accept-Encoding": "gzip, deflate",
        "Cookie": cookie_str
    }
    sign = encrypt.sign_ios(
        url=url,
        data=data,
        params=params,
        header=headers,
        devices=device_info,
        prl="ios_v3"
    )
    print("[+] 签署后的六神签名:")
    for k, v in sign["header"].items():
        if k.startswith("X-"):
            print(f"    {k:15s}: {v}")

    resp = requests.post(sign["url"], headers=sign["header"], data=data)
    print(f"\n[+] HTTP 响应状态码: {resp.status_code}")
    if resp.status_code == 200:
        res_json = resp.json()
        print(f"    * status_code : {res_json.get('status_code')}")
        detail = res_json.get("aweme_detail", {})
        print(f"    * 视频标题     : {detail.get('desc')}")
        print(f"    * 作者昵称     : {detail.get('author', {}).get('nickname')}")
        stats = detail.get("statistics", {})
        print(f"    * 互动数据     : 点赞 {stats.get('digg_count', 0):,} | 评论 {stats.get('comment_count', 0):,}")


def get():
    item_id = "7512447087637417251"
    url = "https://aweme.snssdk.com/aweme/v1/danmaku/get_v2/"
    params = {
        "is_guest_mode": "0",
        "need_personal_recommend": "1",
        "version_code": "40.5.0",
        "app_name": "aweme",
        "app_version": "40.5.0",
        "device_id": device_id,
        "channel": "App Store",
        "aid": "1128",
        "minor_status": "0",
        "screen_width": prof.get("screen_width", "1179"),
        "cdid": prof.get("cdid", "DDCDAD5A-CD94-4D3C-9403-E75E3CB7F185"),
        "os_api": "18",
        "ac": "wifi",
        "os_version": prof.get("os_version", "17.4"),
        "package": "com.ss.iphone.ugc.aweme",
        "device_platform": "iphone",
        "appTheme": "light",
        "build_number": "400500",
        "iid": install_id,
        "device_type": prof.get("device_type", "iPhone15,2"),
        "item_id": item_id,
        "total": "5",
        "use_smart_mode": "1",
        "start_time": "0",
        "end_time": "0",
        "duration": "5375",
        "business_scene": "1"
    }
    cookie_str = f"odin_tt={odin_tt}; install_id={install_id}; store-region=cn-sd; store-region-src=did"
    headers = {
        "Host": "aweme.snssdk.com",
        "User-Agent": prof.get("user_agent", "Aweme 40.5.0 rv:400500 (iPhone; iOS 17.4; zh_CN) Cronet"),
        "x-tt-dt": device_token,
        "X-SS-DP": "1128",
        "Cookie": cookie_str,
    }
    sign = encrypt.sign_ios(
        url=url,
        data={},
        params=params,
        header=headers,
        devices=device_info,
        prl="ios_v3"
    )
    resp = requests.get(sign["url"], headers=sign["header"])
    print(f"\n[+] 弹幕 GET 响应状态码: {resp.status_code}")
    if resp.status_code == 200:
        print(f"    * status_code : {resp.json().get('status_code')}")


if __name__ == "__main__":
    post()
    get()