import requests

# 请求 URL
url = "https://api.wukong.com/wukong/aigc/tools/feed"

# 请求参数
params = {
    "scene": "1",
    "feed_id": "1",
    "biz_id": "88",
    "device_platform": "android",
    "os": "android",
    "ssmix": "a",
    "_rticket": "1777529660451",
    "cdid": "62b6b45e-7e4f-458a-8240-01883e4c2b6c",
    "channel": "xiaomi_298454_64_new",
    "aid": "298454",
    "app_name": "wukong_search",
    "version_code": "111500",
    "version_name": "1.5.0",
    "manifest_version_code": "111500",
    "update_version_code": "1115005",
    "resolution": "1080*2267",
    "dpi": "480",
    "device_type": "SM-G780G",
    "device_brand": "samsung",
    "language": "zh",
    "os_api": "33",
    "os_version": "13",
    "ac": "wifi",
    "iid": "485362154103065",
    "device_id": "2825063062062503"
}

# 请求头（包含你抓到的所有签名头）
headers = {
    "x-vc-bdturing-sdk-version": "2.2.1.cn",
    "sdk-version": "2",
    "passport-sdk-version": "40750",
    "x-tt-trace-id": "00-dd0625c80da0961404845a7a91e0ffff-dd0625c80da09614-01",
    "user-agent": "com.wukong.search/111500 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:437fcb60 2022-11-09 QuicVersion:22f74f01 2022-10-11)",
    "Accept-Encoding": "gzip, deflate",
    "X-Argus": "FCdxxkUBLZjzO8wOyguEE4c0I79mnt0GRPiqoinuizRgEnvqFUh5iQYZh9tl+AdQyWlxrVEm6CMa62AKE7Js0MCf9gLMYBJqJchCJhCy1umhNzh4oxwYHSelJKMkqwz9R5QJq2Fuz5+Jk8tu9EHyulD/5phFwkxyr9tCH7H0o6APgVxubjTcDNoH+x62ZK9s62XowCWWvn2uEkhRSWJGucUp1s/prJdrgq8JUtnO5HaMNxjE9mkcyVXnDp8jmBN0bgdLpxcKfbvnS/1V1cD8ObLL",
    "X-Gorgon": "840420540000672d2e71acbaa92a17a06656ae2a98d5e6895813",
    "X-Helios": "4cB7dlGQryQwKenaaNa2eF3m1RkCJitQz0uTNRIqYQJ4tyPy",
    "X-Khronos": "1777529660",
    "X-Ladon": "2I39bHLjnW2I3tpVsDsp+3nLQQ+sgPjk+q+KUjdcHnoxcDvk",
    "X-Medusa": "PvPyaQqfZwUJgajy2CfvDPRLi0+eQcrsIkolkaTtRyLVrnBMuSD3r2fAzQipQftQhp3aKexuyfc0+UxzS2kKjq2Ni5WhxgPlogMnHJSeYyog2FWDeXqC8Do29/CobNvWwBZyZpL/+UEKg5JGd5Xkqbg4jTB4+549AM637ZXKISWJ5B+l4KowniogkiVhqXE8TJWm/UCa+eIsPlkLxiAP2EMP/tr0PWZPPblDe2GzJKMXFRgsHO0CAC0PONTA5SKt3GDipbkNimP7Q+LHX8ToSEjVYihyJJmhSN9ioA/nkm+bAzopz0KErFEyc3Y/cYWQ2fM7jyIVWDa6BK8Ot0P+sO/C9iHGRHZIif5StdYGfl4ELOKKY3CYogFt0BEDy2pEGBda9sBp"
}

# 发送请求
response = requests.get(url, params=params, headers=headers)

# 输出结果
print("状态码:", response.status_code)
print("响应内容:", response.text)