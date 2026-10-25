import requests
import json


headers = {
    "accept-encoding": "gzip, deflate, br",
    "ac": "wifi",
    "app-sdk-version": "169.0.0",
    "app-script-version": "1.0.20",
    "appid": "1775",
    "appvr": "19.6.0",
    "cache-control": "no-cache",
    "ch": "pc_jianying_android",
    "commerce-sign-version": "v1",
    "compressed": "1",
    "content-length": "2",
    "content-type": "application/json; charset=utf-8",
    "device-time": "1778746778",
    "did": "ffffffff-a627-6d54-ffff-ffffef05ac4a",
    "gpurender": "Adreno (TM) 650",
    "hdr-device-time": "1778746778",
    "hdr-sign": "38f450ee83415cfd741e8fb237aed2f4",
    "hdr-sign-ver": "1",
    "hdr-tdid": "3563997943044907",
    "hdr-tiid": "2926214140425991",
    "lan": "zh-hans",
    "loc": "cn",
    "manu": "samsung",
    "model": "SMs780G",
    "odin_tt": "96b724829ea6fd0c761a4720beaa143e411d2ad6969b592ec5e9e8b933a3d4d668dccce98f5d26f46d77516380cfe862e804ae9b2f7bfcd725c7204f59b8dbf332c9f7d0b48521ae8a087b6f4c67eeed",
    "passport-sdk-version": "505194",
    "pf": "0",
    "sdk-version": "2",
    "sign": "835ad7f597305baf36bfa509c0273aaf",
    "sign-ver": "1",
    "sysvr": "33",
    "tdid": "3563997943044907",
    "uid": "0",
    "user-agent": "com.lemon.lv/196001600 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:c7230871 2024-12-10 QuicVersion:3f326df4 2024-11-14)",
    "version_code": "288382976",
    "vr": "288382976",
    "x-ss-dp": "1775",
    "x-ss-stub": "99914B932BD37A50B983C5E7C90AE93B",
    "x-tt-trace-id": "00-2591e5880dca96fef601b2bafd1006ef-2591e5880dca96fe01",
    "x-vc-bdturing-sdk-version": "3.7.2.cn",
    "X-Argus": "moUFag==",
    "X-Gorgon": "8404401e04018f89eb39bd577080862c02e1eb1a1abf9362494a",
    "X-Helios": "CUEyISc0RcYO/E6fCirkL460sR37Rm8oh81lY3r9RsmzLEIF",
    "X-Khronos": "1778746778",
    "X-Ladon": "agWFmg==",
    "X-Medusa": "n4UFarfOSqDT8AgppTCrRrjoyTxedQAB7CUqzJtdASUPWEIaHRANGievRIQuEseR/FlGvoHnJCrkJsyjUgslKykuV1xEuHpuTQZZmzpy75/GUMgk+X5xQaesRxcqf1GOEecURuanUnsoO5H0+VmX8z23+8TLinY8LKg6WAdenhWm6zT1Y0H73WBUmK6tucr60qAFZwg8s9kaS7UfyTqOrx6eSlca3PZ70y4y5lDM+U34H0eTDPdBYK+Pt5f2Smhtnhd1MJF6RFnaK/SX7wLq9SIVhi5xzpK3C4c9mMcy8TyJzWU+MhkoKl24WARpysn7j+QqsqwcyA+twfvqgxk59NoGsvbCmmMapZ+i5UzHYLWKhQADa/RoYdDO//oZ7UeNRGqv753f1CLC8RNARDDPruz4FxuxfZBVQLm3VnEAn10MkANRveT3c8w8s8knXFpMXPevivmSZ/asGhVdY02LhQM9lviZqaYNwIMzsIouQzlGuVL/gc0lJcjkaXTaD/pTfhNJ+1tQnojCs3eL5xf+ToyDRQ6pbH7PCGXxPijNQ36yt6OYWHiu+hVIFO5HVyt3T/QV6hqIExvRU71VhHnv2zg2y9pA8pxdgkRZhI3CZ+gBA4/F6YBkfZxqU/YE5RQeNywMOmXQMddqhzpgaWh54DYbtcIHV+fRyksZqpYtLuhEbnNULHWxxqTSjMx4JHVcnzE6PqS43fWHVDfMjIUic/Cqr1WDmvOvzCCXOGZ4tbqj4lMfmvc6sDM4FECHLvSIAV2a2bAXIiVfNj97jlUsD8jwbAmZuKUjIJvsAMv8ZuNFWd+5RAa/zxTGNsjVV9wAYaTQszQRhwnqa8U0U/8r959U2SpDitUw4dpib6eyvAHQH4G8Ga2O57pyeBwriTssxz/lQlBg8Vu+IolJr1+rZnygeKaWWOprVn5gXMkwFgfV/83jWF4zkxqXCCAqGQoFbbPH/4a59BaGyFP4Vxn/+FcY+/UU",
    "X-Soter": "AAEAAgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
}
url = "https://commerce-api.faceu.mobi/commerce/v2/subscription/sign_and_pay"
params = {
    "iid": "555733793379243",
    "device_id": "555733793375147",
    "ac": "wifi",
    "channel": "pc_jianying_android",
    "aid": "1775",
    "app_name": "videocut",
    "version_code": "196001600",
    "version_name": "19.6.0",
    "device_platform": "android",
    "os": "android",
    "ssmix": "a",
    "device_type": "2206122SC",
    "device_brand": "Xiaomi",
    "language": "zh",
    "os_api": "32",
    "os_version": "12",
    "openudid": "ca46677b15440f5f",
    "manifest_version_code": "196001600",
    "resolution": "720*1280",
    "dpi": "320",
    "update_version_code": "196001600",
    "_rticket": "1778746239310",
    "cdid": "0e6107e0-834f-4d9e-873e-ddee0238dd23",
    "uuid": "ffffffff-dc24-029d-ffff-ffffef05ac4a",
    "effect_sdk_version": "21.3.0",
    "first_launch": "0"
}
data = {}
data = json.dumps(data, separators=(',', ':'))
response = requests.post(url, headers=headers, params=params, data=data)

print(response.text)
print(response)