import requests


headers = {
    "host": "rec.xiaohongshu.com",
    "open-dp": "",
    "xy-direction": "37",
    "xy-last-request-err-code": "-1004",
    "x-b3-traceid": "59596ea2fb1b0c0f",
    "x-xray-traceid": "cff7d3d432904c67e24f5b66ac09a36e",
    "xy-scene": "fs=1&point=-1",
    "xy-live-net-bandwidth": "-1.0",
    "xy-live-net-networktype": "unknown",
    "x-legacy-did": "1c6775ee-4a5a-38f3-85b9-6e9fc8dec5f8",
    "x-legacy-fid": "",
    "x-legacy-sid": "session.1783488047233121282844",
    "x-mini-gid": "7c9a4e6794c454aea6321bb92f0c5031f83a4239473598bd77a33f74",
    "x-mini-s1": "AAIAAAABNp7FC6Dh7JJ5qoMN5vuui8QGtgZHw3SfsJtmkwZUozkwmxpcr50+lSK/e3fq0Ujrl2fgHEwZnj8=",
    "x-mini-sig": "fcc5d5e85230349871574823fd8847e6e2db9c4354d16eda60f98be306e1a5fe",
    "x-mini-mua": "eyJhIjoiRUNGQUFGMDEiLCJjIjoyLCJrIjoiNGNmOGIyYzljMmEzYjFiOTg0MDY1YTlhNmE4OWM1YmZiNjZlZDMzZGM3Y2ZlNGNlZTc4MTBlZDEzNTg3OTUxMSIsInAiOiJhIiwicyI6Ijg3NmM5NGNlM2VmZjVlZGY3MWE3YWU0MjIzNGNhNDliZjlkNjhkMWRmNzY0MWFkMWQyZTEwYjhiODBhZThjZjI2NWRlMGFjYTNkNWMyZTBmMTgwMTFlNzU4NjcyMzJmZDlhZTYzMWRlYjQzNDA3NWQ4NTVhNWUyMDQ3ZWY3MWU5IiwidSI6IjAwMDAwMDAwOWM2OWM0YjZlNWQ2ODAxMjRiZDlhM2Y0NzE0OTA4ODciLCJ2IjoiMi45Ljk0MSJ9.04SJ1ooibKApGROAGXzkcBQuwlFWsBcUbXBjb_PaPg-siPtanDT_A3hTBjDnis_qyXwFt9NdyRIh1w5HnRe6mJ4z_xXETrEBwokxpo3f-_u3byqvJz62hq7pXYFfPlTkLs3cKJdUJKgv3i4wu0fgpDKr51xXl3EgcBR8GktkEmT9DuRpNyORtUTfUuG4Yn09NsXQ2BpUo0YkNo_DQNwW1MzHOJx3fg9G5sHlpkKN2YWMcnAzsfFBoJ9T_0COGVmxWYkhMuYN9FYtIP8MDGcXfR3Of1LtyushrgBVBCevkK2tTrYrw3NaNTLgPhqqD7uBmokhSAZunOrxVhTsC2rMtMMNL50Fpfy2o845JE0LUU7wZS9-i9u1LrsLQZCJad7JPTU14E3485S5zmoGIzBoMzFEJMG449389-uU_RbMPKkihdj40RMfJjyAgQQV79iIa__Zd2wVnxUqFzsV5oG1nYov5zZu_VCSHz29jWZE9I6UCH5Bj901lhXZ6YXZwmduA6F-aKEM_YZgl7u0ZIm_NxLh7w5uLVWxMqyZ0NQNzaAZz_QFgnph5KNGU9pRbZ5alioNcAWwpl5WjKeIyDr_8NHovF-x6sR7HY84AtRW-_LghCqsI1p2lhtZ0pSfOPBr51O5akeqzzxUSQWV5EMHIBARCl6666djEbzVHM-5_pUlyFI1KDEGCBwK2ERcfxYRT8tgTvW8FnKZXuUq3izQZqfpjsPIObAWhP2_TbdmBF5F3ADWj9AlVdJaKPbLyjssbqvXudoRFJ2jUXIg0Vy7bPE1S2g2dHPjpr91oMIK-4kSo_2U_OledaNEtk1scEBQY8WV8TlPhoXkry6UZkCUKtMXuiVFv3ByufmcNptIZu36BPdWMdHkovLdbDZpSCfVzfNhxe4_E6d96jZiYSS9qhOd-4XieqOnkRmMQMbkBtmpaK4QTtDVbrWYGJRNucGZeh67gqkWJAGzrXVEUmVBazhs6YF2PIFcxRDZE0O3XmMHMoA8B7RTPC6QveTy6XDM.",
    "xy-common-params": "fid=&gid=7c9a4e6794c454aea6321bb92f0c5031f83a4239473598bd77a33f74&device_model=phone&tz=Asia%2FShanghai&channel=YingYongBao&versionName=9.40.1&deviceId=1c6775ee-4a5a-38f3-85b9-6e9fc8dec5f8&platform=android&sid=session.1783488047233121282844&identifier_flag=0&cpu_abi=&nqe_score=&project_id=ECFAAF&x_trace_page_current=&lang=zh-Hans&app_id=ECFAAF01&uis=light&teenager=0&active_ctry=&cpu_name=Qualcomm+Technologies%2C+Inc+KONA&dlang=zh&data_ctry=CN&SUE=1&launch_id=1786432170&id_token=&device_level=&origin_channel=YingYongBao&overseas_channel=0&mlanguage=zh_cn&folder_type=none&auto_trans=0&t=1786432170&build=9401803&holder_ctry=CN&did=e396559168badec156bb5302668bd006",
    "user-agent": "Dalvik/2.1.0 (Linux; U; Android 13; SM-G780G Build/TP1A.220624.014) Resolution/1080*2400 Version/9.40.1 Build/9401803 Device/(samsung;SM-G780G) discover/9.40.1 NetType/WiFi",
    "referer": "https://app.xhs.cn/",
    "shield": "XYAAQABAAAAAEAAABTAAAAUzUWEe0xG1IbD9/c+qCLOlKGmTtFa+lG438KfOBeRK5DloK3mbMyGZ38ruUOz8Miis5+2adgGQxIRGzeN7OgiXhl0OwhV05XD2nY50N3VUzonxON",
    "xy-platform-info": "platform=android&build=9401803&deviceId=1c6775ee-4a5a-38f3-85b9-6e9fc8dec5f8",
    "accept-encoding": "gzip"
}
url = "https://rec.xiaohongshu.com/api/sns/v6/homefeed"
params = {
    "oid": "homefeed_recommend",
    "cursor_score": "",
    "geo": "eyJsYXRpdHVkZSI6MC4wMDAwMDAsImxvbmdpdHVkZSI6MC4wMDAwMDB9\n",
    "trace_id": "e55f1696-f3ed-3c0e-af50-b5924ab75668",
    "note_index": "0",
    "refresh_type": "2",
    "client_volume": "0.00",
    "known_signal": "{\"session_id\":\"979e9a444c25403ca01d807ee0ef9896-000\",\"hp_con\":0,\"hp_type\":0,\"m_active\":0,\"device_level\":5,\"device_model\":\"SM-G780G\",\"nqe_level\":1,\"brightness\":41,\"battery\":98,\"power_save_mode\":true,\"notification_enable\":false,\"volume\":0.0,\"i18n\":{\"region\":\"CN\",\"timezone\":\"Asia/Shanghai\"},\"s_code\":0,\"i28d\":3,\"fin\":0,\"fcn\":0,\"fvin\":0,\"fvcn\":0,\"scnt\":0,\"ug_user\":{\"diff_act_time\":64748989,\"first_mf_time\":0,\"last_act_time\":1783872000000,\"reg_time\":1766303584000,\"user_types\":[1]},\"ug_device\":{\"device_types\":[202],\"last_act_time\":1783872000000,\"reg_time\":1765938564000}}",
    "unread_begin_note_id": "6a76c8610000000032033fbb",
    "unread_end_note_id": "6a61751b000000001003ebe3",
    "unread_note_count": "3",
    "preview_ad": "",
    "preview_type": "",
    "loaded_ad": "",
    "home_ads_id": "",
    "feed_oaid": "",
    "user_action": "0",
    "personalization": "1",
    "is_break_down": "0",
    "orientation": "",
    "launch_scenario": "1",
    "last_card_position": "-1",
    "last_live_position": "-1",
    "last_live_id": "",
    "enable_live_shooting": "false",
    "enable_location_permission": "false",
    "insert_note_type": "0"
}
response = requests.get(url, headers=headers, params=params)

print(response.text)
print(response)



