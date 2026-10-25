from curl_cffi import requests
while True:
    headers = {
        "User-Agent": "com.ss.android.ugc.aweme/370101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:6f1e308d 2025-12-08 QuicVersion:21ac1950 2025-11-18)",
        "Content-Type": "application/octet-stream",
        "x-tt-dt": "AAASGLQQG7MLEU346E5J7ZODGNBMVNTX5TUG4OFEU4YOQOIIDBFT2SLLXMDTXB4TCGR2N2K6NV6Y5NUET4GU2SZ2BMORWMCLVWJWQPXIL5DZHR2XQS3CQKY74ABC3BZQUFMK37GXWMEXYTF3TL3BGFY",
        "activity_now_client": "1766127418115",
        "x-ss-req-ticket": "1766127417658",
        "sdk-version": "2",
        "passport-sdk-version": "601431",
        "x-vc-bdturing-sdk-version": "4.1.1.cn",
        "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
        "x-ss-stub": "F2DB6D2755EA5E4D942AC720EA8657A4",
        "x-bd-content-encoding": "zstd",
        "x-tt-store-region": "cn-gd",
        "x-tt-store-region-src": "did",
        "x-tt-request-tag": "s=-1;p=0",
        "x-ss-dp": "1128",
        "x-tt-trace-id": "01-3565badb0da0961404845a7d865d0468-3565badb0da09614-00",
        "x-perseus": "LpLLLW4DJSAjDLjSVc1tfp6c/LYrVNB+35vijhAL725x9faCf2AEwP1+iid+CBiVkLT84mY32GncsnI2WWhtTaVtbXnD9nCydESikrYyrxjr1IKNz3G3XMFBruNfIolbtb0Squdn2S9hTjXKblmEuzJeSAkp5zxsVJ3F4TUOWifXXwMGUzbuBYLOey997Mprn3SGd7jv5XvIAc8mIS8aZLszOqLEb28XBXa+d0XTDwOM8HJJVhyW+zgQl3bXpaCiXbRGMbEhEKRHRMDeVxtP6sO22YrTXL02Uj0FwuYyTQhOSZgEUEE6D5+WUEnea2GXrVkWqrnkb+Kbkfgtn60VhOPhJpPXm4HrfDFgCEJjyjXtcPWuydw9D7cpjkssefZ2TPVAmU1qnrNMKapKHy8MqvMyzllGDLnofBeR/iOxU9czkmI07pQYkW+pwUiIPVEcYY8c3eDMTENvYlV5k5h941mXJlW+2ZX6u9V8ZTNIcrOggLHCa+fgKmgf2cXVUkhyAqMdHqBEFnqHxx4n4RQV8k1MRfDomMPpDHaXxRht9YDxYTsFshX1CY4Eo9WU3uSgqi0QNdIOXDOt1Wyps0eejkF7rAn3UWUuBhYDv/fnXybYkXG3TwYvpLgzhQbCIkqR5vd613GvRfODfr65NgdKXhgDpovSE4WOcB6GV3a5G2Om8KvI2zKW8fmaCvE58eY66gYiJlVvfOKkAyc3sH/JWakOhbUDi0lbKvSeDtwREA7sORneV2Bgbf8QpA7U7D0bkziJ/oBvU19NqvYHjruQ9HOgn4RDVFtdMGW40g6xbFyOgqskkdjqJ1QhDzgj2Qji5NMlW+XxPuVgfSl3IxW3roGmLbAGaN2SMXRhlnhk+6ypKzUGu+PPcymdKh3TF0lPmN6oM/R91Bi0JE9vbmFW",
        "x-medusa": "PvdEaVJtb0N7bOv4uD1GA/vB4JcRNQANEJEvqZulqA80bijzdjV297VqAPANmFwlylk9u8uDqeBTEdqQ5CXJqzOJscUEubhrLcqqq4S9AZjrrRZ3YMQhNheQOdwZ/Gy+IjYxLl70viU4YGsOnyXIyuPqU8r3Loz9X6Hyk90zPFsIzXbKCHDRnc+u7hEwLaS9ihIR7ACjls2vNJkWTvEW8DAuaCPZokpv2pyOEYuih+HqXu6+vYWVnS2kbrHyB7M3qrD/vWC/MjklkOZlPZaSEpTgSShI/bd2cZh9deE0J8NJbKYo26Y1zA8BBhMYxn81lzmA3iDGzOkrONbEbS4nNZgeukFJ+8r6/xH/+v8Q/6BL",
        "x-argus": "OfdEaQ==",
        "x-helios": "n5CvcfMVhAZ4VWIiQqwG9LBMCI2pPNcjw3L3nAbSpDxAuIYF",
        "x-ladon": "MBW6pA==",
        "x-khronos": "1766127417",
        "x-gorgon": "8404a0a60001824edc6d60ebabec00751111b8dbc2096f5c6386"
    }
    cookies = {
        "store-region": "cn-gd",
        "store-region-src": "did",
        "install_id": "3757461715105706",
        "ttreq": "1$cb07e31fec605716ae659a766a2bf5123367844b",
        "passport_csrf_token": "be4828bb7b2cf49a4e2b44fa7fc722ba",
        "passport_csrf_token_default": "be4828bb7b2cf49a4e2b44fa7fc722ba",
        "odin_tt": "75ba9f13e7df147e140ad91b247d2fcad5bfb9c5fee80f6646addc635e33e9282875a12ce63eff7b63a7c969c4bc19d9be6bde9057cedc740aa27632d73de89b5f1d8445857ff3e33aa705831906b941"
    }
    url = "https://api.pinduoduo.com/api/alexa/homepage/hub?small_screen=0&page_id=index.html?dy_sub_page=home&install_token=e7d181a0-4781-40d9-9a25-0da0a730bd49&yellow_noodle=0&client_time=1768197889126&list_id=86402458&top_opt_version=2&scale=3.0&support_formats=1&nuz_version=2&req_action_type=0&engine_version=2.0&pdduid="
    params = {
        "aweme_id": "7583722490602999097",
        "cursor": "0",
        "count": "20",
        "insert_ids": "",
        "address_book_access": "2",
        "gps_access": "1",
        "forward_page_type": "1",
        "channel_id": "0",
        "city": "440300",
        "hotsoon_filtered_count": "0",
        "hotsoon_has_more": "0",
        "follower_count": "0",
        "is_familiar": "0",
        "page_source": "0",
        "is_fold_list": "false",
        "user_avatar_shrink": "96_96",
        "aweme_author": "MS4wLjABAAAAm3Wd33lMGlATO1DzfbPRlhVVxLW6nGDV0BJddeg93pY",
        "item_type": "0",
        "comment_aggregation": "0",
        "top_query_word": "风行牛奶",
        "is_preload": "0",
        "use_url_optimize": "0",
        "current_l1_comment_count": "0",
        "need_chunk": "1",
        "service_id": "0",
        "group_id": "0",
        "comment_scene": "0",
        "hotspot_id": "",
        "ad_info": "{\"ad_id\":1851659594030292,\"advertiser_id\":1845670255796359,\"click_id\":\"EJCgkq2sgqUDGIihgIKUrMIBIKeLoYKUrIIFMAw4wbgCQiIyMDI1MTIxOTE0NDkwMzUzRTQwMUVCNEE3MTkzMjlGNzJDSMG4ApABAA\",\"creative_id\":1851658206482448,\"external_action\":0,\"first_industry_id\":1903,\"is_promotion_ad\":1,\"orit\":40001,\"os\":\"android\",\"req_id\":\"2025121914490353E401EB4A719329F72C\",\"rit\":40001,\"second_industry_id\":190303,\"system_origin\":19,\"third_industry_id\":19030302}",
        "comment_count": "388",
        "medium_shrink": "260_349",
        "use_light_optimize": "0",
        "friend_interaction": "0",
        "is_24_story": "0",
        "is_25_story": "0",
        "aweme_type": "0",
        "is_need_reply_list_exposure": "0",
        "iid": "3757461715105706",
        "device_id": "2825063062062503",
        "ac": "wifi",
        "channel": "vivo_1128_64",
        "aid": "1128",
        "app_name": "aweme",
        "version_code": "370100",
        "version_name": "37.1.0",
        "device_platform": "android",
        "os": "android",
        "ssmix": "a",
        "device_type": "SM-G780G",
        "device_brand": "samsung",
        "language": "zh",
        "os_api": "33",
        "os_version": "13",
        "manifest_version_code": "370101",
        "resolution": "1080*2267",
        "dpi": "480",
        "update_version_code": "37109900",
        "_rticket": "1766127417657",
        "package": "com.ss.android.ugc.aweme",
        "first_launch_timestamp": "1766042724",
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
        "ts": "1766127417",
        "cdid": "b22309c7-c18d-48a0-b8a3-f548faa0f053"
    }
    # data = '@C:\\Users\\Acer\\AppData\\Roaming\\Reqable\\tmp\\c6988d7f-7e33-436b-be80-01526fe82a58'.encode('unicode_escape')
    response = requests.get(url, headers=headers, cookies=cookies)

    print(response.text)
    print(response)













































