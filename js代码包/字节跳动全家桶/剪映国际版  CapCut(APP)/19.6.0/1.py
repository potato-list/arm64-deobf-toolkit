import requests
import json

# 请求 URL（直接从你日志复制）
url = "https://commerce-api.faceu.mobi/commerce/v2/subscription/sign_and_pay"

# 请求头（1:1 还原你日志）
headers = {
    "cookie": "odin_tt=96b724829ea6fd0c761a4720beaa143e411d2ad6969b592ec5e9e8b933a3d4d668dccce98f5d26f46d77516380cfe862e804ae9b2f7bfcd725c7204f59b8dbf332c9f7d0b48521ae8a087b6f4c67eeed",
    "lan": "zh-hans",
    "loc": "cn",
    "pf": "0",
    "vr": "288382976",
    "appvr": "19.6.0",
    "device-time": "1778750105",
    "tdid": "3563997943044907",
    "sign-ver": "1",
    "sign": "0fba08e69c13fee9b2b4dad0bca5bd3b",
    "app-sdk-version": "169.0.0",
    "appid": "1775",
    "app-script-version": "1.0.20",
    "ac": "wifi",
    "retouchpics-sdk-features": "eyJhY2NlcHRfbWF4X3ZlcnNpb24iOjEsImFjY2VwdF9taW5fdmVyc2lvbiI6MCwiZmVhdHVyZXMiOlsiZWxlbWVudC5haWdjX3RlbXBsYXRlIiwiZWxlbWVudC5hbWJpZW50X2xpZ2h0IiwiZWxlbWVudC5iYWNrZ3JvdW5kIiwiZWxlbWVudC5jb2xvcl9zaGlmdCIsImVsZW1lbnQuY3V0b3V0IiwiZWxlbWVudC5kZWdyYXkiLCJlbGVtZW50LmRyYWZ0X2N1dG91dCIsImVsZW1lbnQuZWRpdC5icmlnaHRuZXNzIiwiZWxlbWVudC5lZGl0LmJyaWxsaWFuY2UiLCJlbGVtZW50LmVkaXQuY29udHJhc3QiLCJlbGVtZW50LmVkaXQuZXhwb3N1cmUiLCJlbGVtZW50LmVkaXQuZmFkZSIsImVsZW1lbnQuZWRpdC5ncmFpbiIsImVsZW1lbnQuZWRpdC5oaWdobGlnaHQiLCJlbGVtZW50LmVkaXQubGlnaHRTZW5zYXRpb24iLCJlbGVtZW50LmVkaXQub2lsVGV4dHVyZSIsImVsZW1lbnQuZWRpdC5zYXR1cmF0aW9uIiwiZWxlbWVudC5lZGl0LnNoYWRvdyIsImVsZW1lbnQuZWRpdC5zaGFkb3dfbmVnYXRpdmUiLCJlbGVtZW50LmVkaXQuc2hhcnAiLCJlbGVtZW50LmVkaXQuc3RydWN0dXJlIiwiZWxlbWVudC5lZGl0LnRlbXBlcmF0dXJlIiwiZWxlbWVudC5lZGl0LnRvbmUiLCJlbGVtZW50LmVkaXQudmlicmFuY2UiLCJlbGVtZW50LmZpbHRlciIsImVsZW1lbnQuZ3JhZmZpdGkiLCJlbGVtZW50LmhkciIsImVsZW1lbnQuaW1hZ2UiLCJlbGVtZW50LmltYWdlLmFpX3RlbXBsYXRlIiwiZWxlbWVudC5pbWFnZV9jb250YWluZXIiLCJlbGVtZW50LmltYWdlX2NvbnRhaW5lcl9sYXlvdXRfdjIiLCJlbGVtZW50LmltYWdlX2NvbnRhaW5lcl9tdWx0aV9sYXllcnNfdjJfc2luZ2xlX3Nsb3QiLCJlbGVtZW50LmltYWdlX2VmZmVjdCIsImVsZW1lbnQuaXNfYmFja2dyb3VuZF9pbWFnZSIsImVsZW1lbnQubGF5ZXJfZWRpdCIsImVsZW1lbnQucmVwbGFjZWFibGVfY3V0b3V0IiwiZWxlbWVudC5zdGlja2VyIiwiZWxlbWVudC5zdmciLCJlbGVtZW50LnN2Zy5ub251bmlmb3JtX3NjYWxlIiwiZWxlbWVudC5zdmcucmFkaXVzX3JlY3QiLCJlbGVtZW5udC50ZXh0IiwiZWxlbWVudC50ZXh0LmN1cnZlIiwiZWxlbWVudC50ZXh0Lmdsb3ciLCJlbGVtZW5udC50ZXh0X3N0eWxlX3YzIiwiZWxlbWVudC50ZXh0X3YyIiwiZWxlbWVudC52aXBfcGxheWZ1bmN0aW9uIiwiZWxlbWVudC53YXRlcm1hcmsiLCJlbGVtZW5udC55a19pbWFnZSIsImVsZW1lbnQueWtfaW1hZ2UudGFpbG9yIiwiZWxlbWVudC55a19zdGlja2VyIiwibGF5ZXIuYmFzZSIsImxheWVyLmNvbWJpbmF0aW9uIiwibGF5ZXIuZmlsdGVyIiwibGF5ZXIuZ3JvdXAiLCJsYXllci5vdmVybGF5X21vZGUuc3VyZmFjZV9maXQiLCJsYXlvdXQuYXNwZWN0X2ZpbGwiLCJsYXlvdXQuYXNwZWN0X2ZpdCIsImxheW91dC5jZW50ZXIiLCJsYXlvdXQuZml4ZWQiLCJsYXlvdXQuc2NhbGVfZmlsbCIsInRlbXBsYXRlLmVtcHR5X2ltYWdlIiwidGVtcGxhdGUud2ViIiwidGVtcGxhdGUud2ViLmltYWdlX3VucmVwbGFjZWFibGUiLCJ2aW1vLmZsb3dlciIsInZpbW8uc3RpY2tlciIsInZpbW8udGV4dCIsInZpbW8udGV4dF90ZW1wbGF0ZSJdfQ==",
    "hdr-cpu": "Qualcomm Technologies, Inc KONA",
    "cache-control": "no-cache",
    "sysvr": "33",
    "ch": "pc_jianying_android",
    "uid": "0",
    "compressed": "1",
    "did": "ffffffff-a627-6d54-ffff-ffffef05ac4a",
    "model": "U00tRzc4MEc=",
    "manu": "c2Ftc3VuZw==",
    "gpurender": "QWRyZW5vIChUTSkgNjUw",
    "hdr-tdid": "3563997943044907",
    "hdr-tiid": "2926214140425991",
    "hdr-device-time": "1778750105",
    "version_code": "288382976",
    "hdr-sign": "fcec617de054bd6af89c000f8ab8395d",
    "hdr-sign-ver": "1",
    "x-vc-bdturing-sdk-version": "3.7.2.cn",
    "commerce-sign-version": "v1",
    "sdk-version": "2",
    "passport-sdk-version": "505194",
    "content-type": "application/json; charset=utf-8",
    "x-ss-stub": "337386007D2EEA1175371FDBFF29F2B1",
    "x-bd-content-encoding": "gzip",
    "content-length": "393",
    "x-ss-dp": "1775",
    "x-tt-trace-id": "00-25c4a8e10dca96fef601b2bb529606ef-25c4a8e10dca96fe01",
    "user-agent": "com.lemon.lv/196001600 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:c7230871 2024-12-10 QuicVersion:3f326df4 2024-11-14)",
    "accept-encoding": "gzip, deflate, br",
    "x-common-params-v2": "iid=2926214140425991&device_id=3563997943044907&ac=wifi&channel=pc_jianying_android&aid=1775&app_name=videocut&version_code=196001600&version_name=19.6.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=196001600&resolution=1080*2267&dpi=480&update_version_code=196001600&effect_sdk_version=21.3.0&cdid=5d6fc8ca-46e0-4f84-b189-8d1683779c41&first_launch=0",

    # 👇 这些是动态签名，必须每次重新计算
    "X-Argus": "mJIFag==",
    "X-Gorgon": "8404a03b000137d5bcb25d0a861aefd4c00e9ddb68d5e153e0c4",
    "X-Helios": "1lGXY+lbkNoiVnQt793M04Ua5NxKnKjt7i3g70McBrV90mIl",
    "X-Khronos": "1778750104",
    "X-Ladon": "agWSmA==",
    "X-Medusa": "nZIFarXZSqDR5wgppyerRrr/yTxQ/wAB8GU/wu1+gQkPGEEDMz9b4vfhq/NjQ6v6zwE9U7CS6tYLTlMfYwSILkHpsOrK7ykujqPLvKLf+I1s2ZGNeVOchEC24KINAhtOHlFRpNXMqorUvcjqdV6jqMCylyrVGBz6yDRQoC3+cemM8BhpbTieDnomlkYqACApsHD3w+56keP05mrj71bqej/M7KjgWhV7vHNmBY1yTStebT3FZwerUPvnniTSV2ZwIBhUZM8IwAoNRNwHGDHFfK/IndISlx8N8H+U2QzbnNr/92bMF19kqSlHu5iINBgwOIsYpo00zvRzmmPWtTrmwAXGuq1S0TI4ZH0RvNP92SO+CV86cyDIxwqPyLGgoLc+2CoA3uiz3vbJAMhyZcAQvt1t4PRORVghBtyrOX6EPsgsav4VOJX9MoraZV4yQX++YBt2Hd/m+11vhorjuG8nOrMnI2KvWI7aFaCVLeCPA0OaaPxOBpkQLQNhSR92qSxvgYZA2OglTd/lZ1aKf6Xs6qMzMbXxyodW/kb67BP8zyA5W9uTelfmZDD3FHDWxRUfszkffswYqQ/OZ8UH3IKCEzcK6uHwHalcXW4PUmCxaWbOlSVAaMi7P0r2pqdnPj6mDVtalcnXMkiOEXWuMbYLtsu6BVPfvMjFc1YDFZ4dcpDFCxXf/Tuio9sBk7NgCS0wTkI0IFUdkgKmmnot9GmMCLu9zlIxCsf6/q1NAGyLKjYhYGTzH5KTfvTAd1YbWULEcY1AP6bC2yDY1cwMLa/Nsr/aaBVdPZ1dp1tY6myh8JGGppysHoKX/lWsjxsqXdsMJqG8as03jmgx63GkAogy3Em6ERBhnFfT5/Jz7fdeT4yWhAVtg+o6R7dKjfsYdYmF1oPuLxc5fvxMqkpnxClVzfIGDUSvkFWWuANmg5LZCU9CEf/aRTkXbWtEMEyZ7WlAQQypwX5YbL4nHoe6YqzKhN+K77406f/7v0v/+75LiDg=",
    "X-Soter": "AAEAAgABAgICAwIEAgUCAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
}

# 请求体（你日志里 Arg6 是二进制 gzip 压缩的 JSON）
# 这里给你留空，你抓包拿到真实 body 替换即可
data = b'{\x00\x00\x00...}'  # 替换成你抓包的 gzip 压缩体

# 发送请求
response = requests.post(url, headers=headers, data=data, verify=False)

# 输出结果
print("状态码:", response.status_code)
print("响应:", response.text)