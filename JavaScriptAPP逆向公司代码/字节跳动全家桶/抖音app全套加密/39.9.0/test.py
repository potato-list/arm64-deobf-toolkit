import requests

headers = {
    'x-tt-request-tag': 't=0;n=0;s=0;p=0;mp=0',
    'x-tt-dt': 'AAA32Q4UNRYMB2NCTND5WKLF4A6QR5NPHWBNHRKRTHQ4IZFVOBGX46ERB7DZW5JL5H26234UJC6D7QZ43BHX3TWDJC6ZJ5WMXUKRDLWQ3DNBZ3VPCEHDEEQIUQHOGAQF66YSF6PQTOOV5IV4FHHNDRQ',
    'activity_now_client': '1786443373187',
    'sdk-version': '2',
    'passport-sdk-settings': 'device_transfer_s_0,device_transfer_ab_0',
    'passport-sdk-version': '605103',
    'x-vc-bdturing-sdk-version': '4.1.4.cn',
    'content-type': 'application/json',
    'x-ss-stub': '55B4565D5AB0F017347E42E31E006343',
    'x-ss-dp': '1128',
    'x-tt-trace-id': '00-f05297210da0961404845a71be970468-f05297210da09614-01',
    'com.ss.android.ugc.aweme/390901 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion': '0b6ae74d 2026-07-20 QuicVersion:ad8082fb 2026-07-17)',
    # 'accept-encoding': 'gzip, deflate, br',
    # 'X-Perseus': 'RCRRRMy71x7MbYTxC+XOx3G/uk3SouSU8/W9DHUUGEWLVnx4SO9fBwNS0BWMjPqEhNSSfMcFxW8y7YEkP4C0MHWLzfiKThcMmfrpcux7lA7zht7+FNLB9x9UQehKulhzy0b5SZFCgRI7jqDoQKdO1a13c/N8m3IePcPrPWfHg/KSCvDkvPt3KR6DNUkZW44yrmAB7tmKmdMskpdefuSFV4fnmnxvftdu4dCY+n3vSQ3ucT2ANfMR0ij9gN2UZqjBGO9TttlRMPRTyHJV9y1LAOh7hqVeEOb3dVk4Z0vm8CFzn9WLGIjM2ojfURiwdAERor2SexRYaZIlLWqM4C7O8Kr/qsftIjPTO1eaYRK9K88QhcQIlEoRbk9mZseftKcUZwIwAC7fjQTKgukj4fDau9h11zxysnZQ5RH6mISOGQq4kQXlR7HfT8Kp5o0DN93IMf9hZjdQrnCDiA/0lc+SfX3oGO5GNuTzaID6Ectb1n8zJ/JtnIa4FoXc7tT4bT1WLNVXeclRw+bQFLPTGap4M/++huvtz+chWJV552IKp/etE01YEGDxm+CNCgGqFDDyq9NSaq/KhBCdeB8WsJYhxvZsENSMtB2+U6d1RawVS30Vw1EqIdQ+mqH8AAbHtFdG4UFmHLX7mAPd9oW4RrKqWPNEZMx9OtD0iqBXKDfdl7+7LM5xtCxdqiplftMNljIwIkKjBQ9xCoMn+AjK1MTAeKP5PNTouxLxnDCpKH2BWliw2zUg5jR/1mpOPRIi1605q/9ABwujjd6ZejIwVDycSpWQco/prDfmBXxw/+IL+Rt0Zt9b5eFlY10Ub1qEAnqPYOGS7SI3Ar/xgaEx4S/zXLMR',
    # 'X-Medusa': 'a/Z6agdsUUAubdX77Tx4AK7A3pRepQANu550N5xY219doaX9zbXSXOMhAZIPmAMVJMefGvT6JgEfydIKlGkmFkwqEgFe3ToqzDwh3UHrcdBvPP0tQoE2lZGUfaL2vEalmk+8N8EL+exlBLws4hE7DyYHwF2X9Xt+RykG1k82R4sWFHnHHBQ/xHzminqyZUeGSPQMJoGYQE/HAlS2qdySKLW9+avdRnye7hRvCvcpe97hfdcMY7PnzFMgmPjVVxVYgxkBmTjd9hgjLZHPOszocl97L2ZpN8deV3KteUhqnCKdJVO70gYFl1Fk9Oz3ZuhPUsnqiX8Ft5JAQYEzwfE5Yp4v8dK2JZT0tXX/+W91//lv0l4=',
    # 'X-Argus': 'bPZ6ag==',
    # 'X-Gorgon': '8404c09b0000bb7e641e6c8b0044b6a63c759f098144871bd469',
    # 'X-Helios': 'FsPuTkt+MQQxMrsUnXTqRM/HQcW8X2aYgdxXQZT0frPED06V',
    # 'X-Ladon': 'M2phnA==',
    # 'X-Khronos': '1786443372',
}

json_data = {
    'common': {
        'app_version': '39.9.0',
        'device_id': '2825063062062503',
        'app_id': 1128,
        'sdk_env': 'ONLINE',
        'platform': 'ANDROID',
        'device_model': 'SM-G780G',
        'os_version': '13',
        'sdk_version': '6.0.0-android.1-bugfix',
    },
    'req_info': {
        'req_type': 'RETRY',
        'is_retry': True,
    },
    'custom': {
        '6e5ea4687a1ae236f7677bed242a0bdd': {
            'business_version': '10.6.5',
        },
        '5fb33cde3ebff01c8433ddc22aac0816': {
            'business_version': '39.9.0',
        },
        'c0493580c3e3829043cb33227b6e2d80': {
            'business_version': '8.1.7',
        },
        '11f41d655db1c7dd83e5c59c5122ca5e': {
            'business_version': '4.4.1',
        },
    },
    'auth': {
        'random': '1786443371',
        'sign': '1d8a63c4390770ecae52ba5830b0e5b4',
    },
    'local': {
        'version': '0',
    },
}

response = requests.post(
    'https://api5-normal-m-zjg.amemv.com/gkx/api/settings/v3?klink_egdi=AAJ9Sz7E05ehNSBLBLVpnS4U942eMJIm6Ne0VMbPJ244NnlN7lzr5Xjz&iid=7668586467710830138&device_id=2825063062062503&ac=wifi&channel=huawei_1128_64&aid=1128&app_name=aweme&version_code=390900&version_name=39.9.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=390901&resolution=1080*2267&dpi=480&update_version_code=39909900&_rticket=1786443371892&package=com.ss.android.ugc.aweme&first_launch_timestamp=1784253470&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1786443371&cdid=61f0051c-4f2a-49d7-bf8b-2d204d3c389b',
    # headers=headers,
    json=json_data,
)
print(response)
print(response.text)


