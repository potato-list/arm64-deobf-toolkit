import requests

# 请求 URL（完整保留你提供的地址）
url = "https://ec5-core-lf.ecombdapi.com/order/component/confirmOrder/"

# 请求参数（URL 里的所有 query 参数）
params = {
    "b_type_new": "2",
    "sub_b_type": "3",
    "buy_render_shape": "0",
    "klink_egdi": "AALz8zBClKdrBfrumSn19ZEFejh4nIlQmyPXq3XnxT9Q2jpCx2KsMmIK",
    "iid": "3352886667937482",
    "device_id": "3977374732998105",
    "ac": "wifi",
    "channel": "huawei_1128_64",
    "aid": "1128",
    "app_name": "aweme",
    "version_code": "380000",
    "version_name": "38.0.0",
    "device_platform": "android",
    "os": "android",
    "ssmix": "a",
    "device_type": "MI 8 Lite",
    "device_brand": "Xiaomi",
    "language": "zh",
    "os_api": "29",
    "os_version": "10",
    "manifest_version_code": "380001",
    "resolution": "1080*2154",
    "dpi": "440",
    "update_version_code": "38009900",
    "_rticket": "1777087915884",
    "package": "com.ss.android.ugc.aweme",
    "first_launch_timestamp": "1777085821",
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
    "ts": "1777087915",
    "cdid": "8e954d3a-54d9-49bc-b871-43f660323e9f",
    "net_lvl": "8",
    "net_weak": "1"
}

# 请求头（完整复刻 curl 里的所有 -H）
headers = {
    "User-Agent": "com.ss.android.ugc.aweme/380001 (Linux; U; Android 10; zh_CN; MI 8 Lite; Build/QKQ1.190910.002; Cronet/TTNetVersion:6f1e308d 2025-12-08 QuicVersion:21ac1950 2025-11-18)",
    "x-tt-dt": "AAAX6R4O3OVKQJ6XIOBYEQE7FJBGRTZIMUGFKODDKFR77D3UW5OVP7YATVIS4ZVI5KPXLYCT662P3L4UM6BRGVFTVV2GYWYK7Y4XHQTYMNQO6FE3SXVHNT4BOEH3O",
    "activity_now_client": "1777087916317",
    "compressed-bcm-chain": "H4sIAAAAAAAAAK1V225jNwz8F+d16ZIUJYp5W2T/oi0MXTdG13Hq2EiLIP9e2gnaJk6y2KLn4RzoSBpJM8PRw6Jdl/XN4vLnh0XdbxaXi0LLmtFk2dRSWHaWEBefjp2ru+vt/WrdfVBomTExwawtgXScULQZaGy5l84x5nJBPq1tb/bjZr+4fFjclq/j+L07bDZl9+dqvyvttyc4Rk4oHIkCiVJm+YxI+PdTcq9pTB2CLeZQHPh2t+2Htn/eTkYVZAwxJEmcxLIPKYf99Xb3NMIskgSNxuo9u+128/TfG19328Ptc+vx8fHTP0QQ52UlTeRk4LLjGQ2dKHZGAqqzgnBoUGIswIpCVXFgIafh35jLqkK0bJZM3sRUk5jYKoTQJ0jGAIUHQ0XLo/EYg84xvyuY5a5Go0HrUkBiG2CaXLoqmppGblHfE+z3w3C5TjDrjf9b3Y2ya9er0bYb8CVuYVP2Y7cu33756fbm62qzyrm0Wl3CyFnUuEvPgcIIGExUZHX3xyrkYEFX9/f3R6Hh+PLlPzYHslDK4ZU5UFxz5Bh6Euf93BwkmFSZJFE6rm//mzkQDXXZkmuz7BairtZ0xn0jMYqYYAQdIAUrHNVwv0wbOpp7er7m/nCzPn2fqd6Nu8O3D8/zHeLIh8d89YI47LMS6ojuU6Nyov9pufPpib7I1Zcr4vDZSxQVo0vxipGXNhQyljMuZi8tRJpQ6yB3d4yQmzJEt0cyZG0h/6fgYIuOZvrSGy1y7B25Bq+hpvNHC1xb804LkHUyCEaCYqpgyXMIeyds6VUxnjAzq0NK1rTszvspjl4iY52soboVZnFTmArkogSxtqaN3Uo23kL2QLB3NltnnCyex6V0d9cxPjyUyYPE2KPDSub6FqQXj74D2czF4a4we0CQFAdkVxlmwTintmyWLuI5JErI70FyYG5pQKgavRqyQJ0tQncvIOc+hPQHD24mST0HwNUWv420gE3P4lisRyxzDHnz4B/scuQea6EKONlTOGCDmgdCYE09KlGu/SIsHn/1iW2zOl2iz3cCc/aZGXRWp+yobvZwgmnBLzFMSabb8C+G3gameAcAAA==",
    "x-bd-kmsv": "1",
    "x-vc-bdturing-sdk-version": "4.1.1.cn",
    "bd-ticket-guard-display-os-version": "QKQ1.190910.002 test-keys",
    "bd-ticket-guard-version": "3",
    "bd-ticket-guard-ree-public-key": "BLPGHnqlgprIjtrGRLijRmpeqDd6Zwexfmji3LZOWjIdGjtJCEoCmEFHQn/sYEuZ4rqtTeK3X+v88MicksJ1bMk=",
    "x-tt-passport-mfa-token": "CjoYqo0OrqUMx0QHG5EOUAlZUV8W8l1/BF41qCHq5IaFed8lM/iNkyTfwSIoQUkyxIUrnufvx+0KIfDEGkoKPAAAAAAAAAAAAABQV++Lw7yB+bPw8vtOKasKhfNj5xZvRgRrs9sNKBGklFL7N3L0o+pqEugj6rP9feQz3hCL3Y8OGPax0WwgAiIBAzXfPt8=",
    "x-tt-token-supplement": "01c303e43e1d8b4319f4cd89c670a37fbd0fa2ae76f5f29f2a167480e1d53aef8b1b511c0c1ad69bdaaef1d496e037815720c382f7e22db9764f5cb6234f4cb61a1",
    "passport-sdk-settings": "device_transfer_s_0,device_transfer_ab_0",
    "token-tlb-tag": "sttt|8|_m1nFTPxMD-OWI5n4lgO9P_________5RiNoesDeW8Rs1mNAXa6kCnmDQuUVo110iOAx9SE9Rw4=",
    "bd-ticket-guard-client-data": "eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc3NzA4NzkxNSwidHNfc2lnbiI6IiIsInRzX3NpZ25fcmVlIjoidHMuMS5mNDQyMGJlNmY0MDI3ZmUzNTEyY2MyYjcwZmNjZGViMjliYjgyNjFjOTgzOWJkOTdkNWY0NGNiMGI3N2MxNDM0YzRmYmU4N2QyMzE5Y2YwNTMxODYyNGNlZGExNDkxMWNhNDA2ZGVkYmViZWRkYjJlMzBmY2U4ZDRmYTAyNTc1ZCIsInJlcV9zaWduIjoiIiwicmVxX3NpZ25fcmVlIjoiTW5TYlU1UWZIQS9ZMVhER1Y0RHlWU0tLRDFCZ1h0aWZZYlFKWHUvRHVVOD0ifQ==",
    "sdk-version": "2",
    "session-tlb-tag": "sttt|18|SdfuDOvb82RADXxTagN9J__________M5o3QWw73FCfyijL3bveUTYabLKpSQQdUQsyBqtWcLNo=",
    "bd-ticket-guard-iteration-version": "3",
    "x-tt-token": "0049d7ee0cebdbf364400d7c536a037d2701be02da62ed835bde9d1e9e666a9302f4ed6377e61e62f360d97ccc20dcb977e40dbadbfd9a62011d679e5d6b63e480f7c58c9ebbccb4957c5409e56784807ce4a9adbf822f0059becbaca615939dc0e85--0a490a20571ec50cf66c48efc7506b6aaf78c1d590298c8c7be58e9ec72c0727d3fadf9b12202987cfcd4c1a8288a081609f7602da6dc8a3ceeaa3184f43e8ffc5e976c4c87318f6b4d309-3.0.1",
    "bd-ticket-guard-key-sign": "bf8b72a9afe5a08cdc2876a7242ac6cbbf92c20587b871f927952479402aa735c4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d",
    "passport-sdk-version": "601581",
    "content-type": "application/json; charset=UTF-8",
    "x-ss-stub": "B9EEF39DCBC85036A1170A01BC285E62",
    "x-bd-content-encoding": "zstd",
    "x-tt-request-tag": "s=-1;p=0",
    "x-ss-dp": "1128",
    "x-tt-trace-id": "01-c2b1a91f0de2166b81955d947ddc0468-c2b1a91f0de2166b-01",
    "x-perseus": "eaeee0hsUbIkVFCyetw1sfEOfHPgqiI357gpaHBSuFUBciObdkcK1vLw2hN40vcWG7Bv5matC9R6ecfnOdsCUiwG4/mSkS8EhLFrjNNKzewAynM1US/7tQDLojohwWc7uWM0Oyjs2gFtzxeA9GfMTSSTp7YHl4dDTvM+jH4pplUlqunMhNotWmkx/1T5Rxm2qFp8GCUWHGbwYzBwfqg5rTDaOO9QmqjoUPuK+Oph0uXx2EsB75ZlziSwQNjdK148iJPjA+QL+MJ6bZQ3yMNj/Qi9dLDfCQNcAiH6mAzVPlfgkaD00Ci9L4+jo3rDPst7B1151BesJI03WMWAMS93nkBBcU3HcDvsM8yLnI5c0m388VLwDu2ER8ihFcS9kw2cwioEMEWmAm6tft4nkjrD/swmPerxX2hAuQsO/Sce6dT+euA97C4PnwB0Wi7hASKhgWWnRcQWibd+dmoyDMnDu8XUaIaAsnuXDbLhKShKxJDlbQ6DHgwqzHcYUTKqT8b1XaVfXiB8x0XEEXIw5lMS4OhKb9h4KPGAcLsRgvbESyD0O8isQWB23922If83O9+iQFMKaNFB12lYf6F/6+9KnFsMVxHE+8uaOmcandjzniBaWo6meyfUHxuYBaZ73Fe9id8LnBw8sWGcPf6ewywsRnQuQemKQiE2OiVXXP5iYTVbFBA5E52JuvJ+MaYjLbfUo8k3p5AwnG+rq//3D5lAm6tAYCsudvtef7pkNt5F8nm/64Zb83sFlwLgKYoaEkoBRB+CwKh9K3A8U/XH2im8rjZH8/6YlDalvHwdLkdfFysw3MgN3ToZKMPno7TigaRaMtnHO1ay04pGvGDXwRlMl9jHGDxHxc0iHa/Qd0KVzr+cQED/obZv69rQdtJ4/4tdrKpZlzO20oYldQj7j2ivByJx8iIIS7fAeoeMUs==",
    "x-medusa": "rDXsacCvx0PprkP4Kv/uA2kDSJe4AAANu5YWWSfP+dMVAkCx/TUgnGdRAMgbmKDY83Bk2InwJAFFqW84OuUHKT1bSV7A1OFA8I9iVkV0lNTCC5VGvDDXE7w7W2jx8w9pyX+d/rJZA904aFwZ1BhSxUTk+rcxidOFtyt3d8TzE6V/wM0EMnUJq8ZiP2FwIRCmTMz3b3FzsxL+kMaS8J8a8arW4lmZBsOCIoOZELAvGB7KDnq0/z4qxIoZtgoUn7zXsPHI7gGiyT2KTHkyqitoWea+8o4RHOe1wZM/ZoRaNC8MsuyCwta022dCjB5W/LmU71/IBJkxZZk5psIxnU2VepIeMeMNlc7oAUIxPAzvXgxd5gWD428t3pSf2BEeWmCmhbeS3Q2mG4tdbdfViSth+FddCiOgiVes5Yk262Bm//gPBP/4DgT+Ag==",
    "x-argus": "qzXsaQ==",
    "x-helios": "hHs4e8OepVwTQd/pUqhBlHaHDRCV0y8FmFP9KJBkbuefo1ve",
    "x-ladon": "zJ8Atw==",
    "x-khronos": "1777087915",
    "x-gorgon": "8404a0ea000123820ced182420bfdea141718069bc562e6c6471",
    "Cookie": "passport_csrf_token=149882ff9668a77931de368982b841de; passport_csrf_token_default=149882ff9668a77931de368982b841de; store-region=cn-bj; install_id=3352886667937482; ttreq=1$cfe3c4ff0f11a8cbf0f35e202c5ad3f30623cfaf; passport_mfa_token=CjoYqo0OrqUMx0QHG5EOUAlZUV8W8l1%2FBF41qCHq5IaFed8lM%2FiNkyTfwSIoQUkyxIUrnufvx%2B0KIfDEGkoKPAAAAAAAAAAAAABQV%2B%2BLw7yB%2BbPw8vtOKasKhfNj5xZvRgRrs9sNKBGklFL7N3L0o%2BpqEugj6rP9feQz3hCL3Y8OGPax0WwgAiIBAzXfPt8%3D; d_ticket=9455a82401a96736ceff1db5570e2e6bf5efb; multi_sids=111292672801%3A49d7ee0cebdbf364400d7c536a037d27; odin_tt=55a7fdb9104ee454064760926acd456bc636f4ee25364a69f634cb0c73bc0dd9dd9bd5ec87f504e71dbe2aef72ceb638bf916731e6a8996d77813c0cd4ae3362e4"
}

# 发送 POST 请求（你这条 curl 没有 body 数据，所以 data 留空）
response = requests.post(url, params=params, headers=headers, data=b'')

# 输出结果
print("状态码:", response.status_code)
print("响应内容:", response.text)