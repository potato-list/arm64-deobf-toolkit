import frida
import requests
import time

def main():
    device = frida.get_usb_device()
    pid = device.spawn(["com.xingin.xhs"])
    session = device.attach(pid)

    js_path = r"E:\爬虫代码\爬虫代码\爬虫代码包\爬虫核心代码包（新版）\js代码包\小红书APP\9.40.0\test.js"
    with open(js_path, "r", encoding="utf-8") as f:
        js_code = f.read()
    script = session.create_script(js_code)
    script.load()
    device.resume(pid)

    print("正在等待 libxyass.so 加载...")
    lib_base = script.exports_sync.waitLibSo("libxyass.so")
    print(f"✅ libxyass.so 基址：{lib_base}")

    url = "https://rec.xiaohongshu.com/api/sns/v6/homefeed"
    params = {
        'oid': "homefeed_recommend",
        'cursor_score': "",
        'geo': "eyJsYXRpdHVkZSI6MC4wMDAwMDAsImxvbmdpdHVkZSI6MC4wMDAwMDB9\n",
        'trace_id': "884674c8-aa45-325b-a6e2-5b2b92a96343",
        'note_index': "0",
        'refresh_type': "1",
        'last_refresh_type': "2",
        'client_volume': "0.00",
        'known_signal': "{\"session_id\":\"8a7cfb2633a049fcb6f42f61332fce29-000\",\"hp_con\":0,\"hp_type\":0,\"m_active\":0,\"device_level\":5,\"device_model\":\"SM-G780G\",\"nqe_level\":4,\"brightness\":41,\"battery\":100,\"power_save_mode\":true,\"notification_enable\":true,\"volume\":0.0,\"i18n\":{\"region\":\"CN\",\"timezone\":\"Asia/Shanghai\"},\"req_interval_info\":{\"req_id\":\"2gt7puok8iz8m1vjfiqrc\",\"req_ts\":1787709922494,\"dwell_dur\":2772},\"s_code\":1,\"i28d\":0,\"fin\":8,\"fcn\":0,\"fvin\":1,\"fvcn\":0,\"scnt\":1,\"h_status\":{\"h_ac\":\"D\",\"con\":0.41010958,\"time_away_from_now\":92,\"trigger\":\"push_to_load_more\"},\"ug_user\":{\"diff_act_time\":36324273,\"first_mf_time\":0,\"last_act_time\":1787673600000,\"reg_time\":1709025289000,\"user_types\":[202]},\"ug_device\":{\"device_types\":[200],\"last_act_time\":1787673600000,\"reg_time\":1765938564000}}",
        'unread_begin_note_id': "6a6b1c85000000003301a43d",
        'unread_end_note_id': "",
        'unread_note_count': "4",
        'preview_ad': "",
        'preview_type': "",
        'loaded_ad': "{\"ad_extra_info\":\"{\\\"last_impression_ad_id\\\":\\\"\\\",\\\"loaded_ad_count\\\":\\\"0\\\"}\",\"ads_id_list\":[],\"loaded_ad_pos_list\":[],\"loaded_ad_real_pos_list\":[]}",
        'home_ads_id': "",
        'feed_oaid': "",
        'user_action': "0",
        'personalization': "1",
        'is_break_down': "0",
        'orientation': "portrait",
        'last_card_position': "-1",
        'last_live_position': "-1",
        'last_live_id': "",
        'enable_live_shooting': "false",
        'enable_location_permission': "false"
    }
    headers = {
        'User-Agent': "Dalvik/2.1.0 (Linux; U; Android 13; SM-G780G Build/TP1A.220624.014) Resolution/1080*2400 Version/9.40.1 Build/9401803 Device/(samsung;SM-G780G) discover/9.40.1 NetType/WiFi",
        'open-dp': "",
        'xy-direction': "85",
        'x-b3-traceid': "fbfb59a1b41d0000",
        'x-xray-traceid': "d01de857affabd4c605d2090db4c88c1",
        'xy-scene': "fs=0&point=601",
        'xy-live-net-bandwidth': "10508078",
        'xy-live-net-networktype': "MiddleSpeed-HighLatency-LowLoss-LowStable",
        'x-legacy-did': "1c6775ee-4a5a-38f3-85b9-6e9fc8dec5f8",
        'x-legacy-fid': "",
        'x-legacy-sid': "session.1787709848545004744226",
        'x-mini-gid': "7f6c5dcacfa054e2d4d2adc6504db71865b2e3b947359820779015bf",
        'x-mini-s1': "ADgAAAABc4QJhtr7u7dVGtkrxWkmrFf+sazQgY/0Xg/Gob9Hyuqd8Htkh2tzYtttDmfbYou3pgPWS/hRY08=",
        'x-mini-sig': "26c54208caa6b66488925e5626c8bb4dbf645a05a5f9074883239b2f25cff8d9",
        'x-mini-mua': "eyJhIjoiRUNGQUFGMDEiLCJjIjo1NiwiayI6IjMyMjM0YTRlMDNjNDU3NTkyMDRkZGYzZWQ2ZDlkMmZkNDIxZmM4YzBmNzhhMzdhZjhiNWJiZGMwMjY3M2IxMTUiLCJwIjoiYSIsInMiOiI1ZmJkOGY0NWM2NDkyYjY0YmQ1N2E2MTA5OWU5MmRjMzcyZTNkZjY1MWNjOTIyZjk2ZTlkNmIwY2UzMWNkYTJmYzE2YWY4M2JiYjUxYTc2YTM2M2UwZWMxYWE4YWUzMTJmZDQ4MTQ0MDM3NmM4YjBjOTI3ODZkMTdmODMzNzBlNiIsInQiOnsiYyI6MTQsImQiOjUsImYiOjAsInMiOjQwOTgsInQiOjUzMjU5Njg3LCJ0dCI6WzFdfSwidSI6IjAwMDAwMDAwMmNiZDllYThmZDAxN2VmZGQyNzM5NTMyMTQxNTA2ZDQiLCJ2IjoiMi45Ljk0MSJ9.Wrg3joTXrRRYmI98FaIJ7v6U9b_SmZQ2nge4cvzG-no-8RR-GjISn4XcgWDQN8A6TWKXS5aEWy9BBaE--X38e8srXHuUwKSjk9o_2FRwFYBIHYG3EH4YcMvuM-J_2okmBeKLr58chXflYkNLCOKRsYi7Hs0A20pFMysdwzFJSuAL2TJHUtD2PU8IQ7UuE8C20qn0Hnu87yefucn95aEXaPVrhan7lTvwFsVj8BO56K2nKYZjBQpSr17gnquQe_lU4RF1q4HaCP1EXhy8DeybVDaSnNVocKGagmbaPc_rdUkNFF1n7XPR812M7bje80sM1kG55rBv_kUvqRucjJoZU1YxVlRlFZEUqg9vcSq3QR1xMCj9TznU8E6FIRlVHaMRLt5y4lvIDrbko20htE6y5FeuetgoL2x2rq3BNcHBO0rkITRK87FYdDKwgVMQ47SNNUstWNTmaClRKhw7LuldBcPXL1B7QEfxy8FSae2PHRD0MYGXCSI35VuZ5gdPzIbIkv1VJvLF8ylFxRBNP9x66ozTgCO6FH-UmUmpm0LEFPe1BeKQoUU-LMVPTopBXKrQiy76riY5Pshdg5tjNq4dbxMjHCvomsLDVOmPQGYT9w8iX6NFvPK1rQzR8-0dN9uZLABf0yiU1e59Np-HhYkIF0uqVDFCre0MMVrtSYUa34qnxXiB0NLbKvnJdoXBCNmoZNk0pUfN07CvsdhxGVsElBAAOZ71FI3m2mWmjS3uBltZ93RvBbIR4C6w1NKLLxTjzsrq0vgA2TRAu5rZbIfvbOzrQPbIDTJ9wzxO_MxeaOavm2MvMBRFC9j3rRN08X_jI9nzkQfRxOX6dhtHQLu-h3r6gxnDTBgndxN4nqYk1Tc8N7pSQ8aEVYmPSRDvdfP7sUkBmv1zhJ6adQxAu3xpc0y2fvZUJOR198TPCd0BrvGORbBldKiIn9gMPjyfurRVZoaJmcSFcvkSkgClRBfrWd2q06wdCrcFrR-2yEUgHHc-JWU-m-V1obcJzLfzb2F3oLpM20XnfY0Su0r0N1fKyWwYLd-K9GtK3wa8BTnIWIXKZrnT6o-trV7ueNZnFg7KOQUPFjmZuwTIWOBOeRe_VzgwqqraOuq63L34zia5ZZnWCGoTgTC8Q_1KavA3t2G6klIKHx90i1iE1Goea0XcjO3fkMOsV1c5d8R9h_wzNLK5C4nLmN_gRiiZaxJbEE0t.",
        'xy-common-params': "fid=&gid=7f6c5dcacfa054e2d4d2adc6504db71865b2e3b947359820779015bf&device_model=phone&tz=Asia%2FShanghai&channel=YingYongBao&versionName=9.40.1&deviceId=1c6775ee-4a5a-38f3-85b9-6e9fc8dec5f8&platform=android&sid=session.1787709848545004744226&identifier_flag=0&cpu_abi=arm64-v8a&nqe_score=79&project_id=ECFAAF&x_trace_page_current=explore_feed&lang=zh-Hans&app_id=ECFAAF01&uis=light&teenager=0&active_ctry=CN&cpu_name=Qualcomm+Technologies%2C+Inc+KONA&dlang=zh&data_ctry=CN&SUE=1&launch_id=1787709922494&id_token=VjEAAKmGhxniYOqB0E8%2B5CsElcGFYgdDbrtDQlwlrpbp4DHzOf%2BQLfrsbDq0zlbsd3uHZoI%2FkRsVz5WdjmfeWXwiKgDN%2FeSRLoqsArbCFzgfKrD1lhNHY9f0OJJ4sll%2Bw042N5iD&device_level=5&origin_channel=YingYongBao&overseas_channel=0&mlanguage=zh_cn&folder_type=none&auto_trans=0&t=1787709926&build=9401803&holder_ctry=CN&did=7a40be8421dceb27ea2dafa9e016721b",
        'xy-platform-info': "platform=android&build=9401803&deviceId=1c6775ee-4a5a-38f3-85b9-6e9fc8dec5f8",
        'referer': "https://app.xhs.cn/"
    }
    # 等你hook完算法再启用shield
    # shield = script.exports_sync.genShield("你的入参")
    # headers["shield"] = shield
    resp = requests.get(url, params=params, headers=headers)
    print(resp.text)

if __name__ == "__main__":
    main()
