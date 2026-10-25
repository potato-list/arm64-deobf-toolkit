import hashlib
import urllib.parse
import requests
import zstandard as zstd

# 1. 目标 URL
url = "https://api5-core-zjg.amemv.com/aweme/v1/comment/publish/"

# 2. URL 查询参数 (Query Parameters)
params = {
    "need_shark_async": "1",
    "common_flags": '{"api_ab":"0","hashtag":"[{\\"name\\":\\"听泉鉴宝\\",\\"id\\":1778927249918989},{\\"name\\":\\"菊长\\",\\"id\\":1618828846440461}]","item_author_nickname":"派达心","local_life_video":"1","need_preload_report":"1","video_labels_v2_tag1":"文化","video_labels_v2_tag2":"古董收藏","video_type":"life_poi_video"}',
    "klink_egdi": "AAKKCLF0gv3nsH8qRJHAJR1ld2MQMSd_t1g6b1-Fa0c7UvOL_9neZSPn",
    "iid": "2838290851722867",
    "device_id": "2825063062062503",
    "ac": "wifi",
    "channel": "huawei_1128_64",
    "aid": "1128",
    "app_name": "aweme",
    "version_code": "400100",
    "version_name": "40.1.0",
    "device_platform": "android",
    "os": "android",
    "ssmix": "a",
    "device_type": "SM-G780G",
    "device_brand": "samsung",
    "language": "zh",
    "os_api": "33",
    "os_version": "13",
    "manifest_version_code": "400101",
    "resolution": "1080*2267",
    "dpi": "480",
    "update_version_code": "40109900",
    "_rticket": "1788503018089",
    "package": "com.ss.android.ugc.aweme",
    "first_launch_timestamp": "1788502766",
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
    "ts": "1788503017",
    "cdid": "c4f51a0e-ab3e-4df6-baf9-478ee0494eff",
}

# 3. 构造请求体表单 (在此修改评论内容)
form_dict = {
    "aweme_id": "7430845653460307219",
    "text": "东方树叶真好喝",  # 👈 在这里直接修改你的评论内容
    "text_extra": "[]",
    "is_self_see": "0",
    "sticker_type": "0",
    "origin_package_id": "0",
    "sticker_source": "0",
    "sticker_width": "0",
    "sticker_height": "0",
    "channel_id": "23",
    "city": "440300",
    "action_type": "0",
    "publish_scene": "comment_list",
    "need_risk_check": "1",
    "is_commerce": "0",
    "from_search_keyword": "92314181416",
    "time_from_input_to_send": "1326",
    "time_from_video_to_cmt": "0",
    "image_gps_list": "[]",
    "enter_from": "general_search",
    "click_comment_time": "10105",
    "click_comment_pct": "0.21417974",
    "video_offset_time": "10105",
    "video_offset_pct": "0.21417974",
    "unique_key": "17885030180355ec7b413-8298-48cb-a40d-490ed53e7a53",
    "service_id": "0",
    "group_id": "0",
    "comment_scene": "0",
    "current_comment_count": "31",
    "highlight_type": "0",
    "item_token": "MS4wLjAAAAAAeTcoKdBxgUFZwJFEdnAXD0ESdxHrcVg5nK7iVL7_PSqIp00ZSf-_m09XFs-OgXJEqAX8o39IAU1i1rXJWaUkueNaNG_oDBvLp5ZfC0cj5dt-xvxb4NxGpuiVrBkvt6L0Y4FW2WjW-gZA79VrOuWyZ43dZpZ0mjaNqrs-DfcQCpR9qe4RhsZvKabIWKQUB4Cq3-rF9CBiFRaK3JvmPj7z87NxlzDyXT3fkbe_Y2j4ZSCEGUFx-uB4PhGr8S4StImofJ95wigyM-KzPG6mimThjA",
    "no_need_user_info": "1",
    "paste_edit_method": "non_paste",
    "one_level_comment_rank": "-1",
    "common_shark_param": '{"homepage_user_id":"","search_keyword":"92314181416"}',
}

# 4. 表单编码 -> zstd 压缩 -> 重新计算 Body 校验和
form_encoded = urllib.parse.urlencode(form_dict).encode("utf-8")
cctx = zstd.ZstdCompressor()
post_data = cctx.compress(form_encoded)

# 计算请求体的 MD5，更新 x-ss-stub
body_md5 = hashlib.md5(post_data).hexdigest().upper()

# 5. 请求头 (Headers)
headers = {
    "host": "api5-core-zjg.amemv.com",
    "x-tt-dt": "AAA53FYDTDO64WHKRAG2UCCRW4WTCIUZ2OBTWQYCDFKDR2J2IFKLTBU4QUS5ETLT3EMF25MB2J5XVS6OUHYTJZC5ZY42FE6FM6THVMDVJHFRPFTZA4OG4PVPEWNPLREH4KK457KVBT4GQ3MG3J63JJQ",
    "activity_now_client": "1788503018355",
    "x-ss-req-ticket": "1788503018091",
    "x-bd-kmsv": "1",
    "bd-ticket-guard-display-os-version": "TP1A.220624.014.G780GXXSFEYC1",
    "bd-ticket-guard-version": "3",
    "bd-ticket-guard-ree-public-key": "BNyMTA3wzgC2D/Yo0Fa4UDvrtG6bsnYtC+z3scfZmOILhkLGvHGGCfpxkcOat0+FShAmkuutlkkoPg5gffmoQZ8=",
    "x-tt-passport-mfa-token": "CjaefTvhH9aBiCXW6f+1pmQCa3Mh9ZqZEvcTXXO9q1gZsBGpPLqtyfIsNr2Ipj6Oxz47gDbesyUaSgo8AAAAAAAAAAAAAFDc/NPkO6HKOnuqPJHHQVh9a0ddkMkdtENUs+TjYJuJ0C6ST0Y/6q2U+QQoDoDAFS+TEO+smw4Y9rHRbCACIgEDj7szYw==",
    "x-tt-token-supplement": "028b61032a3a4088e1f5f24a26cbba293e2c9cdaa599594e57f6f2270f8be517cc25d398bc1332036433330b42e6354ee30fa5c5d8efc7bcaada87b3f2e584766c4",
    "passport-sdk-settings": "device_transfer_s_0,device_transfer_ab_0",
    "token-tlb-tag": "sttt|3|Kf90zPl3AtktpT7KWefpRv_________vSLRQu0hdZlGyNL-Alfuf5-5_iS8jbjK69EtuZVWGFEo=",
    "bd-ticket-guard-client-data": "eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc4ODUwMzAxOCwidHNfc2lnbiI6InRzLjEuYmMzNDNkYzc1M2U3MmUzZjkzMTg3NWQ4YzJlYWZiOTUzYjNjNTc2ZjE1ZmY3MDFmZWYzYmUyODEwOWM1MDliZWM0ZmJlODdkMjMxOWNmMDUzMTg2MjRjZWRhMTQ5MTFjYTQwNmRlZGJlYmVkZGIyZTMwZmNlOGQ0ZmEwMjU3NWQiLCJ0c19zaWduX3JlZSI6InRzLjEuZTllODFiNTIxMzQ0ODI4ZmJkMjM4ODVhMDRkM2M5ZDQ4OWNkMmM0Mzk0Y2RiM2IwMjhmMzkzOGE2YWEyNWEwZmM0ZmJlODdkMjMxOWNmMDUzMTg2MjRjZWRhMTQ5MTFjYTQwNmRlZGJlYmVkZGIyZTMwZmNlOGQ0ZmEwMjU3NWQiLCJyZXFfc2lnbiI6Ik1FUUNJRm44a2F2aEI1b1pHa0xoMG5UeWhjOG5sN3lpd0d6RmNBU3hwRlA0YW1uR0FpQkpEK05uZFViTTBkbTZNYnZCTytobTM5ajByV3VoM2xmcE16WG1ndkducXc9PSIsInJlcV9zaWduX3JlZSI6IkM4Y1VmQWV6ejFzODZnV2VjWG40WDlTWS9wOHJEME5HaHJOREE1QTl5elk9IiwicmVlX29wdF9hYl9ncm91cCI6ImFuZHJvaWRfZGVmYXVsdCJ9",
    "sdk-version": "2",
    "session-tlb-tag": "sttt|4|DSMgrH28QsHmPUqNT5cVLP________--CG-K85mma-nSvqiKEf4NHvm16F6uhvSsFFX3CNU8fIE=",
    "bd-ticket-guard-iteration-version": "3",
    "bd-ticket-guard-static-sign": "MEQCIHL/09QRMnppFtT3vZpajjLW2ImCFZ9xze+BG5AOcT0aAiAPWiOae8rmr9/R8VTzMrmQXfubhUZAcc24zpKUzwN3nQ==",
    "bd-ticket-guard-static-ts-sign": "ts.1.bc343dc753e72e3f931875d8c2eafb953b3c576f15ff701fef3be28109c509bec4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d",
    "bd-ticket-guard-client-cert": "LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCk1JSUNEakNDQWJPZ0F3SUJBZ0lVQ1F3VHRod3Y4Q1BPeXE2bEdOSUowWkxGeHZrd0NnWUlLb1pJemowRUF3SXcKTVRFTE1Ba0dBMVVFQmhNQ1EwNHhJakFnQmdOVkJBTU1HWFJwWTJ0bGRGOW5kV0Z5WkY5allWOWxZMlJ6WVY4eQpOVFl3SGhjTk1qWXdPVEEwTURZeE9UVTNXaGNOTXpZd09UQTBNVFF4T1RVM1dqQTdNUWt3QndZRFZRUUdFd0F4CkNUQUhCZ05WQkFvVEFERUpNQWNHQTFVRUN4TUFNUmd3RmdZRFZRUURFdzlpWkMxMGFXTnJaWFF0WjNWaGNtUXcKV1RBVEJnY3Foa2pPUFFJQkJnZ3Foa2pPUFFNQkJ3TkNBQVErdFNuTGtONFJjM3hmQjl3ejQ4Z2xmS21pOEhvMwoxdyt0Q2NYZHJmS0xqOUtKd0w5aDRQMEdFVDVjUUFhaTBMT21HNHRJdkV6L0FsQk1DY2VEOXI1bW80R2VNSUdiCk1BNEdBMVVkRHdFQi93UUVBd0lGb0RBeEJnTlZIU1VFS2pBb0JnZ3JCZ0VGQlFjREFRWUlLd1lCQlFVSEF3SUcKQ0NzR0FRVUZCd01EQmdnckJnRUZCUWNEQkRBcEJnTlZIUTRFSWdRZzBVTTgxZmhuWlR4dUxjd1JQT2V6U0lJYQpUY0hNd2ZKeU5TK0hZMUhNclJjd0t3WURWUjBqQkNRd0lvQWdNcVZuNm81a1NCS056RTVOUUh0ekZKdEhiVk42CnBOR0ExM21VbDNzaVI0TXdDZ1lJS29aSXpqMEVBd0lEU1FBd1JnSWhBSmMyWSthTW1aV0Z3VG1PVHIwSEpOK0gKSnZrT2FuRmVMTmsxVXBBUVYzbnBBaUVBZ2daUng4K1dLRzk0NTdZTk1VeFd2TVd0c0JVbkNzUVFGcjM0TTBXMAp1VTA9Ci0tLS0tRU5EIENFUlRJRklDQVRFLS0tLS0K",
    "x-tt-token": "000d2320ac7dbc42c1e63d4a8d4f97152c01b0c8f3a03edaf91fbc2f287aee5da4004efc900187f08fc919743e711a369d5a36fb392ce61023869f6aba0ca856ed8b7101ced18275b699cd8393722c8f9e96839c96af90b1473cd5b9ab137cef366e8efe6c8b02a4332d9c316af847ce3e2d1ac1cd9fb9aa9f8b65531255810fbb03c--0a490a2077f743ca0ff17649dd94586dc676abf5601078c6011d96b6e3662b8ef20da458122072e2651a2a9efda7e60dc32355b8c5c6730a76544402c64f9a472875665d796518f6b4d309-3.0.4",
    "bd-ticket-guard-key-sign": "7e0489bc77815efff79f02e88ee3fa985ef88c74f8f60507bea6c2872c8b585ac4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d",
    "bd-ticket-guard-sec-ts": "#Mc2r2f0qmtwEMkvxfhX0PvyOeaQ1pOLQOsb+mVD5s/BvPP7auFPzfaWczL8q",
    "passport-sdk-version": "60653",
    "x-vc-bdturing-sdk-version": "4.2.0.cn",
    "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
    "x-ss-stub": body_md5,  # 👈 自动随内容动态更新 Body MD5
    "x-bd-content-encoding": "zstd",
    "x-tt-store-region": "cn-hb",
    "x-tt-store-region-src": "uid",
    "x-tt-request-tag": "n=1;s=1;p=0",
    "x-ss-dp": "1128",
    "x-tt-trace-id": "00-6b164c220da0961404845a7463210468-6b164c220da09614-01",
    "user-agent": "com.ss.android.ugc.aweme/400101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:e6bfb5f9 2026-08-07 QuicVersion:92fba84e 2026-08-05)",
    "accept-encoding": "gzip, deflate, br",
    "x-argus": "6mOaag==",
    "x-gorgon": "840400b80000dbc3b819ae5c52d0a67a079686deb8e9b2ff150f",
    "x-helios": "h9PrB+cQlCn3w+1UBMlHrRWYdvC5ke7BmkAMI0vVCPtXRdF2",
    "x-khronos": "1788503018",
    "x-ladon": "fZlx0Q==",
    "x-medusa": "72Oaasco1aCjFpcp1dY0RsgOVjyOWAABnzVnizYYgZUDWEQVKxeJBe/i8MApwLpyb1Rrlgjk4riLA4XbFx0nlGH6JxjpPCCFmSLMZmNaNxBEjJp98HRlUB1bdytnLz1Duu0WGG10sBBuuGU/bBeTFGiM1OiIjfCGGqcUW3IrFUdwlSEulfaDtG0k4yiCuxK1zHMciY9fXpA3fi1OwmllHG7aTjstWtoXdXq4YtBEf3UMAuntsQuI8TMUt6svijPjiDLCkmutTPTeDoONDBpChRakPWShzYnun7YTCeu3j1LRjFcQ6A9er/T+xsnf9F6vhRE1a4co4IHf1+upsJdBoJP3nUFkje7IvbRh9oTI4UHrfWGV3HA3dXXjE0SrXWpmaRTK5WxUTsBIQVHvv/hlMijdDP5RO1ZfaQXzOxBEkuCnv3WD5cd0anXPUHslmfCdgKLCMNIdgPPidf71SbIZ76uz8yKDcMjb0pOJO70q+S3obJILJ/G4aBc1LEXPDnJVSBB/JW+mx3Y9HB2/MtqOuMdrlqEm8j0fo6MNGRR3Rz5YjrI1Gn4pEA2e5J3/CX3CQkyVw+oWn7oCY5VLx7GMdrE1/UgAC0Qh7KAKa3BbFbj6ZA4zLgzbiO2ows2t8lh2554V/Sdawz8bOGTQl41M366tQ6AvbT/nFkmVhFlAGmiK+ArWHGaTlGMNpbolGn55IoWl6znoFyPQAIsXwUuaOA6QKi1a18/khz7Zd2DWwaAwtP4ZzxU2LN7K8R4fIhd7tEXRUk/otXVjMNfrgbt86c/OwLaw4JaAMlx7lC5A1pEXeUK4ULTyDIz9iKxAqhog1Vvs+CHRDkpAIZSpeZ1dL07CH6owWubyEEJ56+as0un1crKwT4CTz1QXnx87BmqCtjEZ2gRQAzyrrUFwE27jRG25uFe1OB7YJ3G/3wYlnNEfl4hFrtrST8bf1vwxbfq1LyrG8VgIrnATCKadcfyyzcSdYGWQtvPFFZtPrFi2I8uXLlSIeleJZqa3hRTXQo3Zj86Wjb9KiE2GJ1jGK0Lv+gqcHDPQzVc/17gGzDkpAHKv1AyAoUIKPt2bjMzHLFtDWCgPh4HpXShfrb0ODzUZQw+iNOjpmyyF6O88V4trgfKbwzVVDTlv0R8IaG4Ij7Wi3L9nf/jCtxKuKQEziy9Dwjni/RAPqZfBw5jQfV7jkwXdjkHxBChTSF+4ZUv9vhPZiQW6NtqNRAftrmeY2Vb//H/h//x/4XBt",
}

# 6. Cookies
cookies = {
    "install_id": "2838290851722867",
    "ttreq": "1$47a0b073ac09ab8209462cf23880862e9f1d564b",
    "passport_csrf_token": "6b09c6a6f6d16b91243337f8fe03b44c",
    "passport_csrf_token_default": "6b09c6a6f6d16b91243337f8fe03b44c",
    "passport_mfa_token": "CjaefTvhH9aBiCXW6f+1pmQCa3Mh9ZqZEvcTXXO9q1gZsBGpPLqtyfIsNr2Ipj6Oxz47gDbesyUaSgo8AAAAAAAAAAAAAFDc/NPkO6HKOnuqPJHHQVh9a0ddkMkdtENUs+TjYJuJ0C6ST0Y/6q2U+QQoDoDAFS+TEO+smw4Y9rHRbCACIgEDj7szYw==",
    "d_ticket": "29de18a7106a3993eeca228864480b3c08c87",
    "multi_sids": "664563206062128:0d2320ac7dbc42c1e63d4a8d4f97152c",
    "odin_tt": "164452eacad4db53f39f43df891086f84d6da3eded13d37e2138a823b6bfdc58af02a05b2fce65f18ff2998cf440f76fce6867874574cddbe89f23cca305886d7e91d9f0e35cd9d624faa3fb3d926598",
    "passport_assist_user": "Ck_Q4k6R22xqDtyfRAaiEjfeOdnKiR9tDWgKg3NKPCPRF7ItSnkr6KmHVZO-fKyl0_mB3ccTd6Sovv3YLLUYHR6QzC47eHcM2NhvAc_CQ2wSGkoKPAAAAAAAAAAAAABQ3P0xLffN74HU1ZQmiKgccHD9Wp97jNOKLavI8dCH0EzTZn9gKlZmysQxMu6QJVS6qRDsrJsOGImv1lQgASIBA578u94=",
    "n_mh": "9-mIeuD4wZnlYrrOvfzG3MuT6aQmCUtmr8FxV8Kl8xY",
    "sid_guard": "0d2320ac7dbc42c1e63d4a8d4f97152c|1788502982|5184000|Tue, 03-Nov-2026 06:23:02 GMT",
    "uid_tt": "964f05cafa2cbd430df23855035fe8b7",
    "uid_tt_ss": "964f05cafa2cbd430df23855035fe8b7",
    "sid_tt": "0d2320ac7dbc42c1e63d4a8d4f97152c",
    "sessionid": "0d2320ac7dbc42c1e63d4a8d4f97152c",
    "sessionid_ss": "0d2320ac7dbc42c1e63d4a8d4f97152c",
    "session_tlb_tag": "sttt|4|DSMgrH28QsHmPUqNT5cVLP________--CG-K85mma-nSvqiKEf4NHvm16F6uhvSsFFX3CNU8fIE=",
    "is_staff_user": "false",
    "has_biz_token": "false",
    "store-region": "cn-hb",
    "store-region-src": "uid",
    "ticket_guard_has_set_public_key": "1",
}

# 7. 发起请求
response = requests.post(url, params=params, headers=headers, cookies=cookies, data=post_data)

print(f"Status Code: {response.status_code}")
print(response.text)