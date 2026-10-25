import requests


headers = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "Pragma": "no-cache",
    "Referer": "https://www.dianping.com/guiyang/ch0",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36 Edg/145.0.0.0",
    "sec-ch-ua": "\"Not:A-Brand\";v=\"99\", \"Microsoft Edge\";v=\"145\", \"Chromium\";v=\"145\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\""
}
cookies = {
    "GSI": "#sl_zdjlwxbdsb@211011l#rf_syztwlb@210720a#rf_tsmbyrk@220309b#rf_syjgwlb@220829a",
    "_lxsdk_cuid": "19c97f33917c8-09b98800a51c06-4c657b58-190140-19c97f33917c8",
    "_lxsdk": "19c97f33917c8-09b98800a51c06-4c657b58-190140-19c97f33917c8",
    "_hc.v": "2ca15fb2-eb7b-cb51-7e78-4e11fea88bb7.1772075826",
    "fspop": "test",
    "WEBDFPID": "x438yy54814w554v11zx2x8u7w7wz45w80x01zvvz27979586y326515-1772174525982-1772088125285SOMEOSMfd79fef3d01d5e9aadc18ccd4d0c95072850",
    "utm_source_rg": "AM%255dtVZV4%25500%25ESm8NNyS8iSIyySYiizE2E8h9I9IzSyI87E7izYYz29V9Vy8JNm2Jyiy",
    "s_ViewType": "10",
    "qruuid": "323aa471-bcf6-455e-8439-a532737a5ae6",
    "dplet": "5c0cd9bc1fa2d73019c59cbde3d78220",
    "dper": "02022b272ec8b444bd9c9b07e9e886cc9bcedf8af56921ace02e98f6fd02d75a9b8cd893306fc5a724ef5e48e96653c3d7066d59cb550fa0c962000000005f320000f176ebcdeff5c75de38ffd635cb7aedeeae96581f11cdee3955589bda0141f8a69a64d5d1493da5b61a9f95c68a1c900",
    "ll": "7fd06e815b796be3df069dec7836c3df",
    "ua": "dpuser_6255790712",
    "ctu": "d9d4eb3b91bb67c8eff7ec001d2b3e0e5bf265aa3616f61780f5d23b2a6033d3",
    "Hm_lvt_602b80cf8079ae6591966cc70a3940e7": "1772093393",
    "HMACCOUNT": "C48CB9D0B0A706B0",
    "__CACHE@is_login": "true",
    "logan_custom_report": "",
    "PHOENIX_ID": "0a6377ee-19c98ff57a7-1f1980",
    "Hm_lpvt_602b80cf8079ae6591966cc70a3940e7": "1772093426",
    "__CACHE@referer": "https://www.dianping.com/guiyang/ch0",
    "logan_session_token": "rvipyxflllyetwvfe279",
    "_lxsdk_s": "19c98fdc1d0-46e-c80-e92%7C%7C215"
}
url = "https://www.dianping.com/shop/Gaf1HrVFp1p3zfHO"
response = requests.get(url, headers=headers, cookies=cookies).json()
print(response.text)
print(response)



