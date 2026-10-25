import requests
from curl_cffi import requests as cffi_requests
import urllib.parse

BASE_URL = "http://47.100.196.171:8900"
SIGN_API = f"{BASE_URL}/sign1"


def encrypt_mobile(phone_str: str, key: int = 0x05) -> str:
    raw_bytes = phone_str.encode("utf-8")
    return bytes([b ^ key for b in raw_bytes]).hex()


def get_douyin_sign(url: str, params: dict, devices: dict, form_body: str = "", header: dict = None):
    payload = {
        "url": url,
        "params": params,
        "devices": devices,
        "form_body": form_body,
        "header": header or {},
        "lanusk": "",
        "log": False
    }
    resp = requests.post(SIGN_API, json=payload, timeout=15)
    if resp.status_code >= 400:
        print(f"sign1原始错误:{resp.text}")
    resp.raise_for_status()
    return resp.json()


if __name__ == '__main__':
    target_url = "https://api5-normal-lq.amemv.com/passport/safe/query_account/"

    devices_info = {
        "device_id": "7244082344852112898",
        "iid": "7244082279237021958",
        "os_version": "13",
        "app_version": "40.1.0",
        "channel": "douyin",
        "device_platform": "android",
        "user-agent": "com.ss.android.ugc.aweme/400101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:e6bfb5f9 2026-08-05 QuicVersion:92fba84e 2026-08-05)"
    }

    common_params = {
        "device_platform": "android",
        "os_version": "13",
        "app_version": "40.1.0",
        "channel": "douyin",
        "aid": "1128",
    }

    base_headers = {
        "Host": "api5-normal-lq.amemv.com",
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "*/*"
    }

    phone_plain = "13797321993"
    phone_encrypted = encrypt_mobile(phone_plain)
    print(f"明文手机号：{phone_plain}")
    print(f"加密mobile hex：{phone_encrypted}\n")

    form_dict = {
        "is_vcd": "1",
        "reg_cookie_opt": "true",
        "ttnet_sdk_version": "4.2.301.7-douyin",
        "auth_sdk_version": "4.7.4",
        "enter_from": "recover",
        "hide_user_name_v3": "1",
        "mix_mode": "1",
        "area_code": "86",
        "account_app_language": "zh",
        "mobile": phone_encrypted,
        "language": "zh",
        "query_type": "0",
        "multi_login": "1",
        "account_api_standard": "emo_douyin_account_recover",
        "scene": "find_account",
        "sec_sdk_version": "67764224",
        "account_sdk_source": "app",
        "passport_support_flow": "choose_account,captcha,real_name_check,verify",
        "verify_sdk_version": "4.2.0.cn"
    }
    form_body_str = urllib.parse.urlencode(form_dict)

    # sign1直接返回签名头字典，无外层headers包装
    sign_headers = get_douyin_sign(
        url=target_url,
        params=common_params,
        devices=devices_info,
        form_body=form_body_str,
        header=base_headers
    )

    # 手动拼接完整url
    query_str = urllib.parse.urlencode(common_params)
    signed_url = f"{target_url}?{query_str}"

    print("==========生成签名Header==========")
    for k, v in sign_headers.items():
        if k.startswith("x-"):
            print(f"{k}: {v}")
    print(f"\n请求URL：{signed_url}")

    # 合并基础头 + 签名头
    final_headers = {**base_headers, **sign_headers}

    try:
        resp = cffi_requests.post(
            url=signed_url,
            headers=final_headers,
            data=form_body_str,
            http_version=2,
            impersonate="chrome110",
            timeout=25
        )
        print("\n==========抖音响应结果==========")
        print(f"status_code: {resp.status_code}")
        print(resp.json())
    except Exception as e:
        print(f"请求异常：{e}")
