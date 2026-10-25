import requests
import json


headers = {
    "User-Agent": "okhttp/4.10.0",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json",
    "x-zp-utm-client-version": "u",
    "x-zp-departmentid": "",
    "x-zp-oaid": "",
    "x-zp-rt": "f99ae55b188e4912997b4aba6df584b5",
    "x-zp-client-id": "00000000-79cc-7394-ffff-ffffef05ac4a",
    "x-zp-version": "8.14.4",
    "x-zp-channel": "tengxun",
    "x-zp-t": "1770019785500",
    "x-zp-client-type": "a",
    "x-zp-page-code": "5394",
    "x-zp-business-system": "95",
    # "x-zp-device-id": "00000000-79cc-7394-ffff-ffffef05ac4a",
    # "x-zp-device-sn": "b064761757e44759a911bb727f855b23",
    "x-zp-user-role": "PERSONALLY",
    "x-zp-at": "91aeaec34e6e4b48a630df14a3c78156",
    "x-zp-user-agent": "Mozilla/5.0 (Linux; Android 13; SM-G780G Build/TP1A.220624.014; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/144.0.7559.59 Mobile Safari/537.36",
    "x-zp-rf": "t",
    "accept-language": "zh-CN,zh;q=0.8",
    "x-zp-zadi": "",
    "x-zp-platform": "4",
    "content-type": "application/json;charset=utf-8"
}
cookies = {
    "uid": "1210335231",
    "access_token": "91aeaec34e6e4b48a630df14a3c78156",
    "refresh_token": "f99ae55b188e4912997b4aba6df584b5",
    "ticket": "f99ae55b188e4912997b4aba6df584b5",
    "device_uuid": "00000000-79cc-7394-ffff-ffffef05ac4a",
    "app_version": "8.14.4",
    "platform": "4",
    "business_type": "0"
}
url = "https://cgate.zhaopin.com/positionbusiness/searchRecommendCampus/searchRecommendCampusHomeTab"
data = {
    "purposePattern": "2",
    "pageIndex": "1",
    "eventScenario": "nativeAndroidCampusHome",
    "resumeVersion": "1",
    "pageSize": "20",
    # "resumeNumber": "663C45FA4FA212C6ADB036926C260C64A1B26EAAED716A8E1DB3980A837DA4F26479C326AFC3068EC56E457295BB5162_A0001",
    "order": "107",
    "x-zp-utm-client-version": "u",
    # "rt": "f99ae55b188e4912997b4aba6df584b5",
    "d": "00000000-79cc-7394-ffff-ffffef05ac4a",
    "os_version": "13",
    "channel": "tengxun",
    "version": "8.14.4",
    "platform": "4",
    # "at": "91aeaec34e6e4b48a630df14a3c78156",
    "identity": "1",
    "businessLine": "com.zhaopin.social",
    "anonymous": "0",
    "userRole": "0",
    "oaid": ""
}
data = json.dumps(data, separators=(',', ':'))
response = requests.post(url, headers=headers, cookies=cookies, data=data)

print(response.text)
print(response)

