import requests


headers = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
    "bx-v": "2.5.31",
    "cache-control": "no-cache",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://login.taobao.com",
    "pragma": "no-cache",
    "priority": "u=1, i",
    "referer": "https://login.taobao.com/member/login.jhtml?style=mini&newMini2=true&from=sm&full_redirect=false&redirectURL=https%3a%2f%2fh5api.m.taobao.com:443/h5/mtop.relationrecommend.wirelessrecommend.recommend/2.0%2F_____tmd_____%2Fpage%2Fmtoph5_close_iframe_page%3Frand%3DS3WxGHAgAt756EpznwfNzJq2AFA2qBNla3j6EINUS8We9dazM_iKElp8DwVSHZUevpC41Bx7RzivXIj9RnZgdg%26uuid%3D7b3f0a8b7ee5c2d99e07f52cff7a44df%26_lgt_%3D7b3f0a8b7ee5c2d99e07f52cff7a44df___321239___e125891a5016ae211de80fb03a28173b___837b211a0c5c4d0311617da5fff37e257cad377890b4c45ccdf2cb0fd662949d96fd3974e532502deaefdb37fbace9113a096623c79e3f0e9558f3d34cd97dc99622971b7664a3c505ff4e3331c2309dc7083428f832b0e657b0b7639f756a7d885e4cd8305ba317ec8742dcfbb46bc4598c6bab6b4fa6b36df4c3faf594e9b483cdd658a8ca2e4bb9fae140404fd8c28d181b387ee483b6efb89629bc101a8037c47fb60e46833c1b35dc94433ad4b0347274f99aeb91ac88e4d2223db6476aee083e9757408088d8837cd97bc500587cab73b626ca4a724b2197db671183aeb74b1c0f5327aee700d4c7a6217623a970a94f2322704cc948c50591ed24d448a88194e988d7e719a93d59c5401095763d7b900bf307a7a24a26aee789d89eaf4e4621e9af8bd1de6f9073fe9cd8a47f499af43df743f4d9964aec934c5bd846a6efb43f6d153cbc0d799618bfbeb2f59065d8bfb99c4a78994cd1db0d9ffc61e79bd49c84dd10db8bb0806059327866",
    "sec-ch-ua": "\"Not:A-Brand\";v=\"99\", \"Microsoft Edge\";v=\"145\", \"Chromium\";v=\"145\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36 Edg/145.0.0.0"
}
cookies = {
    "t": "48cd96c2bfd7a9f769c646f69f42bb3f",
    "arms_uid": "8d9bb823-1800-4fcd-97b8-c6a6385a8f80",
    "thw": "cn",
    "wk_cookie2": "15e67e9bdc5ebd6d66c606106ca1a8a0",
    "wk_unb": "Vy0bQrl09E4jhQ%3D%3D",
    "useNativeIM": "false",
    "wwUserTip": "false",
    "aui": "4189137745",
    "cna": "Z+xTIRpK2mACAXkjZGV1w0s0",
    "lgc": "tb586277146",
    "dnk": "tb586277146",
    "tracknick": "tb586277146",
    "lid": "tb586277146",
    "xlly_s": "1",
    "sgcookie": "E100jjKxvczz2eAN9FsTI1rBMY0Wk9R5W0t78nOASJH5K6FNwwMJNQpfuRk94ZJuShJ1E7XnPiq9WCSKzYa506ihLw1UXsr0TmrqkjiGGiBDm2M%3D",
    "uc3": "lg2=U%2BGCWk%2F75gdr5Q%3D%3D&id2=Vy0bQrl09E4jhQ%3D%3D&vt3=F8dD29ZltlnSaQGr7lQ%3D&nk2=F5RASpnsuHF4N9U%3D",
    "uc4": "nk4=0%40FY4L5jNf7q9p1izJCU10C%2Ft31ICSbw%3D%3D&id4=0%40VXqVEP%2FhbyF31oIXCYjcWdmtAwW8",
    "lc": "Vv7Lj7VTDvfWl5wJYwvGYA%3D%3D",
    "_cc_": "VT5L2FSpdA%3D%3D",
    "mtop_partitioned_detect": "1",
    "_m_h5_tk": "387749af4883cda051e413804c786547_1773308631047",
    "_m_h5_tk_enc": "8b94aeee505cb14ec39910e5a0aafc1a",
    "_tb_token_": "7e10f6e350bd0",
    "_samesite_flag_": "true",
    "XSRF-TOKEN": "1d32e64f-56bd-48d9-9551-1cdf60e6dd36",
    "3PcFlag": "1773298912976",
    "cookie2": "2bd6ab21add5c1acae2a79ac39114c20",
    "isg": "BFJSD6fmb1_cNZNo-0B_5g9Roxg0Y1b94h0NuRyq9oXwL_IpBvF0DUhdmYsTX86V",
    "tfstk": "gTDtAX2gWeYguU9ByOAHmRCTGAKn6BmwJVo5nr4GG23K82uijmmbc-3IohzicFuxHygKs5A2bSgK82uijmmXMinrJ-0x0hrblqgYofAHEcoa3-TuHLvobyoW083T1OsBcoEcCHV_7OmMz-TkrLcD3ZG_hcqWbZnIAyrYcGasl9ZQ8lBbhPNfR6Z7RrwjlPwIAurOCoZ_cWtL0y1bh-gbdHE0RrwbhqiINI1TuszfHXLduRUP5M6V3vET6rB0mtUoKTV3PZUF3tzTb5CifyBfhvhj_VFL5QS3uR4Zvl32UOy_MjMgdATBh8GrJxF7eIxa1mhKuRDBc1aSsV2ICbIfhDeTJSqTtNLLPAoIUJNHF3nILVmZpmjXhk0uRck_HLtzBRa_pkkD8OaxOjMg_-76krkKAAGA4PDoeG7CrzEc6HKdgsP_YblCjqfcYg87vzxnxs54tQZLrHKdgsP_YkUkxyfVgWA5."
}
url = "https://login.taobao.com/newlogin/login.do"
params = {
    "appName": "taobao",
    "fromSite": "0"
}
data = {
    "loginId": "2131231231112312",
    "password2": "88255b1b2c96475c41a93e1b1b83a1311bc44ec4a21d0102f788ab49c1c50fa061b00d3e6b20af6bfe86ce7c6acfd868b40b403d2abbedaabe19927fe0b3eb884c16dc4aeb7bcbb160593ef0a171fe21dc7574b5d4e8afee62b093a7e907ad79ac560a262a7486ccbf89fc2da5731fdd205490843c3fbe0456a07a4bbd883f46",
    "keepLogin": "false",
    "isIframe": "true",
    "banThirdPartyCookie": "false",
    "documentReferer": "https://www.taobao.com/",
    "defaultView": "password",
    "ua": "140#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",
    "umidGetStatusVal": "255",
    "screenPixel": "1707x960",
    "navlanguage": "zh-CN",
    "navUserAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36 Edg/145.0.0.0",
    "navPlatform": "Win32",
    "appName": "taobao",
    "appEntrance": "taobao_pc",
    "_csrf_token": "FMhxAqj11sWKudqGCMlHi5",
    "umidToken": "051bbabc6627b8dc0e3314ee463cb7b63370c58a",
    "hsiz": "2bd6ab21add5c1acae2a79ac39114c20",
    "showLoginId": "tb586277146",
    "newMini2": "true",
    "bizParams": "taobaoBizLoginFrom=taobao-home&renderRefer=https%3A%2F%2Fwww.taobao.com%2F",
    "full_redirect": "false",
    "mainPage": "false",
    "style": "mini",
    "appkey": "00000000",
    "from": "sm",
    "isMobile": "false",
    "lang": "zh_CN",
    "returnUrl": "https://h5api.m.taobao.com:443/h5/mtop.relationrecommend.wirelessrecommend.recommend/2.0/_____tmd_____/page/mtoph5_close_iframe_page?rand=S3WxGHAgAt756EpznwfNzJq2AFA2qBNla3j6EINUS8We9dazM_iKElp8DwVSHZUevpC41Bx7RzivXIj9RnZgdg&uuid=7b3f0a8b7ee5c2d99e07f52cff7a44df&_lgt_=7b3f0a8b7ee5c2d99e07f52cff7a44df___321239___e125891a5016ae211de80fb03a28173b___837b211a0c5c4d0311617da5fff37e257cad377890b4c45ccdf2cb0fd662949d96fd3974e532502deaefdb37fbace9113a096623c79e3f0e9558f3d34cd97dc99622971b7664a3c505ff4e3331c2309dc7083428f832b0e657b0b7639f756a7d885e4cd8305ba317ec8742dcfbb46bc4598c6bab6b4fa6b36df4c3faf594e9b483cdd658a8ca2e4bb9fae140404fd8c28d181b387ee483b6efb89629bc101a8037c47fb60e46833c1b35dc94433ad4b0347274f99aeb91ac88e4d2223db6476aee083e9757408088d8837cd97bc500587cab73b626ca4a724b2197db671183aeb74b1c0f5327aee700d4c7a6217623a970a94f2322704cc948c50591ed24d448a88194e988d7e719a93d59c5401095763d7b900bf307a7a24a26aee789d89eaf4e4621e9af8bd1de6f9073fe9cd8a47f499af43df743f4d9964aec934c5bd846a6efb43f6d153cbc0d799618bfbeb2f59065d8bfb99c4a78994cd1db0d9ffc61e79bd49c84dd10db8bb0806059327866",
    "fromSite": "0",
    "umidTag": "SERVER",
    "weiBoMpBridge": "",
    "jsVersion": "0.10.32",
    "deviceId": "Z+xTIRpK2mACAXkjZGV1w0s0",
    "pageTraceId": "213e02eb17732989129487079eefb9",
    "bx-ua": "231\\u0021kjB3skmUCTv j3xBp43aRL jUA5yNOOUDNaHlZ/xunPxqQIEhNkhxyyMggeQGceiReZwKdKdcR9Li EItW YKFRRxct6aksHZb05MY5pEHHQQFpQaAPyXqk/1K659e3N/8wmlB30 hC8OAXY6HbYl WMuUtVj2LyXTuw51k7y/jXH8csYXzqvSSjEmgP3jlk6Bv4d3qR 5tQRGfysuYO3ko40Q3oyE jauHhU0F7mDPGHkE   3 qCS4 ItUAAVKm3Qso nHWUqMnmv/5 RRgMMtcVWERfVLL 7kUD3 lOCBDa5TBxcc5kc4QGrZX 3aQtGbDXW8PPwVmlqeacvAJWJD6X4xfzmO99dHQ5 vWABHSj0d6PsMXFudmxMXvTTROmroZM1t6CENMlCiADCyVAh2X/zpg3H9YOG7Yxk7cQhgnvL8ER1/J9fOOqHwCRVzqKTPjPCxRzRl25PTrPZcoGqngTB/vhbQtsLQbB2M/2km5PfiKwd6X/EwcO11HzJnr08tayE3uZ4Hp9rex PP4HBAXcCYV6Y6d5KdkHsedmyZSEb8r45cS1qScmwh 9Kxf1dML MOrUkrkJA1Oar2fnarg8ZSNpS7tyxamlLE0oA16vpFygO1JW9LHfpiox8X4s01 CpyzPyF84iUxT09hSKGvPriYnkJBxYx2y43Y0AUTWshiYjMcqbyuGnMBszPdOP/XwFIfuPqWii6bxhZwO00/FyIrLUqtb6fAcfp1uMMhl9RoORFqoflp8EUFmqPazYUl7pb3TCD0vYFi fwwIY7V/lwZdN7XJU2xp4kzMoImWofO9N6E9/CE zYK0S1JXjf3Gienhkk6lrVziQNC5tpmd9is0 Y RdADiWHtM1uweHsEtQ K7T PSchg0El51oNoaY1UBDkPUFLSWYcaiLmoCMAqdT2RwEAaUH6D6VYnHfo2S16hH9vxP8s5Q4NJGoxhZlXeU92AbtI4LafrBy29Aj4VfKwr1m2GNnuwfpkRP4Pts3rKVR5FVR5CooudFTzyRYA1xhlnM1Wo9a3cdTSV7AVjeEAuqyjJBbRkmGL OI98MyofD7f6NsyHcVranUvTQZmvwD/wXx5XrtbbyB0h8YlE5FFeJmtXU8mfJTfbm u0jGo EGJ 1l8lENkI0yhiTsPTyykz2eWEOiRl36NxVousYAq MpjOk45/ot7ysDXj0yfb77dC0ML9yP2WmRC2pw0DSa0ouXJlXxKXNA0MBKsa049VyhsccIeYNQU3vN7J9RwOEvsMaC2rLrMcI yxmWJMs1TIavfufcOks6e J9hIjhcyoKK71qc45fgADkoUVrJtc2b1Ql7leJYntRExK8UiHUzW0LUQZTrwaXbo4LjAgjH1Jw8Vl 9rDL0slfTi9D9pqAzXhCuuJjUikdbMlwmR e/QEKuwlG2Y iHw/xfKqPz/19fykAz1vUhBJ2e38UA61oPdl/z3lMFLQZvdEdUvdsU6 k0r2CMbsPp6Qsf6/rKpx4sf1Gza4f46OLCLHZQ/gsBZM95BpYure7/YIXIRb/7xzGwoAspEANb7sns7S/7xSUiAok1GBeKkbR2fYQUWCGDW3GCzUY9/iuG/vw vJjJMrseNSODPyV7cnYw 27ILTmTK3WJXPzKgNLJkfpSRLBoveZZbEZ tsy3VoJgN a2SPvaKzq/VfaJqVMF/eTLjwqlQsrFbhnuO4==",
    "bx-umidtoken": "T2gAJCRpUko4v8Js81iay63sd2CWOnJVf7ioJM2XzOr_NAQhDGIUQTGKe9t0SUWQN3I=",
    "bx_et": "gTiqAUGuWnK2bBRnLvqwYBQLbSEY0lRQmcN_IADghSVm1o1wbbP5fKEXWllaafFbloDfbclZTRNm1o1wbbPSCfNshdWx4XS1cILxIGr_jBOBAHMvHlEMOmIbZdCYCJCMfP4gZoesWZPwTHMxHlhjUs1vAhznOzVgsf40r32gZZjisZ2kUR21iNjmsYvzwRe0s5b0Zz2QdRqgjfDkURFunl4msYvzB7VigwEgv6w3oKYcpNbO9s4btxqiMb6LOrjtHNsdv0y4ucDba8wS4-z4tPlJ4smmNAmjDzLVolHS8fuitQ_bi2yEayg2TilEMRDaIj-dL7mqQ0zxPsb0LoP4-m4VdpH7S4ozcmAOJYMziyrSPUdb5olqJWUDyQhZUSGi0zf2N5gIFm4rtQsr6PuicumDZHSrd1euT7otu1bgo8ezOLJr44uJ982j5i7OWrB8UW9YSNQTo8ezOLJPWNUvw8PBHPf..",
    "x-pipu2": "{nbu`kw{fhmgauw\\u0021.(-0<d31:-9f2m0%0<k<gln{imfe}}s{jl{efc}~go{o"
}
response = requests.post(url, headers=headers, cookies=cookies, params=params, data=data)

print(response.text)
print(response)


