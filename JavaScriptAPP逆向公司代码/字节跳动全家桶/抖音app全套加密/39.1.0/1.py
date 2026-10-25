import requests

cookies = {
    'passport_csrf_token': '7ed3e9dc75a8430e253297b6e66e50be',
    'passport_csrf_token_default': '7ed3e9dc75a8430e253297b6e66e50be',
    'odin_tt': 'ce377f6c4b3718cf0b73a9d6091fa80f1ab8f90ce8f49750fc4f7d3f88c3c4d3f41ce93c777dbebad553b963d2e38ce525733217dd3e3749e2cd72a35527ddff2817187cfe2058b645ac1ed909a30208',
    'uid_tt': 'cc078788803ebfab4c76dc346cd2a2cc',
    'uid_tt_ss': 'cc078788803ebfab4c76dc346cd2a2cc',
    'sid_tt': 'f10fce00486fd075c450b5be833741a7',
    'sessionid': 'f10fce00486fd075c450b5be833741a7',
    'sessionid_ss': 'f10fce00486fd075c450b5be833741a7',
    'is_staff_user': 'false',
    'has_biz_token': 'false',
    'passport_assist_user': 'Ck9j1C_Def8CVHHxO_QbZQZbH9291Vb6svR0A2o_8v350d0DYnGlzN31H6azoTsl5QQF41yXlBYnhsVUul6ALC1uuWWf0B0SDC0uY__oU5nIGkoKPAAAAAAAAAAAAABQeyhf-ZcyorU_NE6S1YnxxUnTUh4Ix-V68BM9ckLMovfWd-td91eRDPjt4Wdr-EUgvRCS7pIOGImv1lQgASIBA83Pa_I=',
    'store-region': 'cn-hb',
    'store-region-src': 'uid',
    'install_id': '7647910951672448561',
    'ttreq': '1$f1d9cb04b7fb2ba65ca67e22a72d1b5d8cab3897',
    'sid_guard': 'f10fce00486fd075c450b5be833741a7%7C1780668245%7C4665690%7CWed%2C+29-Jul-2026+14%3A05%3A35+GMT',
    'session_tlb_tag': 'sttt%7C9%7C8Q_OAEhv0HXEULW-gzdBp_________-dL0lQxM_t9BOwOoTe2dastLQOVLgfSH7bBj8weDToAWo%3D',
}

headers = {
    # 'cookie': 'passport_csrf_token=7ed3e9dc75a8430e253297b6e66e50be; passport_csrf_token_default=7ed3e9dc75a8430e253297b6e66e50be; odin_tt=ce377f6c4b3718cf0b73a9d6091fa80f1ab8f90ce8f49750fc4f7d3f88c3c4d3f41ce93c777dbebad553b963d2e38ce525733217dd3e3749e2cd72a35527ddff2817187cfe2058b645ac1ed909a30208; uid_tt=cc078788803ebfab4c76dc346cd2a2cc; uid_tt_ss=cc078788803ebfab4c76dc346cd2a2cc; sid_tt=f10fce00486fd075c450b5be833741a7; sessionid=f10fce00486fd075c450b5be833741a7; sessionid_ss=f10fce00486fd075c450b5be833741a7; is_staff_user=false; has_biz_token=false; passport_assist_user=Ck9j1C_Def8CVHHxO_QbZQZbH9291Vb6svR0A2o_8v350d0DYnGlzN31H6azoTsl5QQF41yXlBYnhsVUul6ALC1uuWWf0B0SDC0uY__oU5nIGkoKPAAAAAAAAAAAAABQeyhf-ZcyorU_NE6S1YnxxUnTUh4Ix-V68BM9ckLMovfWd-td91eRDPjt4Wdr-EUgvRCS7pIOGImv1lQgASIBA83Pa_I=; store-region=cn-hb; store-region-src=uid; install_id=7647910951672448561; ttreq=1$f1d9cb04b7fb2ba65ca67e22a72d1b5d8cab3897; sid_guard=f10fce00486fd075c450b5be833741a7%7C1780668245%7C4665690%7CWed%2C+29-Jul-2026+14%3A05%3A35+GMT; session_tlb_tag=sttt%7C9%7C8Q_OAEhv0HXEULW-gzdBp_________-dL0lQxM_t9BOwOoTe2dastLQOVLgfSH7bBj8weDToAWo%3D',
    'x-bd-client-key': 'f21928cfc1df0febca86cb3169628a15a935a1656723cdf9b6cd568ba663896484609486196db2930052c33d23c14e2f7ff21463cb983c77898fe100b34a3cd8',
    'x-bd-kmsv': '1',
    'bd-ticket-guard-display-os-version': 'TP1A.220624.014.G780GXXSFEYC1',
    'bd-ticket-guard-version': '3',
    'bd-ticket-guard-ree-public-key': 'BNlKWhXOHsTxZmkc6iPdMDdQLIVoTjh3wmLVoURBToUKG6/cHMclg/dvMOAipBDYhN1KixVY05OBcai3x1YwrAM=',
    'x-tt-passport-mfa-token': 'CjYJMH30l61JiOL4xb2Nge0SV0lMMHZDrk0sREZMhDUE8FHnspWd0V4UMKFw0k/iJywF1lTJCJIaSgo8AAAAAAAAAAAAAFB7f33Hqa8t0wrR4IuOdddSips30jVZ/YprCQQHR6SRKJhyBtTdubUHr8+a5TS+s32TEKXtkg4Y9rHRbCACIgEDWrOb/g==',
    'x-tt-token-supplement': '058b61032a3a4088e1f5f24a26cbba293e2bbda1cf4dd521574ffd07f3fd57d3f391041e10ff8a090b984d30e2297b04dccb4e5a99072d8171f9026960e378d79f1',
    'passport-sdk-settings': 'device_transfer_s_0,device_transfer_ab_0',
    'token-tlb-tag': 'sttt|11|we5a8nX-8MSrYffg77imKf________-_YS-cGqjDc1-vVjCLIhRDTwSN88au_XGqz1n1q49W7a0=',
    'bd-ticket-guard-client-data': 'eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc4MDY2ODMxNywidHNfc2lnbiI6IiIsInRzX3NpZ25fcmVlIjoidHMuMS5mMjg4M2M0MmY5NzdhOGZhYjNmZmUyNWVkOTkzNGFjMjQyODc5ODI5NDJmYmUyYmM4YzQ4Y2E5ZmZlZmQzNzY4YzRmYmU4N2QyMzE5Y2YwNTMxODYyNGNlZGExNDkxMWNhNDA2ZGVkYmViZWRkYjJlMzBmY2U4ZDRmYTAyNTc1ZCIsInJlcV9zaWduIjoiIiwicmVxX3NpZ25fcmVlIjoidFVrWkluelpiN09ValJDZzZ4QzRIWkxRRjJYUDBRQXh0NXFnM21WcTVtdz0ifQ==',
    'sdk-version': '2',
    'session-tlb-tag': 'sttt|9|8Q_OAEhv0HXEULW-gzdBp_________-dL0lQxM_t9BOwOoTe2dastLQOVLgfSH7bBj8weDToAWo=',
    'bd-ticket-guard-iteration-version': '3',
    'bd-ticket-guard-client-cert': 'cHViLkJBTXo2ZlY0ODZ0ZGtCbjUxT3VEZzlHckV4aFFQdlY5dTdIMXkyU2tOTlhwYzdpcUxiTjhIa3FGZjRHSGtqVS9pM3oycXl3RkZSZWt3dVErWEdPSm9ZWT0=',
    'bd-ticket-guard-static-sign': 'MEUCIE0cRR7+9NL3b+iMH2rhahdm2AHECPQr7sfSvmI1WOuQAiEA/0k2cCcat5J5cFSKMizILN3h18joq4z5n2CFj2iHI5g=',
    'bd-ticket-guard-static-ts-sign': 'ts.1.69e077c304965f3bc0893b6269bda54129ceb11cb68d1a843005db5589735347c4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d',
    'x-tt-token': '00f10fce00486fd075c450b5be833741a70581b8079a53aa763737e49bb453220ba07ee4241d68c0f2b9c9adcaac37c290e6b11547bd830340d8551ccc4f6d0f31edb46de71a22471584b64c887aca32397b28ff2ceeeb8904cdd7bc2b45bbe007051--0a490a20b34d449ff75811872b264768661db28164677ee6d38837538effcc5cd30e2ee51220f61da902e49ce6ca1807c64f0873ea2d3ba403a57b90fd91c4b13b80388a431118f6b4d309-3.0.2',
    'bd-ticket-guard-key-sign': '64ca051100dc073e503bedb15c4c1be3bfc188779098e19cd982e634a97f6160c4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d',
    'bd-ticket-guard-sec-ts': '#TBh4Huv5q+tuBlLBwnoZF7+jER90g1avfjxIjoIpHD2y6NvJVzIGM3exgrHn',
    'passport-sdk-version': '60579',
    'x-vc-bdturing-sdk-version': '4.1.3.cn',
    'x-tt-request-tag': 't=0;n=0;s=-1;p=0',
    'x-bdn-env': 'prod',
    'x-siren': 'UQyF0XpLxB',
    'x-bdn-client-timestamp': '1780668317889',
    'content-type': 'application/json; charset=UTF-8',
    'x-ss-stub': 'D77301ED33B08CDAB18476EE9E59C673',
    # 'content-length': '334',
    'x-ss-dp': '1128',
    'x-tt-trace-id': '01-981a42760da0961404845a728a0e0468-981a42760da09614-00',
    'com.ss.android.ugc.aweme/390100 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion': 'e3d16265 2026-05-11 QuicVersion:afeca321 2026-04-27)',
    # 'accept-encoding': 'gzip, deflate, br',
    # 'X-Argus': 'ndciag==',
    # 'X-Gorgon': '8404c0bb000003c7f12bb58b91ce6bd1d45c738477b745a5ce6f',
    # 'X-Helios': '6MO/cwlBPLhfyd9idYE5o2jH72acQobnKyKEqSUazkBhnJZv',
    # 'X-Khronos': '1780668317',
    # 'X-Ladon': 'X2m36A==',
    # 'X-Medusa': 'mNciarCcbaDUoi8pomKMRr+67jxpMgABSXWYBktAAYUKGD1JDXfQE6ZzJ55JkOzCwc+zu8x/HhL1la6uIEjoeUojx0YUGFPa6d+pv01/E7g+ERAc5lsPXhHUH1htyCSswO1fA3r96QsLJi9wF3LqWjxICyFKPEf0g7h6GLfHYUqSBJoCNHfqwFM77Ct7UmDt96MyZiE/h77q7QmiTBx5brG82Ic6Q0c79GdqIBg+KdIUqwHyAhRIHv+CvqDJXFdeTD5dvTmTguEEiZ4hESlBjvlYsQRHI9JN0JmsvCAuOjG7V5nMqivWpnHSQ06ZclgzZrCKwWwZP38f6mYkXPpCigfg/ZNdv3BUko78GZbu+6W2n3zF5OhHd9qTL+tQ/LSi5b8/inum0sYx8FG8sLLfSi8RlixqmFvM/3dWq+T2wZ4qfXwNFuRkgAbb+CiXL9XVAoKyS23/tgdmT77lJ4cwwzDLNukf+0upAJ1YLSD/lv6xKSH8w6Xp5YuT3AZsWlMj+X/XjL6g5ZW1TgwmUwtB5bwnmKzRdp9BhuKSGPb6VyMW8eJBNq4gqTT8ehM0hwNrkUdJ31Ad+fqaxqlauPm4deJCVYtAtmePPl3B4hKQZLlKO75frxRUd4476qeiIn0aTBedJA6zXdhnRG5Ojx2jJjoJfl4HRcFEp6WMKcYuUeWccCPrR8z9lHNZuEB+ghfUFS19/m6D8adnhYtgq0WNt/7LBjQGf81CFximCiNsM6JiS+gDy4VzX6vKoesfcj9QtzxSRdWkzIUiGSuz6GqQVHsHYN8RtgqMLMTwKIdjlB+CbeyJaZRY5GR1CqHDJYnDo0x7XzAU63LRhv1NgrRJAfBib2vxpMrNYeQ4OJJW7TJNAF7pBIZ3zjRR0sqPIGtEjODoTMkk4TnRHafmrPj5SmMLOD7lru3r4f4cDnBadX0ME1ymSKxu2ExRAqZqL6g+tQx/rSqkGGPc0A1Lgg/HdHCRKF47Bc0ZZKU+/4Ai0aNG17NR3zz6e7SLhRCwZjRHMWwn2SReuIjIkLQuAVs8Sr+CzmgTaIXAJ2Z2RZ6qoKPnlVXLekmjTgbEs7rdXrAg+2myj2PIkYmrggm9mE7oCVkrMG1InRsauVeYTFMRYF54gs2sdD6i5nX6glZ787llVIc/1NfilMGDUy6dqUqpvER963nM6MHuMrTbRzHkq5z1dr9jQZ0pEsQgsao1bL3OEd+B6MIKBM7C6n38w6v//Y/8//2P/E5P',



}

json_data = {
    'act_common': {
        'sdk_version': '8.89.0-rc.14',
        'api_version': '8.89.0-rc.14',
        'static_settings_version': 60,
        'dynamic_settings_version': 60,
        'polling_settings_version': 0,
        'act_base': 'zUsPqDYaFZyIlk6kbuDde3o5_Z-OhKovJZdNqwFWxU0',
        'act_data': 'MfYeUkTYIYLkj1mL39pAQg',
        'act_token': 'twjGjNk6az-tW46G5uiz9MDB7gBFr397h9CFKxXmYPDQxA-aopqohm07SkCBttjJ',
    },
}

response = requests.post(
    'https://polaris5-normal-hl.zijieapi.com/luckycat/crossover/v:version/ack_install/?iid=7647910951672448561&device_id=2825063062062503&ac=wifi&channel=gray_39100100&aid=1128&app_name=aweme&version_code=390100&version_name=39.1.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=390100&resolution=1080*2267&dpi=480&update_version_code=39100100&_rticket=1780668317879&package=com.ss.android.ugc.aweme&first_launch_timestamp=1779765169&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1780668317&cdid=36ab312d-abb9-46c5-8429-2d5aff26b2a0&rom=SAMSUNG&has_alipay=0&p_switch=1&rom_version=unknown&luckydog_api_verison=8.89.0-rc.14&luckydog_sdk_verison=8.89.0-rc.14&is_teen_mode=0&status_bar_height=29&lucky_is_32=0&lucky_device_score=8.7189&lucky_device_type=SM-G780G&luckydog_base=zUsPqDYaFZyIlk6kbuDde3o5_Z-OhKovJZdNqwFWxU0&luckydog_token=twjGjNk6az-tW46G5uiz9MDB7gBFr397h9CFKxXmYPDQxA-aopqohm07SkCBttjJ&luckydog_data=MfYeUkTYIYLkj1mL39pAQg',
    cookies=cookies,
    headers=headers,
    json=json_data,
)

# Note: json_data will not be serialized by requests
# exactly as it was in the original request.
#data = '{"act_common":{"sdk_version":"8.89.0-rc.14","api_version":"8.89.0-rc.14","static_settings_version":60,"dynamic_settings_version":60,"polling_settings_version":0,"act_base":"zUsPqDYaFZyIlk6kbuDde3o5_Z-OhKovJZdNqwFWxU0","act_data":"MfYeUkTYIYLkj1mL39pAQg","act_token":"twjGjNk6az-tW46G5uiz9MDB7gBFr397h9CFKxXmYPDQxA-aopqohm07SkCBttjJ"}}'
#response = requests.post(
#    'https://polaris5-normal-hl.zijieapi.com/luckycat/crossover/v:version/ack_install/?iid=7647910951672448561&device_id=2825063062062503&ac=wifi&channel=gray_39100100&aid=1128&app_name=aweme&version_code=390100&version_name=39.1.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=390100&resolution=1080*2267&dpi=480&update_version_code=39100100&_rticket=1780668317879&package=com.ss.android.ugc.aweme&first_launch_timestamp=1779765169&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1780668317&cdid=36ab312d-abb9-46c5-8429-2d5aff26b2a0&rom=SAMSUNG&has_alipay=0&p_switch=1&rom_version=unknown&luckydog_api_verison=8.89.0-rc.14&luckydog_sdk_verison=8.89.0-rc.14&is_teen_mode=0&status_bar_height=29&lucky_is_32=0&lucky_device_score=8.7189&lucky_device_type=SM-G780G&luckydog_base=zUsPqDYaFZyIlk6kbuDde3o5_Z-OhKovJZdNqwFWxU0&luckydog_token=twjGjNk6az-tW46G5uiz9MDB7gBFr397h9CFKxXmYPDQxA-aopqohm07SkCBttjJ&luckydog_data=MfYeUkTYIYLkj1mL39pAQg',
#    cookies=cookies,
#    headers=headers,
#    data=data,
#)
print(response.text)
print(response)
