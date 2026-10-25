import gzip
import json
import zlib
import requests
import brotli
import hashlib
headers = {
    "sdk-version": "2",
    "passport-sdk-settings": "device_transfer_s_0,device_transfer_ab_0",
    "passport-sdk-version": "605100",
    "x-vc-bdturing-sdk-version": "4.1.4.cn",
    "x-tt-request-tag": "t=0;n=0;s=0;p=0",
    "x-bdn-env": "prod",
    "x-siren": "FhYy6YbvSn",
    "x-bdn-client-timestamp": "1785071275489",
    "content-type": "application/json; charset=UTF-8",
    "x-ss-stub": "38C91B3832A1F2792F9DA74DB2BCD89D",
    "content-length": "491",
    "x-ss-dp": "1128",
    "x-tt-trace-id": "01-9e8a0f900da0961404845a787caf0468-9e8a0f900da09614-00",
    "user-agent": "",
    "com.ss.android.ugc.aweme/390701 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion": "c917bc20 2026-07-09 QuicVersion:afeca321 2026-04-27)",
    "accept-encoding": "gzip, deflate, br",
    "X-Perseus": "eaeee5v30BekrjN3oAdQEhyfR9VZQ3dsr5sXg6fEpq3dEZk64+4ZfzNi2o7oZrC8gCC6w/OdARL4P+geAgfesJ0OkqAp/ZZCLe4hLOUKINVZiAr6RuCpiV26jHjeC5hMrqjG4lzykuQ9Vm2XfBHdJ67GC90JiUJCvy1DoJxijjCwoChoHW72rDAs1uUUOiK5IEgkWWQjV1Gl4WWChDF/2Tj9Q2d35dmSY8wmhdZ4HnaJP8q/cRtrgATUzLXqzA2AuGty0izcxgxjXqgxPxIGudbKK1WKB/6hlOMMoP01w+uZBp9XGdRfYng3bfu0iHLSBY72lZfS41xz5g71yVPJ1ALEeFXXPkXInD0noqKEA6416neRXKSHaXNqUDOBN/LAEYLWbFY0MQwzek+tYE1kgq8cnvp/ArT9CUAF0bbS8SZKzHDNoPLhaQu12tDZ8uMbY5p86UZpM+Zk0eUT/iTbQwi4qk9pbcBBmeCCpKOsvf6S0unjCM03l19/VWezPBjL4lka8+ZZV3lNxY5kttkeg8GyiFcrHc8Te8w3GDHv3hjjlabeEZY+gmaB/CyAyQNEL9saJlSqsgCONxxuD7kflT+tHGX4WygXBaBUYx/7RwcQmJ0bA2h2KSX9IB11IVqd8/ju9SB2w7zAAcHlx7wtbVYZGTuJwJdA0AAEzk12OX6P2mjXE4+Acj+0zuH68j5IpDRfAAz3OFaXS243UR14HXocOE/b7gxpSxQhlowGnx8n+h2MDQrODI6yKp7Lq3QCmwC0G+lrT/BdM/FcYU2iBwgg8XyTMVj9yh94evLAyUJ6eg92eu5xSBjOc4AY+yNwoEvkQTVcdZfGUfb8vTW25jIochZhpzNER7PYk9Bbu8F5yvrT8PqgBi6=",
    "X-Medusa": "rAZmasCcTUDpncn7KsxkAGkwwpTqXAAN/gNqxHBN1LXA3zAHQDUXgE0dAfkAGKCvmkAHlJeg4w2HHZcjoyzne8da3FZVPcsbpc8sM3AO/Saar1R+iqC/TYt2lbImaSyYYcyATL9Pr/HBZ4QV2MhLsahSK9WSnm+dSyLQnqHg8df1Nr+KPT9XhL00CT3x0Mu3h79mH3rvXVmeYpZp6nM5iaayxodzEwWnhYCvNmC0gkdC0+s6r5q8kh5ddL0CiMXr4yEvq9cqvcLEHT1T6KyD+GNlAOLSZZjapodoSv1bH5p1c8qxHTWXNNfrldcljMO5ZPZu4GOPH3hYBhxBO4nPJ2eTERSEWMrm57z//ee8//1DAg==",
    "X-Argus": "qwZmag==",
    "X-Gorgon": "8404c08c0000cafe61d9f0e468fd2e65bb002d657b0fc6d12656",
    "X-Helios": "kNAdUWmUvgUj0nmmpWE+RzgjIQy+3OLg+ECgNcySgA5i1Sn7",
    "X-Ladon": "R3p4jg==",
    "X-Khronos": "1785071275"
}
cookies = {
    "store-region": "cn-gd",
    "store-region-src": "did",
    "install_id": "604067943421716",
    "ttreq": "1$bf0bbdab5d605d30fb27696ff0a803aaf5959c4c",
    "passport_csrf_token": "2b5ad55ac66e1a0a9befd3cd063b340b",
    "passport_csrf_token_default": "2b5ad55ac66e1a0a9befd3cd063b340b",
    "odin_tt": "aab1fa0dd81b63d647d4846d6def3aed8021b8db7227772540d3f804d5ab1712ab5fc458b798165528c10a8f3e5b4f6efcce448c26ae03b25702045cf16f1c5338c2da26c05fbf11decfa10fdcb0059f"
}
url = "https://polaris5-normal-hl.zijieapi.com/luckycat/activity/settings/get_dynamic_settings/"
params = {
    "luckydog_base": "s0B7xc76cNc7LzwtuZ82FQQmXq2p_KYzKh6VthicvnfUN3zyCN99b5s04mp3SnHWbNEPOuWtZ2WJWV378mcV-6OkQQ-VWUqKvJlujR38o063ul0wZl4xchk8BVCKC20sZdHgxql0FVv98qvgL9BqEsJcVjL1j-aqZ-7qc0WYmPc",
    "luckydog_token": "twjGjNk6az-tW46G5uiz9MDB7gBFr397h9CFKxXmYPDQxA-aopqohm07SkCBttjJ",
    "luckydog_data": "-V769AZZdpJaw-MMYFdRNg",
    "device_platform": "android",
    "klink_egdi": "AAI2T0BaHP2g544ijUbfK86tEVo7smhqzUdqtC5k9ScVGsR_u8lmH3a2",
    "iid": "604067943421716",
    "device_id": "2825063062062503",
    "channel": "huawei_1128_64",
    "aid": "1128",
    "app_name": "aweme",
    "version_code": "390700",
    "version_name": "39.7.0",
    "os": "android",
    "ssmix": "a",
    "device_type": "SM-G780G",
    "device_brand": "samsung",
    "language": "zh",
    "os_api": "33",
    "os_version": "13",
    "manifest_version_code": "390701",
    "resolution": "1080*2267",
    "dpi": "480",
    "update_version_code": "39709900",
    "_rticket": "1785071275486",
    "package": "com.ss.android.ugc.aweme",
    "first_launch_timestamp": "1784253470",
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
    "ts": "1785071275",
    "cdid": "61f0051c-4f2a-49d7-bf8b-2d204d3c389b",
    "rom": "SAMSUNG",
    "has_alipay": "1",
    "p_switch": "1",
    "rom_version": "unknown",
    "luckydog_api_verison": "8.89.0-rc.16",
    "luckydog_sdk_verison": "8.89.0-rc.16",
    "is_teen_mode": "0",
    "status_bar_height": "29",
    "lucky_is_32": "0",
    "lucky_device_score": "8.7189",
    "lucky_device_type": "SM-G780G"
}
data = {
    "scene": 3,
    "settings_hash": "",
    "act_common": {
        "sdk_version": "8.89.0-rc.16",
        "api_version": "8.89.0-rc.16",
        "static_settings_version": 60,
        "dynamic_settings_version": 60,
        "polling_settings_version": 0,
        "act_base": "s0B7xc76cNc7LzwtuZ82FQQmXq2p_KYzKh6VthicvnfUN3zyCN99b5s04mp3SnHWbNEPOuWtZ2WJWV378mcV-6OkQQ-VWUqKvJlujR38o063ul0wZl4xchk8BVCKC20sZdHgxql0FVv98qvgL9BqEsJcVjL1j-aqZ-7qc0WYmPc",
        "act_data": "-V769AZZdpJaw-MMYFdRNg",
        "act_token": "twjGjNk6az-tW46G5uiz9MDB7gBFr397h9CFKxXmYPDQxA-aopqohm07SkCBttjJ"
    }
}
data = json.dumps(data, separators=(',', ':'))
headers["accept-encoding"] = "gzip, deflate"
response = requests.post(
    url, headers=headers, cookies=cookies, params=params, data=data
).json()
html = response["act_common"]["act_base"]

print(html)







