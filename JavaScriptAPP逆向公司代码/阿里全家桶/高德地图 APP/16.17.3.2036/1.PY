import requests


headers = {
    "Host": "api19-core-c-alisg.tiktokv.com",
    "rpc-persist-pyxis-policy-v-tnc": "1",
    "x-tt-multi-sids": "7440907711251104824%3Aa59e976c73b4390f25c6a435ec21db80",
    "check_preload": "true",
    "sdk-version": "2",
    "x-tt-dm-status": "login=1;ct=1;rt=1",
    "x-tt-token": "03a59e976c73b4390f25c6a435ec21db8000b275f4529b52184576c8507cc18defc561e6790373c13c9a58456445d24989f33ca5d6eafa9fcabb33ea4b8ac7b740217888d4959b98437ae72a03a1f658d52bb63d1a4ff2c1ed9437395faad2dd4e8e7--0a4e0a2004167020b81b97da35ad782d30ac8492bd018e1f2cc6f363d8237ef91e72613f1220572532532a392a2c48616be03dd0a5e350b5912f23a99733fe96fc05d0d3db061801220674696b746f6b-3.0.1",
    "x-ss-req-ticket": "1780867688082",
    "multi_login": "1",
    "passport-sdk-version": "19",
    "pns_event_id": "8268",
    "x-vc-bdturing-sdk-version": "2.3.5.i18n",
    "x-tt-store-region": "kz",
    "x-tt-store-region-src": "uid",
    "user-agent": "com.zhiliaoapp.musically/2023302050 (Linux; U; Android 12; zh_CN; V2203A; Build/V417IR;tt-ok/3.12.13.4-tiktok)",
    "x-ladon": "97lnbj2DCTUX3L6hpLejKQJII6QvUuzyvvDXo5gTpHxC9Gi2",
    "x-khronos": "1780867681",
    "x-argus": "nzfotXUbQ3dNnWX4pxL0jlmUB7B9wy0LpxdiZL+V3W5yCOiBGabTBX6brRqCvflyhlOLrifuB+yKKrM0rDu6Ds1lsq6Y2z6esvFXuh2k2OgCEgPmGrLFQPgOy7Zkm/VzZPtFJBdWGQWZ0tYDuRUZpK4rGFzbusVaMYetwcxxKH76V+7Yq1UaIW+/3jhMjZ/GL4D67FziQ7cFC9x+F4R97oYGee6Gc+QrGleG5HCnqVcF/04N0U5UdMy/8XQW5x8S+6sssB8m17Z2BboleWOv4f6pGW5pOC/bblK/L+MOxRVuF2s1yga+7BJfbwZ2r2UVcnrB7yPtUBV7SM/yz1aJfxTiXfYXLuTNFQpr8cUkvbfYVUEZpvSrFpmEzlAwAJM2q9gO31XiY9QDBr8M/eUONoGXLUgNcRu3KVTsTRpEKw1v1zryAlmlM7xMkNKS8X/nDgnCaJ63iUAaZOuXYwIP258eujMsIdx9UvZ/HX/PrHDwT+MTcAoMFxtsFBUWyzrdOcmVezbDzgtVTm3Eu/HyYa99BJWiZhn17Or2ViaHYRpThQ==",
    "x-gorgon": "8404508c40018e02638b9a0131a7664e4bee28400be31806b28d"
}

cookies = {
    "d_ticket": "ed396780ba026f43139c0401d1c04b18c1614",
    "multi_sids": "7440907711251104824%3Aa59e976c73b4390f25c6a435ec21db80",
    "odin_tt": "fa227b4b119643cd4b262263b4b480e1c8e0676c3964a8e28a47f01f8441939f7b75f94b46153d46638e7cd90158b13a300fba42b9b04a3ebcda0775d47fbca2149048851e34fe3d946efc4af7e7c50e",
    "cmpl_token": "AgQYAPOs_hfkT7C3fYSET6SdAfBCgHAvx7-M2WCne64",
    "sid_guard": "a59e976c73b4390f25c6a435ec21db80%7C1780828487%7C15552000%7CFri%2C+04-Dec-2026+10%3A34%3A47+GMT",
    "uid_tt": "af0a1ab7cecfbbd3e0860335c8b0ddb450d5b99daf755286ae98d8bc56459e5a",
    "uid_tt_ss": "af0a1ab7cecfbbd3e0860335c8b0ddb450d5b99daf755286ae98d8bc56459e5a",
    "sid_tt": "a59e976c73b4390f25c6a435ec21db80",
    "sessionid": "a59e976c73b4390f25c6a435ec21db80",
    "sessionid_ss": "a59e976c73b4390f25c6a435ec21db80",
    "tt_session_tlb_tag": "sttt%7C3%7CpZ6XbHO0OQ8lxqQ17CHbgP_________Fw3z6oiPwuDievPDwsyw6102T4TsaubfGaxPX5k4M4Gw%3D",
    "store-idc": "alisg",
    "store-country-code": "kz",
    "store-country-code-src": "uid",
    "tt-target-idc": "alisg",
    "install_id": "7648599992123492114",
    "ttreq": "1$69637e683d875b7c7154f3a685eac8c0775015d1",
    "passport_csrf_token": "336b951b78027416faade4ffa2cba0dd",
    "passport_csrf_token_default": "336b951b78027416faade4ffa2cba0dd",
    "msToken": "ResVAucJi6P_gDiP_y9UPOkVvw2gRbd9Ud85dcLecC9Un8MUQCYTrTEnhbiKDFg0DTZI7WubBRSWPTmxBRoE9oOIDEtkg9bEEfNH91yvuwdL1wD9dFQF1dUJpCw=",
    "store-country-sign": "MEIEDKMUmA5-dhn8-IYY-gQgwqwPhjQrRNo3iKvqN4Tqz_g5OEhd6TybJbu7OOjOsVQEEOY2qjqyubdNko0oFtmEqOQ"
}
url = "https://api19-core-c-alisg.tiktokv.com/aweme/v1/aweme/post/"
params = {
    "source": "0",
    "user_avatar_shrink": "144_144",
    "video_cover_shrink": "372_495",
    "max_cursor": "0",
    "sec_user_id": "MS4wLjABAAAAI-TAFB9xTdnoiKbUM8wV9qJaDDzECG8wwek_HbmImuykE7suZh6AVBua1h_1csg3",
    "count": "9",
    "locate_item_id": "7647465010695900434",
    "sort_type": "0",
    "iid": "7648599992123492114",
    "device_id": "7647984369912022542",
    "ac": "wifi",
    "channel": "googleplay",
    "aid": "1233",
    "app_name": "musical_ly",
    "version_code": "330205",
    "version_name": "33.2.5",
    "device_platform": "android",
    "os": "android",
    "ab_version": "33.2.5",
    "ssmix": "a",
    "device_type": "V2203A",
    "device_brand": "vivo",
    "language": "zh-Hans",
    "os_api": "32",
    "os_version": "12",
    "openudid": "4edd0aeeb8eaaa62",
    "manifest_version_code": "2023302050",
    "resolution": "1080*1920",
    "dpi": "480",
    "update_version_code": "2023302050",
    "_rticket": "1780867688064",
    "is_pad": "0",
    "app_type": "normal",
    "sys_region": "CN",
    "mcc_mnc": "31001",
    "timezone_name": "Asia/Shanghai",
    "carrier_region_v2": "460",
    "app_language": "zh-Hans",
    "carrier_region": "US",
    "ac2": "wifi5g",
    "uoo": "1",
    "op_region": "US",
    "timezone_offset": "28800",
    "build_number": "33.2.5",
    "host_abi": "arm64-v8a",
    "locale": "zh-Hans",
    "region": "CN",
    "ts": "1780867694",
    "cdid": "9adca095-c69d-4c96-84a9-9d7a8379af7e"
}

response = requests.get(url, headers=headers, cookies=cookies, params=params, timeout=1)
try:
    print("JSON数据:", response.json())
except Exception as e:
    print("无法解析为JSON, 原始文本为:", response.text)
    print("响应头信息:", response.headers) # 看看 Content-Length 是不是真的是 0
