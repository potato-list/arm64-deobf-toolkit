import requests

cookies = {
    'passport_csrf_token': 'ac92625e7010cd593ac81302ad4b9adc',
    'passport_csrf_token_default': 'ac92625e7010cd593ac81302ad4b9adc',
    'odin_tt': '8b68d7d549ce6e1308a41ab10602706bef5d109563e1388e006e5c5710637a3c737954d242c56452f2a31cbf254696f81f8da2cc9e24d8fb12857078b6f09444a698b3768d27edec018048c0d1d0b406',
}

headers = {
    # 'cookie': 'passport_csrf_token=ac92625e7010cd593ac81302ad4b9adc; passport_csrf_token_default=ac92625e7010cd593ac81302ad4b9adc; odin_tt=8b68d7d549ce6e1308a41ab10602706bef5d109563e1388e006e5c5710637a3c737954d242c56452f2a31cbf254696f81f8da2cc9e24d8fb12857078b6f09444a698b3768d27edec018048c0d1d0b406',
    'x-bd-client-key': '1761d5aa25de90387275f8daaad103f01d8e0943e4dc34aef5a3fc72df35f5ea84609486196db2930052c33d23c14e2f7ff21463cb983c77898fe100b34a3cd8',
    'x-bd-kmsv': '1',
    'x-luna-api-version': '2023-01-04',
    'x-luna-is-background-req': '0',
    'x-luna-personal-recommend-status': '1',
    'x-luna-base-mode': '0',
    'x-luna-teen-mode': '0',
    'x-webcast-sdk-version': '4210',
    'x-luna-is-login': '1',
    'x-luna-is-android-pad': '0',
    'x-vc-bdturing-sdk-version': '4.0.5.cn',
    'sdk-version': '2',
    'x-tt-token': '002654a1a70514bd5cee250f3033127f9602d27feb6c0999d0f7ac140c0057f928b25b6bd4df4ba9b15c83364909da3b4708faa11f75b2eb7997f177eb8c4d89fb07a2eb78d456ee980accdc253abbbcd79eff62ac3881171bb2760df551aefc6dae9--0a490a2020a4fd237a468e56f10436f9437299f6c310d14953cab9f1166daeea184103c2122035b0a301ee0df5eb7547b589804d3eafb4bfbd2650cffbd7fa42a827e3f39f5018f6b4d309-3.0.1',
    'passport-sdk-version': '601397',
    'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
    'x-ss-stub': 'BF66E6328D749905AB12E50E43E6990D',
    # 'content-length': '206',
    'x-tt-trace-id': '00-48d1d80b0dab96c8ca87e8b3e4f6211e-48d1d80b0dab96c8-01',
    'com.luna.music/100192030 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion': '0936b3ee 2025-07-23 QuicVersion:40cc763c 2025-07-01)',
    # 'accept-encoding': 'gzip, deflate, br',
    # 'X-Argus': 'u4sOag==',
    # 'X-Gorgon': '0404e08c0401090a28689f5fbecb145078a9744b9e8661e83ef8',
    # 'X-Helios': 'GT2MQ3mWLvrrzGeJyUGj54jNYfZmg3ZIhQeSC/3jIj8iq8F9',
    # 'X-Khronos': '1779338171',
    # 'X-Ladon': 'damvlA==',
    # 'X-Medusa': 'vosOapbAQaDy/gMphD6gRpnmwjznvgABs5E/Bho9gZYGWCzBvOv4yx+sunqE40OhsypHXhgSyEQnSylveHBOkwr7VzO+lYDy12ySPDLxpxEm02UrxrHJDf4e6prBFWjYBiFtWPRNlTUtBrbMEGv0HDWfv2yT7H+QblxvECM+b/Y4nQ7Wa0PDdgasdkav1BdrxGIvzwzjwd8i9+JY9P8tX9WNfR+nZEcuTXxz4p4oh84GhMfq3vutuqHhpztq2TzB1nyww/wABe5P2fzK9kFtab69+Yvu8ExU3jmCM7HWJoRin760Aup+PQOP+iZwiKRGHJLTLaqXhFKnzoDqCu0r9NEfg0fum//Xz6HHh+RwoAoiymMMrzvkjoOpBYTsQp3FFqInJ/WcBNcMSGZ2n8HjR2UjI4Y3ZOmbrZw7eF8NVjTd5JivTpF3myVaWbIRevTcN0wtshfPU7TgmMS6qyBus8wZPav/zPcgy8DmlGCn0fKhfyoe0rNWz7Cy2/3GAsHCWyZ1Q9/O/8ZNDovrvmNJkqQgvXFFTdmSuRzlK9s6A/VR7yjy4CjUN1wPkBlj7PKAMbjln5kE1IEUllfFxptGmMM56AZva2Nm0Y0Majy85md+hamVhAGZLM/NNVLIRqrWdqd0/1Kf0Ssb2snNiQnk96Rhl7OmZgfCl1RLujW51y+UhKNhy4q8kAqb5Ta/FgQu384qszTxki3BSDCdR99t9ifE+SkSbiwKqTDGvaloqd6Lx77rw6jW95vg9sJJ5Sc2P3k69ce+h/KazTfYioDE+DkjhvYwnXZHnrNfpgEUvlHvM7x0qTiaaZtvd1DGc/FJFO4RQhR2NQW0zEJoG+JFCVI7XDfUTQ5Wjw0kykbBD2s4yjbhpIXf1lROTxivcjBgc55hL2hRKQqfYQKSxt945qfCiJcm3LKlS2zO4QGmZp2eMOZ6LN/CAIZXOFxl6QKF7wM7gQKpFwADb/q28muz/csUIfjOeJIYKSZVGv3Ta7JPlimvXiZA8aQDdqTq5dtwPij4KVsEoSF2tO8rbyAe8n0gV85OZg89d0o0Uo+E8qMjQbDg/Vymmg9U26elXpJd3nSKUytqNcPFeX8Bmp0Xw19ViNUS0LNb8QBk7ifq1634DtuUQzBSThYy64DztE2nc4S5rNf6tSECDteiTkuJ3ZIgrmEtj2LevaFwnpePeYz4B8AAxdhu+OhAYyElctfV/F0+P71ws8oo54/B4zOL5xNrL+qUl81CFU9x+cb/10OS9ym7D2qt5NklYmqjC///f6T//36gEEs=',
}

data = {
    'pre_item_id': '7452683763189878070',
    'pre_aweme_type': '0',
    'pre_item_playtime': '444',
    'pre_item_time': '195743',
    'pre_item_author_id': '2500735539882584',
    'last_impr_order': '6',
    'pre_item_collected': 'false',
    'play_delta': '1',
    'action_time': '1779338171',
}

response = requests.post(
    'https://aweme.snssdk.com/aweme/v1/aweme/stats/?device_platform=android&os=android&ssmix=a&_rticket=1779338171818&cdid=7a431742-7387-4d95-939f-b194226b9440&channel=tengxun_8478&aid=8478&app_name=luna&version_code=100192030&version_name=19.2.0&manifest_version_code=100192030&update_version_code=100192030&resolution=1080*2267&dpi=480&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&ac=wifi&device_model=SM-G780G&save_power=1&font_size=1.00&luna_first_launch_apk_type=normal_apk&diversion_channel_name=tengxun_8478&is_car_play=0&battery=1.00&network_speed=9481&hybrid_version_code=100192030&tz_name=Asia%2FShanghai&tz_offset=28800&luna_register_time=1779334713&diversion_category_level_two=%25E5%25BA%2594%25E7%2594%25A8%25E5%25AE%259D%25E5%2595%2586%25E5%25BA%2597&package=com.luna.music&charge=1&luna_apk_type=normal_apk&output_device_type=Phone&volume=0.00&brightness=0.44&need_personal_recommend=1&is_teen_mode=0&diversion_category_level_one=%25E4%25B8%25BB%25E6%25B5%2581%25E5%2595%2586%25E5%25BA%2597&android_device_type=default&iid=4175261854869428&device_id=3018625634565771&klink_egdi=AAKviXclSuuZ2EnDyLan95wP5ePpI19EgZcZ3gAEl4ksdIqHgAvvfaEE',
    cookies=cookies,
    headers=headers,
    data=data,
)
print(response.text)
print(response)

