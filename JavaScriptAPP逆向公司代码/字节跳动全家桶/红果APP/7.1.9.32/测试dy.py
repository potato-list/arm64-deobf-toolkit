import requests

cookies = {
    'store-region': 'cn-gd',
    'store-region-src': 'did',
    'install_id': '428125154465804',
    'ttreq': '1$82d079d320d828b82adbbebe59b2a15013e7426a',
    'passport_csrf_token': '0b9b2049c18e4b10d822a52ddb883e39',
    'passport_csrf_token_default': '0b9b2049c18e4b10d822a52ddb883e39',
    'odin_tt': 'cb9e659173571137698e47635b9813f71207a5f26ef5265ba8426d39491f50443c1ee0dbb93669c6b72f18e0502031eee51113b80ebbcac57cf6be0e3e48a942d42865e0db68fd1404dc29a2209bc6c8acceptapplication/json',
    'charset': 'utf-8,application/x-protobufx-xs-from-web0x-ss-req-ticket1782046789805x-reading-request1782046789805-1559089973x-vc-bdturing-sdk-version4.0.3.cnauthorizationBearerlc101sdk-version2passport-sdk-version5051452x-tt-store-regioncn-gdx-tt-store-region-srcdidx-ss-dp8662x-tt-trace-id00-ea44125e0d9f96c334c36ea9951c21d6-ea44125e0d9f96c3-01user-agent',
}

headers = {
    # 'Cookie': 'store-region=cn-gd; store-region-src=did; install_id=428125154465804; ttreq=1$82d079d320d828b82adbbebe59b2a15013e7426a; passport_csrf_token=0b9b2049c18e4b10d822a52ddb883e39; passport_csrf_token_default=0b9b2049c18e4b10d822a52ddb883e39; odin_tt=cb9e659173571137698e47635b9813f71207a5f26ef5265ba8426d39491f50443c1ee0dbb93669c6b72f18e0502031eee51113b80ebbcac57cf6be0e3e48a942d42865e0db68fd1404dc29a2209bc6c8acceptapplication/json; charset=utf-8,application/x-protobufx-xs-from-web0x-ss-req-ticket1782046789805x-reading-request1782046789805-1559089973x-vc-bdturing-sdk-version4.0.3.cnauthorizationBearerlc101sdk-version2passport-sdk-version5051452x-tt-store-regioncn-gdx-tt-store-region-srcdidx-ss-dp8662x-tt-trace-id00-ea44125e0d9f96c334c36ea9951c21d6-ea44125e0d9f96c3-01user-agent',
    'X-Argus': 'RuA3ag==',
    'X-Gorgon': '8404004500012abf691763faf815eb26d13973ac80d74b48d62e',
    'X-Helios': 'io97S2uLb+cCUIHOdRb+ATHU1H7BeCoy8thdMjCzN9dHIZYw',
    'X-Khronos': '1782046790',
    'X-Ladon': 'wsJKZA==',
    'X-Medusa': 'Q+A3amureKAPlTopeVWZRmSN+zzzGgABvsodP/BbAcUDGLkgPEEeiiXaoHIwaSac1OyivHjQnLongs55Om4aESATsFGEw72jE5h2fP3Kf5NZhXd9Izc51LfLIF54eYpnqKMZkHF2H8QUe6NISLXfmL8N4O5GgdILvg6kMjLK8RUY3w1TwDPmxVY5oJO9pPXocIcyoYTq6FIdZ9yFNdK20EIYJSCreeyDXI63XsNP7gJNZL/cM0EwB8yPV3fozcLsrGfKX4nao3cfdrTfQw9u/AB0JwLTzWRqTY/gVKL6UaJkX5AK+UFUOX1GywEXivED+ldQNKgG7y49bVQ4/OjITr0zY23Fskiw7Bhzlt6vlZ9MIReUzCdtS9YO/dI8F0kBghQuTm8s36DBOSfxEARN3FuPCyj58nquMs2HSK0wa9J6gRlTkkZxwfXP5DfH1LXLFHlhbQq59KNvbrEXEkeWhcE7hX9uwfHL3ICVY3E5nfTQOOSSKSdNOyCUB9vkEhNXbyrMbnokVr9TyFPjK2uVUX/wmLg/ITIJKDqfXbg2as8BxTxc2o7oC/lcDETc4RErZBkSUDlIxz9wnOLfdxyxaxmT+s4yhBi86f2GIT5tE1ISNsLfscuBdaqnMVwI+d2BtgVKXVUaMoAQYpwCbSitMn4js7zlLkDDt3zZxzJAKURZbTv7fPixaxp3ngEYPFYNqL+7gqH4icGEfzV65DNioVYmFdJxUAk/6Z8CS86tJetIsaNznP4hrcOOUg1KZgmHtKx68SqSBRc/i3iyZ1WEwWsdFyhoJocGo4cvqbM6hnADmA9ZOyYU3QTjc4Bo7cfdtlg+rOUB30kC8qUXIvE3Pn8O8GJ0x4D7hrZ5++MdaKRk/FQuRfX2vjeCRhFY9qD3Rq4YisztUXtOfOUHabrDuMHS4HPkqx00vr0Cypzm9mm4gj10HLL+dWiPioQHDYEvpKYfHchDhW6iWeoNPCHJQu3hgN9OTAQ4l64q1EtwYSYi7ygaqiMLRZVft7kkDXRa96kRua/dXciQkHquFHelKzWAE1H/8PQt4dvkP2JE+rZ2l5p2LHF3zpd/8lfW2LwiHNKR8YOILldVTC9ZUNHmya0NQdAV8Xbj27VthGEz8IqzlOSG0iFZvm+Wy0RAnNBPEx0ttNnT86hJo7Yl2bql1pCQ4CN6ImtO5qpAlcV2rmRMn/mPfOkmJtplo2wmu/bqdLXgPdZz5rabJ/z4tx7/+Lcf/+kP',
}

response = requests.get(
    'https://reading.snssdk.com/reading/bookapi/search/tab/v?bookshelf_search_plan=4&live_room_id=0&user_is_login=0&bookstore_tab=16&passback=6&last_book_id=7580934859267263550&last_search_page_query=%E6%AD%A6%E4%BE%A0&clicked_content=page_search_button&use_lynx=false&tab_type=11&last_book_consume_time=0&product_id=0&line_words_num=0&tab_name=feed&last_consume_interval=1066881&pad_column_cover=0&last_chapter_id=7580936668622883864&only_feed=false&offset=6&from_rs=false&only_large_card=false&query=%E6%AD%A6%E4%BE%A0&count=0&target_main_id&search_source=1&search_id=clks%23%23%23%2311%4020260621205947EA3DA3019607C992334E&search_source_id=clks%23%23%23&use_correct=false&last_search_page_interval=70&seed_product_id=0&from_half_screen=false&is_first_enter_search=false&corrected_query&klink_egdi=AAJsMZBH_zOL7L32hMUekSVK0f7DqZK_hpkSBtuHVvG9fnERfWf_uEQ4&iid=428125154465804&device_id=2807517902812906&ac=wifi&channel=huawei_8662_64&aid=8662&app_name=novelread&version_code=71932&version_name=7.1.9.32&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=71932&resolution=1080*2267&dpi=480&update_version_code=71932&_rticket=1782046789802&normal_session_cnt_in_day=3&gender=2&cold_start_session_cnt_in_day=2&host_abi=arm64-v8a&dragon_device_type=phone&sys_mini_window=0&pv_player=71932&app_mini_window=0&normal_session_id=4f57ff9e-e72b-453f-8f1d-e43755600736%231&compliance_status=0&har_status=0&cold_start_session_id=504a6572-7bc6-4d2b-8e3a-8c806be493cf&cold_start_session_cnt_in_life=18&charging=1&normal_session_cnt_in_life=629&is_power_save_mode=1&app_dark_mode=0&screen_brightness=101&battery_pct=100&down_speed=30000&sys_dark_mode=0&need_personal_recommend=1&player_so_load=1&font_scale=100&is_android_pad_screen=0&network_type=4&rom_version=TP1A.220624.014.G780GXXSFEYC1&current_volume=0&cdid=f1dccb21-0924-47a4-baf7-8511dbe3e119&client_ab_info=%7B%22middle_style_from_video%22%3Afalse%2C%22result_style_from_video%22%3Afalse%7D',
    cookies=cookies,
    headers=headers,
)
print(response.text)