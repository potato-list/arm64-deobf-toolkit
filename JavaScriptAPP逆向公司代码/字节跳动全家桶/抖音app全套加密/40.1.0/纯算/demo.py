import base64
import hashlib
import json
import random
import time
import urllib.parse
from pprint import pprint
import requests

from dy_proto import EecryptParams
from header import get_params_encrypturl, xssstub_hash_md5_hex, url_encode
from xgEncrypt import encrypt_gorgon
from xhEncrypt import encrypt_helios
from xmEncrypt import gen_medusa

# ===================== 调试开关 =====================
DEBUG_FIX_KHRONOS = False   # True=调试固定时间；False=真实请求用系统实时时间
FIX_KHRONOS_VAL = 1788624032
# ====================================================


def lower_header(header: dict):
    return {str(k).lower(): v for k, v in header.items()}


def generate_signatures(surl, params, devices, data, common=None, header=None, lanusk="", custom_khronos=None):
    data_type = header.get("content-type", header.get("Content-Type", ""))
    xg_rand = random.randint(0, 0xFFFF)
    url, url_params, x_common = get_params_encrypturl(
        surl, params=params, devices=devices, common=common
    )
    # khronos时间逻辑
    if DEBUG_FIX_KHRONOS:
        khronos = FIX_KHRONOS_VAL
    else:
        khronos = custom_khronos if custom_khronos else int(time.time())

    params_obj = EecryptParams()
    params_obj.khronos = str(khronos)
    params_obj.ladon = base64.b64encode(khronos.to_bytes(4, 'big')).decode()
    params_obj.argus = base64.b64encode(khronos.to_bytes(4, 'little')).decode()

    params_obj.gorgon = encrypt_gorgon(
        data, url_encode(url_params), khronos, xg_rand, data_type
    )
    params_obj.helios = encrypt_helios(khronos, rand=0)
    params_obj.medusa = gen_medusa(
        url,
        url_params,
        devices,
        data,
        khronos,
        lanusk,
        dataType=data_type
    )

    signatures = {
        'x-khronos': params_obj.khronos,
        'x-gorgon': params_obj.gorgon,
        'x-ladon': params_obj.ladon,
        'x-argus': params_obj.argus,
        'x-helios': params_obj.helios,
        'x-medusa': params_obj.medusa
    }
    if data:
        signatures["x-ss-stub"] = xssstub_hash_md5_hex(data=data, dataType=data_type)

    headers = header.copy() if header else {}
    headers = lower_header(headers)
    headers.update(signatures)
    if devices:
        headers["x-tt-dt"] = devices.get("device_token", "")
        headers["user-agent"] = devices.get("user-agent", "")

    return {
        "signed_url": url,
        "headers": headers,
        "common_params": x_common,
        "khronos": khronos
    }


def passport_auth_login_test():
    """
    QQ登录接口：业务参数均为抓包快照，即使签名正确也返回 error_code:16
    仅用于验证POST加密流程，无法真正登录
    """
    base_url = "https://api3-normal-c.amemv.com/passport/auth/login/?"
    devices = {
        "device_token": "AAA33NC5Q02Q70VW25X3P2UA1G2PP2D427F7CCVP546CQ56SKHTTTILGCZ4YSQITPLWQZF6664ZNHMDDG3UCE2JW6XTQP6XZ6QSW2E4QLRPXL5D2RF735Q3AXSPM5OEF22DSIJE474J4BENPELDSA",
        "user-agent": "com.ss.android.ugc.aweme/390901 (Linux; U; Android 12; zh_CN#Hans; AOSP on Intel Platform; Build/V417IR;tt-ok/3.12.13.18)"
    }
    url_query_params = {
        "passport-sdk-version": "605103",
        "request_from_account_sdk": "1",
        "is_from_ttaccountsdk": "1",
        "klink_egdi": "AALsZP4BQF2IbRaf6PC-j8UfF1GssyUpGCAwKN6xW9pQMYSFoMeVvpn8",
        "iid": "1729985218633980",
        "device_id": "2825063062062503",
        "ac": "wifi",
        "channel": "huawei_1128_64",
        "aid": "390901",
        "app_name": "aweme",
        "version_code": "42278",
        "version_name": "4.2.278",
        "device_platform": "android",
        "os": "android",
        "ssmix": "a",
        "device_type": "AOSP+on+Intel+Platform",
        "device_brand": "HONOR",
        "language": "zh",
        "os_api": "32",
        "os_version": "12",
        "manifest_version_code": "42278",
        "resolution": "1707*3840",
        "dpi": "640",
        "update_version_code": "42278000",
        "_rticket": "1788624039226",
        "package": "com.ss.android.ugc.aweme",
        "mcc_mnc": "46000",
        "first_launch_timestamp": "0",
        "last_deep_link_update_version_code": "0",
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
        "is_pad_landscape": "0",
        "ts": "1788624032",
        "cdid": "c4b32fc2-2166-47e8-0932-292a089115a8",
        "md": "0",
        "okhttp_version": "4.2.278-douyin",
        "use_store_region_cookie": "1"
    }
    post_data_str = (
        "is_vcd=1&reg_cookie_opt=true&verify_type=-1&ttnet_sdk_version=4.2.278-douyin&auth_sdk_version=4.7.7-rc.18&check_bind=false"
        "&account_app_language=zh&language=zh&multi_login=1&user_api_need_combine=1&platform=qzone_sns&access_token=D3861DC5318FA0F00BEC2A7CF4B101DE|505D320F7FEA7255BA00E9A4F8DD3CEF|F16E899D96B228F17E1124242AA1B717|f5c23121560f6d117defcd02eba4b10f|1788175424647"
        "&uid=1918054793&login_only=false&sec_sdk_version=67764992&account_sdk_source=app"
        "&passport_support_flow=choose_account%2Ccaptcha%2Creal_name_check%2Cverify&extra_data=%7B%22type%22%3A-1%7D&verify_sdk_version=4.1.4.cn"
        "&is_from_iesaccountsaas=1&platform_app_id=92&expires_in=7776000"
    )
    base_headers = {

        "Accept-Encoding": "gzip",
        "x-tt-passport-csrf-token": "b36891eae48dcd4d9b0f3ff087b08586",
        "x-tt-dt": "AAA3NCSQ2QCOZYFOWR25X3P2UAIG2PP4D2Z47FCCVP546CQ6SKHTTTLGWCZ4YSQITPLWQZF66F64ZNHMDDG3UCEJ2W6XTQP6XZ6QSW2E4QLRPXLSD2RF735Q3AXSPM5OEF22DSIJE474J4BENPELDSA",
        "activity_now_client": "1788624039226",
        "x-tt-device-dtrait-token": "v0_mPBmL1/hx08gjsdh8XM7iVqZPVBJqTrSLQcYn3sYCQhiJo0TcQa9VDJFs8BN3wKzbvfu8gr/CGZBpTp11Vp+fimtWH5tR9KtR8aB2IKCAx2ngt2IY3yWmVJtAMIkjj2aR7PDMZhszBkMYV3wRr7aT8mV66Q/gKcMy5iVEdU0UIo=",
        "x-tt-device-dtrait": "a0_BFz+i23M30md7UPZHVqrT6BSEro7AHC0JSiPndvRlKkClvY1v9z48dmTNVqibizpP/qEWriS3Si+gauvuPbWi/W22AnAiigXy0qFZN1+hy+E/lr8OnBKfNqyjYmoNxDa67NIvxAHiVcjbB8nDQBTfGs+rmUCmknMY4s49BMezEQUHn7L3GGd5IWwxRsGUbiYnFQoWUKjLromuFdmwhamUZxPKCSrkL7H+DgVXtaNKOxJUICBYe1NLqS/8kckCGHlM8+VnQvIxYkA7nvC2VjK2PLF2jGjS5fZxl46bxgXnRmzY34Dht/zp2IroNQGrjvks3tAZBZFlY2Xay5MkVXQLQ==",
        "x-bb-signal": "1788624037046",
        "x-bb-scene": "17",
        "x-bb-data": "+cSpIK1+gzDPbPtEUzf3ZGbPoTARr+0JTypHlUHjLoUzjBG6Y1dpWNhodDnb3F4cF/SEjZQaJ0LhmxkEPU/LYiQJa6/q27QlGJ+8DtXKNxDImRdPnWyVMERCHB9FC9wdG4dmYoctXl2JV7+oJxgq+wm7wFB1V/Ozt1j+mmyst6yZxXxTbAqVYhgugLsrSqtnBaHZp1++9iTeG+QFJkbCoCziwXu7eGOHOxs35wvpQqYUNGnWMSMt7R4Hgf1DZjAKRhE96eucPazN2TbVXiL91Mzm89KG8WZ8/sWxG8w6NO+bAzoFH9Du6aOLK9Hjgqnwvysac3iCGnc4v+CD4Yx92UxpoBCbdXoJg49MYdQud+4tSF82k+gACh99YwS0crYLKTk9diXB/Y149cVmj7ndICOZVZb/6nY/bP3toEsg6JopCEs0O2Iap2Jv0EExehRVLmofDaTx5a8lY968jt2gW2GciUVhlVUMY2pOw77AVZBnf5PtuiWaFNDyIwGdw6bg3ZhxUD8l7YRXSXycxpGhA4SmxPs7qUyJntsdybpbvj9THZ7CCTFBEoSag4DNZaVXoKni6dy/1u7aerfKla66IQnwGxAJy3ru6JYsUqtGMtCg05B/L1m84RfS7x9+sSWxso2j1ko/ZLjgZ93BloDPyQ0p2OCrR0Z3PcgP0nodPVwwbL0iPsq5f67loPGccO3QCj8tW2CDIzOJvF/KEqol+eC+rjFU6oz115IsQdANnM2xfQNorm5oy0E+X4vA4aAeyuonuuMb6dT7E/AT/ECvtMaMCqRAZWkL6v7LuZlRUNKcLeKzllWTKwDJBw3Mwevew6Er5Qr99vnT42nCIgDm3J5L/YSeimcyqod4BRI39HKKKDSDaa/lvYkBFaBBvF7sHqCE5wtvQnaA1bRPSR+fDIozlZY9osvuugfOoYIbunKprKqCveb3V8Rj/rI5BHjgQD7DenGlBa+3U8Z1NGDT5p6Q9AlghrX8mAHI3oJuHO0GK3itXqcRXv8RMll+Jr+/GuSqdT/7td60Dfvx1TzZ44neiJUwZyh/5xgs40hsH5+D60U6aNrIE0HwXu4HySlZKvzduZxHDY4iD0iLKH/iKfMRC8afAzPxA9CaAbPNKXP/2WXxj+k8Qsh965+HFaI4+xghrJLiYZmHbgPTY1ca3hrHacm6ZV/VL3DzitFfmOqfKl7WhLVNj+wv/Z/kyBQGbP0iNXn18JCyGVKVkoXAq7aIvPSpxmI4TjXEvKABaybFraVjHf9bWf1ew8JjzaoTjL9jNi7cGqxDRvQlWj9fZKfRE5b94c7P1FeWxmzyONhfKT2YtVNvOVTY+/WV1zEX/pkVaQ1ByubZVXJ2t0VQpxI7KiMlZmCelnwreSXuGisS59qGxeoHbWhHbuogJqzssTTeUTyqFZ6iPS3x6lPqURcbPzrX94fCpF+IvPF2SCOAJ1BdNcsFzJqF1pX7H1JHw4eBSgjoF3cfRq5CjAkmEqYUlCMkO2tHwQMgQLFx/KjILckZl7QfLF+20jHH2mlough8gw27IwsAL1vTvOCpag4nFvjGBua2pRkHAovqPUZQVw0/PMxRhhrhVYKQ3qvk13Q3Ou/kr5ya+G8S/211M6z7eDtWaamdg4vwrcWSq5IiauS0DepMa6zWcdb4btXvLVGVTWt50RWHWd9uO13mkBAiSkcqBSD0XdsQLeEc+oMGfGwefvz9e6/Id+zS9LnSs5RpStKRtgLbwSfHMyf6khud5EOtRebsEKMQUUKT2i9/dKc/r2PsMkg9h41YyvpaYaMWd5ILhG43A7fr+QMGFdqowA7eHSFfnaBkfl3MzAvjFgYInYn+mPSaa9R/Oz5Y1vNJ6sELsPR1Vl2h/z1Fwju5WnMGkCl8/x+qXT1r/v2B/mZqYV7US02zJQpayHTamU3jltOL+yEg9cZVcGCm2WfPWn8ZpyufhnL4D+mfgKWNcgNEAqc+O2GRwNaFmLvkt6FgWHHKrXMYY/5MJ1bXIPe3GslR5HmqigSpWfmmjG5XVPNNI5ixGuf18yOLnec0tvGNODmtbtcLK9lpqjkfk3d84sL0ZcAtQbjlA+MckQL5RviDGNGy1bPr2xE8zKYF4UIrxZV+f3nUXpHWvnZzi650q5OZpOnUMue2R4aXbxmIDLojHNmXlK9FfIsqrPnhzwP7OOHFTi6kak4Vl00dEpbj7nxNpxToQit7xGLKluh4Wz5kMD3yJR+QYvOOKdgxCm0O76hZYgILb9osm0UCO4u1gTD7j9kLIRQY5lspudEIoeWfr/ELHri+rhig3vhmhjpX+gu5CKM8YMxTHhrDix2jm8Jxl5omO4T5/q2RGpSe5ShhrNopRirTanAHB4rV/BQy78/1MKviZh/eiDBAInLtACM9n/gArAriEGXTApvujohNQ2ZUrTwyH/z0MCzs3Asca6srChsuU6Mob3qL/YDBy5Tau7wPPS0fLMUsiOkTE+TEp/acDGqtlpphwuPOK6qbTE/LIokGZsULwbp/E/QN1nVfbAOmh2aAse6Qb3ni8G+oNUBEESIS3i6F/8mLtd9mb7j49dcMzdxZJMB3MkV1FBxST5Y1oHFUoJ7KLcu9JWkyrSJpmjs+yl8VbtMIkmy1xlBp7+Ia338GWTyooVBlI3EsNGLUhXHGhVg3IuXmX23mYSRt0ZtLniijrywY3tfZy+qnw8fP2HLNTWXxH9po47W7DIYPjpH6kW032CHimZwu9YiP50cD/HH7bNGnKqR6iVHR7K7sibwChpmEvmbCqjp1EY+Qc6dBXFMWsgkD9N3CHSdMNxsvnnOYaAvyAZpocP9DigSbHVCgLKnX2awWxcauiMw5ouHzErjt7MWLbpX4T3s=",
        "bd-ticket-guard-display-os-version": "V417IR release-keys",
        "bd-ticket-guard-ree-public-key": "BKBIhJLkMgDhQGuAuP2meopUHM1kqDVA1H4hJnAeFToKYPCG6+hpbUhS7sRRI87Z0zYzQTF8Ewc3uk3YFT3lW/8=",
        "bd-ticket-guard-version": "3",
        "passport-sdk-settings": "x-tt-token,sec_user_id,device_transfer_s_0,device_transfer_ab_2",
        "passport-sdk-sign": "x-tt-token,sec_user_id",
        "bd-ticket-guard-tee-status": "0",
        "sdk-version": "2",
        "bd-ticket-guard-iteration-version": "2",
        "bd-ticket-guard-client-cert": "cHViLkJFYVRPVk1GSCtoaHdkcmxSK01mNjdYS0VkTUJQaUVucTBSdGhMWmN6a2g5ZzlvbEg1aTQxZmpSQ0RteWxFdTJuZ3FZSEZjTHJkYTNrYmFWZEFkeElQdz0=",
        "bd-ticket-guard-static-sign": "MEQCIHetkn8fArWSBEB7VVtw1rq0XTIwcX0ByiDUwZp2QIpgAiADXJczoJAAi7gVxM4AruBBCtrbuwVCBo+MnCytobJkqg==",
        "bd-ticket-guard-server-cert-sn": "533240336124694022040808462028007165443034493949",
        "x-tt-passport-trace-id": "login_3156e2dec87c4f5ebb65369613206197",
        "x-tt-passport-verify-portrait": "d675f6c1-83f3-420a-a77d-90fc5c97cc31.login",
        "bd-ticket-guard-sec-ts": "#UJF/379sfVPFF3wVg3Whf1NMLDWZ7dL3JmnrKBpUevayzXTpT7zw6zmvvegm",
        "passport-sdk-version": "605103",
        "X-SS-REQ-TICKET": "1788624037074",
        "x-vc-bdturing-sdk-version": "4.1.4.cn",
        "User-Agent": "com.ss.android.ugc.aweme/390901 (Linux; U; Android 12; zh_CN_#Hans; AOSP on Intel Platform; Build/V417IR;tt-ok/3.12.13.18)",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Content-Length": "577",
        "Host": "api3-normal-c.amemv.com",
        "Connection": "Keep-Alive",
        "Cookie": "store-region=cn-sx; store-region-src=did; install_id=1729985218633980; ttreq=1$dd575f4abe86172919018c5275bfbc00e95790e3; odin_tt=eb838ba2166a67c8b093292d0ad89115a8e8cc391573c9328f2e9a87ef82ba3248541a81ecefb149291a1498230d9489d611fe12bfcb3a2c67fa0a343d24db925c981da8a010940df10e76be34ea4e7b; passport_csrf_token=b36891eae48dcd4d9b0f3ff087b08586; passport_csrf_token_default=b36891eae48dcd4d9b0f3ff087b08586"

    }



    # ✅ 修复关键点：post_data_str传入加密函数，不再传None
    sign_result = generate_signatures(
        surl=base_url,
        params=url_query_params,
        devices=devices,
        data=post_data_str,
        common=None,
        header=base_headers,
        lanusk="",
        custom_khronos=None
    )
    print("\n==========【本地算法输出签名结果】==========")
    pprint(sign_result)
    final_headers = sign_result["headers"]
    signed_url = sign_result["signed_url"]
    khronos = sign_result["khronos"]

    print(f"\n>>> khronos: {khronos}")
    print(f">>> signed_url: {signed_url[:300]}...")
    print("\n>>> 最终请求头签名字段：")
    for k in ["x-khronos", "x-gorgon", "x-ladon", "x-argus", "x-helios", "x-medusa", "x-ss-stub"]:
        print(f"{k}: {final_headers.get(k)}")

    resp = requests.post(
        url=signed_url,
        headers=final_headers,
        data=post_data_str.encode("utf-8"),
        timeout=20
    )
    print("\n===== Login Response =====")
    print(f"status_code: {resp.status_code}")
    try:
        resp_json = resp.json()
        pprint(resp_json)
    except Exception:
        print(f"raw text: {resp.text}")
    return resp


def feed_test():
    """
    GET公开接口 /aweme/v1/feed，用来校验整套加密算法是否正常
    不需要登录，优先跑这个接口验证你的xg/xh/xmEncrypt算法正确性
    """
    base_url = "https://api3-normal-c.amemv.com/aweme/v1/feed/"
    devices = {
        "device_token": "AAA33NC5Q02Q70VW25X3P2UA1G2PP2D427F7CCVP546CQ56SKHTTTILGCZ4YSQITPLWQZF6664ZNHMDDG3UCE2JW6XTQP6XZ6QSW2E4QLRPXL5D2RF735Q3AXSPM5OEF22DSIJE474J4BENPELDSA",
        "user-agent": "com.ss.android.ugc.aweme/390901 (Linux; U; Android 12; zh_CN#Hans; AOSP on Intel Platform; Build/V417IR;tt-ok/3.12.13.18)"
    }
    query_params = {
        "aid": "390901",
        "app_name": "aweme",
        "device_platform": "android",
        "os": "android",
        "version_code": "42278",
        "version_name": "4.2.278",
        "language": "zh",
        "resolution": "1707*3840",
        "dpi": "640",
        "os_api": "32",
        "os_version": "12",
        "device_type": "AOSP+on+Intel+Platform",
        "device_brand": "HONOR",
        "ssmix": "a",
        "ac": "wifi",
        "channel": "huawei_1128_64",
        "type": "0",
        "max_cursor": "0",
        "min_cursor": "0",
        "count": "10"
    }
    headers = {
        "host": "api3-normal-c.amemv.com"
    }
    # GET请求 data=None
    sign_result = generate_signatures(
        surl=base_url,
        params=query_params,
        devices=devices,
        data=None,
        common=None,
        header=headers,
        lanusk=""
    )
    final_headers = sign_result["headers"]
    signed_url = sign_result["signed_url"]
    print("\n========== Feed GET 请求测试 ==========")
    resp = requests.get(signed_url, headers=final_headers, timeout=20)
    print(f"status:{resp.status_code}")
    try:
        pprint(resp.json())
    except:
        print(resp.text)
    return resp


if __name__ == '__main__':
    # 优先跑feed_test校验加密算法；passport_auth_login_test仅用于POST流程测试
    # feed_test()
    passport_auth_login_test()




















