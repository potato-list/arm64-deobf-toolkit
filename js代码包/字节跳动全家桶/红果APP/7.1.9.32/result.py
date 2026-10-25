import requests

cookies = {
    # 'store-region': 'cn-gd',
    # 'store-region-src': 'did',
    # 'install_id': '428125154465804',
    # 'ttreq': '1$82d079d320d828b82adbbebe59b2a15013e7426a',
    # 'passport_csrf_token': '0b9b2049c18e4b10d822a52ddb883e39',
    # 'passport_csrf_token_default': '0b9b2049c18e4b10d822a52ddb883e39',
    # 'odin_tt': 'cb9e659173571137698e47635b9813f71207a5f26ef5265ba8426d39491f50443c1ee0dbb93669c6b72f18e0502031eee51113b80ebbcac57cf6be0e3e48a942d42865e0db68fd1404dc29a2209bc6c8',
    'store-region': 'cn-gd',
    'store-region-src': 'did',
    'install_id': '428125154465804',
    'ttreq': '1$82d079d320d828b82adbbebe59b2a15013e7426a',
    'passport_csrf_token': '0b9b2049c18e4b10d822a52ddb883e39',
    'passport_csrf_token_default': '0b9b2049c18e4b10d822a52ddb883e39',
    'odin_tt': 'cb9e659173571137698e47635b9813f71207a5f26ef5265ba8426d39491f50443c1ee0dbb93669c6b72f18e0502031eee51113b80ebbcac57cf6be0e3e48a942d42865e0db68fd1404dc29a2209bc6c8',
}

headers = {
    # 'cookie': 'store-region=cn-gd; store-region-src=did; install_id=428125154465804; ttreq=1$82d079d320d828b82adbbebe59b2a15013e7426a; passport_csrf_token=0b9b2049c18e4b10d822a52ddb883e39; passport_csrf_token_default=0b9b2049c18e4b10d822a52ddb883e39; odin_tt=cb9e659173571137698e47635b9813f71207a5f26ef5265ba8426d39491f50443c1ee0dbb93669c6b72f18e0502031eee51113b80ebbcac57cf6be0e3e48a942d42865e0db68fd1404dc29a2209bc6c8; store-region=cn-gd; store-region-src=did; install_id=428125154465804; ttreq=1$82d079d320d828b82adbbebe59b2a15013e7426a; passport_csrf_token=0b9b2049c18e4b10d822a52ddb883e39; passport_csrf_token_default=0b9b2049c18e4b10d822a52ddb883e39; odin_tt=cb9e659173571137698e47635b9813f71207a5f26ef5265ba8426d39491f50443c1ee0dbb93669c6b72f18e0502031eee51113b80ebbcac57cf6be0e3e48a942d42865e0db68fd1404dc29a2209bc6c8',
    'accept': 'application/json; charset=utf-8,application/x-protobuf, application/json; charset=utf-8,application/x-protobuf',
    # 'x-xs-from-web': '0',
    'x-xs-from-web': '0',
    # 'x-ss-req-ticket': '1779441534376',
    'x-ss-req-ticket': '1779441534376',
    # 'x-reading-request': '1779441534376-1567967038',
    'x-reading-request': '1779441534376-1567967038',
    # 'x-vc-bdturing-sdk-version': '4.0.3.cn',
    'x-vc-bdturing-sdk-version': '4.0.3.cn',
    # 's-trace-span-id': '5447256754260349029',
    's-trace-span-id': '5447256754260349029',
    # 'authorization': 'Bearer',
    'authorization': 'Bearer',
    'lc': '101',
    # 'lc': '101',
    # 'sdk-version': '2',
    'sdk-version': '2',
    # 'passport-sdk-version': '5051452',
    'passport-sdk-version': '5051452',
    # 'x-tt-store-region': 'cn-gd',
    'x-tt-store-region': 'cn-gd',
    # 'x-tt-store-region-src': 'did',
    'x-tt-store-region-src': 'did',
    # 'x-ss-dp': '8662',
    'x-ss-dp': '8662',
    # 'x-tt-trace-id': '00-4efb074d0d9f96c334c36eaeeeb521d6-4efb074d0d9f96c3-01',
    'x-tt-trace-id': '00-4efb074d0d9f96c334c36eaeeeb521d6-4efb074d0d9f96c3-01',
    'com.phoenix.read/71932 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion': '04657795 2026-01-23 QuicVersion:c67e9834 2025-09-08)',
    # 'com.phoenix.read/71932 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion': '04657795 2026-01-23 QuicVersion:c67e9834 2025-09-08)',
    # 'accept-encoding': 'gzip, deflate, br, gzip, deflate, br',
    'X-Argus': 'fh8Qag==',
    'X-Gorgon': '8404c02a0001128e1d949015d249eff2f0e77b7e18d23e7869a4',
    'X-Helios': 'Vz7LKCvvIvHfXSGAq8JbSzZU5whMvw4MnwPV1kXKTLqCK51d',
    'X-Khronos': '1779441534',
    'X-Ladon': 'fgeoYw==',
    'X-Medusa': 'ex8QalNUX6A3ah0pQaq+Rlxy3DydDwABdsr3TZ4Mge4FGMICn+2iTjb1NbCJVKaonSS8xlnaW8PfX7Iaqi48eUz+YYRPSbrAcssbzEWJjXr0zHu3qRwOzspMLE9Yj2WR3CpA7Be7a/tUFz6xrLJPRi2XTfDdrYKmmssE/+x8cmIYNiIkqsob4NpVkpXDvl5ggr/FeNn//eq+yNi1TQk/PDb1FYUDFkKv0nix4DAvqIKdzM6zodSvFiah1ebSPOdrqSVDzB4QaLxLQKHbCNRqz/BtcuXe/xQcNS4RV/MEIBMB7xYzpE/4XC7WV7s+IMuS8JvUBpWZnuvQA+yFd/Uw1IQkhh6b4gspzensWxspgp65QxCOAvRAiW6yRbhKuohF6OfsJKIVM1T0fIQ8mUEEeqrzDkP7JFzOyT/rHyT6SeAPh2hgtipIfOX+FWbaUDJc6VOtcY10ciKgzjaefydoQsJLXxXHFpgUFcyYb1v8EnEtM+Ac0QeVqx4ZQDGo6dFtBc2oyVbkvp7aaWJG3a1AWE28xO87E6/pejiF5X+6JgsP/qST9/1yh5XIPuTMdoGDOXHVyDM2SORJKvYigOnTthtg2VuEl94eH/cLiJlvJqbNXfSXrYZUcUTYSRz9A+kHGKgW4or6PFdNjvJ10UqXg74phKr3kgdUqeqqw70PLJ0+JEM777tEmCtsq3MyqwbkpFzHD9yF0ttlU/Grp7K51jaBufXoGBWQek6E+8081rbigi3yR28zZhL6yuK8ArlHzSwkB82YTlcOE4eIF1sEHdnzxctAqHvnaufoRVKIiZifoQdhw7dMpXc7/9CBgZ8ZGWwraTuHONaCMytVLzIp4iGKJE9KJ2QzfqJwyzX2ZTS7/NF6fls7LVcVxMZ6o+XTFPAFWLS+2TcM2bASvo20PVAAcmX/hZWv84dpe3TJACPkDrRKVKctoQnrCMR0h3jgycB8efJ/3ht/WPPa7zxjqYijM/Bk07UMvksW9KtRXuH5XUOvIP8toSPDaud2456nmAWyfdQBJZad4GlPCIamfL6I8B92wGSpVRdtbGGk3PIR5CL9Ox/8Vd5wumjsCro9hadzhQDoj/sTz5+01GB2JZSlD3JPMemGFpnu3Na4vutNZc2pppPkWZ396HDKvACyN0o7UpRJMsSQjSdDhODEY0ltM0NMhXAt/mlixUJkxlR7MiV7b1S7+6c52KjSkv//t5L//rcJZA==',
}

response = requests.get(
    'https://api5-normal-sinfonlinea.fqnovel.com/reading/bookapi/search/tab/v?bookshelf_search_plan=4&live_room_id=0&user_is_login=0&bookstore_tab=16&last_book_id=7640331168386124862&last_search_page_query=%E7%BF%BB%E8%BA%AB&clicked_content=page_search_button&report_info&use_lynx=false&tab_type=11&last_book_consume_time=0&product_id=0&line_words_num=0&tab_name=feed&last_consume_interval=51649&pad_column_cover=0&last_chapter_id=7640332986080054296&only_feed=false&offset=0&from_rs=false&only_large_card=false&query=%E7%BF%BB%E8%BA%AB&count=0&search_source=1&search_source_id=clks%23%23%23&use_correct=false&last_search_page_interval=12044&seed_product_id=0&from_half_screen=false&is_first_enter_search=false&klink_egdi=AAJsMZBH_zOL7L32hMUekSVK0f7DqZK_hpkSBtuHVvG9fnERfWf_uEQ4&iid=428125154465804&device_id=2807517902812906&ac=wifi&channel=huawei_8662_64&aid=8662&app_name=novelread&version_code=71932&version_name=7.1.9.32&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=71932&resolution=1080*2267&dpi=480&update_version_code=71932&_rticket=1779441534372&normal_session_cnt_in_day=17&gender=2&cold_start_session_cnt_in_day=2&host_abi=arm64-v8a&dragon_device_type=phone&sys_mini_window=0&pv_player=71932&app_mini_window=0&normal_session_id=208c5e61-5601-43ac-9c26-d31f37bc9cc6%231&compliance_status=0&har_status=0&cold_start_session_id=678971a8-7671-48c4-9a7b-39da20b3f94c&cold_start_session_cnt_in_life=8&charging=1&normal_session_cnt_in_life=567&is_power_save_mode=1&app_dark_mode=0&screen_brightness=112&battery_pct=100&down_speed=55852&sys_dark_mode=0&need_personal_recommend=1&player_so_load=1&font_scale=100&is_android_pad_screen=0&network_type=4&rom_version=TP1A.220624.014.G780GXXSFEYC1&current_volume=0&cdid=f1dccb21-0924-47a4-baf7-8511dbe3e119&client_ab_info=%7B%22middle_style_from_video%22%3Afalse%2C%22result_style_from_video%22%3Afalse%7D',
    cookies=cookies,
    headers=headers,
)

print(response.text)
print(response)