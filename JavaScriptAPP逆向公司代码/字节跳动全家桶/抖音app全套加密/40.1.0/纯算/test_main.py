import json

import requests

url = "https://life5-normal-m-zjg.amemv.com/aweme/v1/poi_api/load_more_poi_shelf_co/"

params = {
  'request_tag_from': "lynx",
  'klink_egdi': "AALOgLToxLUlyszmjtKu8KSXkgonpWM9QNmND7zrVr53afZROtg-Rw6G",
  'iid': "2838290851722867",
  'device_id': "2825063062062503",
  'ac': "wifi",
  'channel': "huawei_1128_64",
  'aid': "1128",
  'app_name': "aweme",
  'version_code': "400100",
  'version_name': "40.1.0",
  'device_platform': "android",
  'os': "android",
  'ssmix': "a",
  'device_type': "SM-G780G",
  'device_brand': "samsung",
  'language': "zh",
  'os_api': "33",
  'os_version': "13",
  'manifest_version_code': "400101",
  'resolution': "1080*2267",
  'dpi': "480",
  'update_version_code': "40109900",
  '_rticket': "1787917005086",
  'package': "com.ss.android.ugc.aweme",
  'first_launch_timestamp': "1787912090",
  'last_deeplink_update_version_code': "0",
  'cpu_support64': "true",
  'host_abi': "arm64-v8a",
  'is_guest_mode': "0",
  'app_type': "normal",
  'minor_status': "0",
  'appTheme': "light",
  'is_preinstall': "0",
  'need_personal_recommend': "1",
  'is_android_pad': "0",
  'is_android_fold': "0",
  'ts': "1787917004",
  'cdid': "909b0880-ba17-430e-b9d1-96093e202c0b"
}

headers = {
  'User-Agent': "com.ss.android.ugc.aweme/400101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:e6bfb5f9 2026-08-07 QuicVersion:92fba84e 2026-08-05)",
  'x-security-argus': "BridgeNetworkRequest/unknown aid/1128/huawei_1128_64/Android/40.1.0/lynx/0 ",
  'x-tt-dt': "AAARZSAOGSDZ3ZERW4LVOWFC2BBQAKR3RJLZTOU347JNVMNH76GAP3NDMG4FNKJUCSLCZECDF673DSPF3GLHXOPO3PLGJXO7ZUXF57I6KFYBSNDSBV3D77DMYEQJ2",
  'activity_now_client': "1787917005654",
  'x-ss-req-ticket': "1787917005094",
  'x-bd-kmsv': "1",
  'bd-ticket-guard-display-os-version': "TP1A.220624.014.G780GXXSFEYC1",
  'bd-ticket-guard-version': "3",
  'bd-ticket-guard-ree-public-key': "BEerxuRd06rb+XV4bG4/kttR2juOqLeAwNfqKe04vFu5yKz5F2k4Ql/tPCJIP3BOStUHD4yRccujC0HxID24SBE=",
  'x-tt-passport-mfa-token': "CjYD/x6jjKXK+kVauLqe50oON3cUU+tPMhtSMe9VtQSSZdyoI3Zf/Xp6DENfozrklmIx8OGyGnUaSgo8AAAAAAAAAAAAAFDVmoacb9lMPUk3WmREPPX8m8QmS8qPoo1M1x6AFXu+u8iE7JrhrHTUFZj75sxIvz+qEKjfmg4Y9rHRbCACIgEDNRqLTg==",
  'x-tt-token-supplement': "05ab61032a3a4088e1f5f24a26cbba293e2da14cc41860bcff876853aa9e2a88733d0e812ee322771d616947e44d3f4e62c9148bb4a055b78dab920e66974ca22f9",
  'passport-sdk-settings': "device_transfer_s_0,device_transfer_ab_1",
  'token-tlb-tag': "sttt|13|_W_JKSM-GWqbvBFgbCMQsf__________u-UAuL73AFqALBuDQML-Cq8qJq2q6kGN7EuzrjOnQ0g=",
  'bd-ticket-guard-client-data': "eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc4NzkxNzAwNSwidHNfc2lnbiI6IiIsInRzX3NpZ25fcmVlIjoidHMuMS4zMjI0ZDFmMjFmNjJkN2NjNGVlYmQxMWI0OTE0NDQ3NTQyNzM4ZTEyMzg4MDU2N2MzMmNmYWViMTg2OWYyNDA3YzRmYmU4N2QyMzE5Y2YwNTMxODYyNGNlZGExNDkxMWNhNDA2ZGVkYmViZWRkYjJlMzBmY2U4ZDRmYTAyNTc1ZCIsInJlcV9zaWduIjoiIiwicmVxX3NpZ25fcmVlIjoiYU8zNCs2dFdFakxuQzQzcU5LK1Z2eEQ2MmpmdVNUc2xFWWZrSDI0RXN2VT0iLCJyZWVfb3B0X2FiX2dyb3VwIjoiYW5kcm9pZF9yZWxlYXNlXzM5NjAifQ==",
  'sdk-version': "2",
  'session-tlb-tag': "sttt|1|7hPuEvAYsPlL-93VoIkbt__________Vmd3Jn5p1r1erbpwNFPT0fxQvYG6XQ8xi-Gb4nkc4Qtk=",
  'bd-ticket-guard-iteration-version': "3",
  'bd-ticket-guard-client-cert': "cHViLkJGVTAyYU9iUXFNR0JLYTUyT2lSOHZJbStEVHp3VjNJQlcreU9FN2hLYnBtQk9uTVF3VWNkMmFEMWorU3graDhxK1Z2dVdxZ01URytBVEJrQTZPdlBhZz0=",
  'bd-ticket-guard-static-sign': "MEUCIHia7MvwLfiDbefiXp2XtJSCuFxjEOWQdF0DIxVigQVSAiEA9uSuFzBqUOjxGHIQ5XQXAaNk5/JWJ2Jq0vuwcOCDYec=",
  'bd-ticket-guard-static-ts-sign': "ts.1.137c3af720a2c806de85ce5c2a07e71e97fde4b2c6d3517ebc17c03fe2e11c71c4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d",
  'x-tt-token': "00ee13ee12f018b0f94bfbddd5a0891bb7007cfce5cf4cf44efc52ca8ccfe66de8bc8ed72efdf10866049e328dfed522242f730482076f8eb8ea5b8617a1155e03f3e2a66de65200037044e154034785f07f53ba3087c91211a6781f7130e59512eb14215cc8bbdcb1d2664b305a05cd55424f08f70e4381be262521201a240f6de5d--0a490a2024e2a540d5655718241d8f9ba65b8db942da01575eaea432b6ab0769d15273e91220c56ae3f2a94d9069cc2214332c2c03c62bcd79e32d67147d6e7293fc4e52eccd18f6b4d309-3.0.3",
  'bd-ticket-guard-key-sign': "eabe3cb62871aba90717121c72c17cc5e64a8eec9cea77a8230abed75a14c588c4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d",
  'bd-ticket-guard-sec-ts': "#YOi0gC4G/BQSUTNi2B8YWvYey0Q1AKypLAMGZ3TT/RxivrCNLDQQgIoyUxr7",
  'passport-sdk-version': "60653",
  'x-vc-bdturing-sdk-version': "4.2.0.cn",
  'content-type': "application/json",
  'x-ss-stub': "A33592DDBE03F2B2DFC986A1E399D61D",
    'x-bd-content-encoding': "zstd","""  """
  'x-tt-store-region': "cn-hb",
  'x-tt-store-region-src': "uid",
  'x-tt-request-tag': "n=0;s=-1;p=0",
  'x-ss-dp': "1128",
  'x-tt-trace-id': "01-482872e60da0961404845a7c755a0468-482872e60da09614-00",
  'x-perseus': "RCRRRtFtfi0MyLg8hYln5iRPvDdMCibEFNPx4bX4e7+W/VTNsaKED7oAf7fsQQu2azbcSkcoyDmL4xomIo/9vqhk8T+bhHVtWW+Az3Qz1nrI2DFF3L3QrtpcPNlVMFUd4IdI0VzgWx5cKJIgG+xeuxS1PM2lM3JAUD2QhrGjHgMhaKtl0dLlSykRH3nFpDZiLW9iL74fPWp0BD3oIcQAPitVQCqgdthCJIQj9DmvWV5nRyIcW4Mx+oSSBFd1XVzOZriVJe4YaBjsjwM3T4qeO5bjyMYZTAEmZwKrR5skL2UVIXopMMXece4vhdtYMztF7khJ6gxbn0pr4+6yS8YpkGqRn1QwVJwR3YWYxpN/02k53zdxDBplY9IMSx6Rs+AJ4HRcdDPeleYbtmP5DdonpbzR2EBPWx9p9p27SvKOs2TeBum8iY7syeTkKY8UqOW1a/jPPzJBumPytKofOrZz50roTGv0k/JL75QejRqyK2jRwAsCvKv3bQ78zX8GBFj+OUprIkyUgvf/UzYhp/NbJvbsLRVpxzNfVbYRu2v31uB0AUcW4tZSK4d4J6X91I2kE415fiQ/HztKOYw5WdN0IV646DqBy6nSk1zDjVN+4CyLxOb011ZOrTVgXcujNTu2iZngRxptSKo9huCig3Z9V5am4N9gwCFpKr+oyw/LK4buO6H6GdFfOrQUAYrJhjag8VLyKPF3945P36mA7IlW8cXojg97NSJAjUza1drn3vZ+LK3Pc6RbKqQKmW3NQk80aqqwx9q36xarM6wbRIxzLb4i4pIKDaMtoJYUb6Ulu6IPTMOYt1+dDfYuvjL5tAFx95qHAHMr+30gx10x8iRZck9sRTHvUUB+LCqupfZylX4Xc143p1pVbx4kiuq3vyjDWJ7DvCqwQ5bd/4CPWmPx1aVtA5Utlmoe5dT=",
  'x-medusa': "y3KRaqfoukCO6T77TbiTAA5ENZThPQANHfj2mZy2A/S64vhSODWTRzpfAI0amAt0DzWUeMedXLTeNSRpi4b4Z6JMMmP7qDT7vjT/krTYX18PyJfb6W0E8voYgVj3CjDG8TXKFeNPU53A2J9QNCUsSK/gXN7EJCw4R5kXccTJIZM0UzcyO3QtKPLta3Kss5cqWcCVi9WT/3irVmqRu5x/ax3j1wGqzBb/1IXRupFxeqwXT+QjSiXB4RbhSxoKEKbLTuqu5h89hHPv1Q/Je6eVIMq58RS3a48u1Rqur6P1Jt6KZDgFInmhq7453EjsYLlGfmbFRdMH/lXWPKFaomAZpEXAHlZw/SEzourYFKayRZoXsSvun61Nv/qWZasr1QRGnhJ6zdUFm71/MdkaGY3XmsWndiEHXmOdxpDANi9d//svQP/7L0CaIQ==",
  'x-argus': "zHKRag==",
  'x-gorgon': "8404e0400000d999cdf0a9c24e8e2f886b4a077c629754128fa7",
  'x-helios': "yyuTdVsNH7go9EJW++ItNF5hj2ryVj+DD5VeYv9H6YVtcr87",
  'x-ladon': "uo4efA==",
  'x-khronos': "1787917004",
  'Cookie': "install_id=2838290851722867; ttreq=1$47a0b073ac09ab8209462cf23880862e9f1d564b; passport_csrf_token=a58a22bd61c446474955c8b4b450f4d7; passport_csrf_token_default=a58a22bd61c446474955c8b4b450f4d7; passport_mfa_token=CjYD%2Fx6jjKXK%2BkVauLqe50oON3cUU%2BtPMhtSMe9VtQSSZdyoI3Zf%2FXp6DENfozrklmIx8OGyGnUaSgo8AAAAAAAAAAAAAFDVmoacb9lMPUk3WmREPPX8m8QmS8qPoo1M1x6AFXu%2Bu8iE7JrhrHTUFZj75sxIvz%2BqEKjfmg4Y9rHRbCACIgEDNRqLTg%3D%3D; d_ticket=2bd63884283e3d66cc35e2c1f2e3501808c87; multi_sids=664563206062128%3Aee13ee12f018b0f94bfbddd5a0891bb7; odin_tt=187e4db6847e5cf9dad2ab39472449277ab723acfe571bc9a2cd5979b73b098a4102f0a351a46a46c653b447dfe7c203d6650de15a9fd87ce28daf05d73a61b1865ced1880c6446602e3ef74e986b196; passport_assist_user=Ck_pZBRDWE2Re04MLN64xA6QKJWaXLMua-dl_UThOeLhCcFB17R8_ca8mpaOpXzJNJD2GZiC52B3Gvc3vCsKCppbnL2O06csTkScfvnIeczsGkoKPAAAAAAAAAAAAABQ1fuY9pPhexX1Qbq0wJiyU6bCX3j93I6CAdrUw0l5MGIarOrZ4qgxBCPAzmloFWsjdxCt4JoOGImv1lQgASIBA3kO63s%3D; n_mh=9-mIeuD4wZnlYrrOvfzG3MuT6aQmCUtmr8FxV8Kl8xY; sid_guard=ee13ee12f018b0f94bfbddd5a0891bb7%7C1787914131%7C5184000%7CTue%2C+27-Oct-2026+10%3A48%3A51+GMT; uid_tt=7cdf61b12519e569df6b215420a9fa7d; uid_tt_ss=7cdf61b12519e569df6b215420a9fa7d; sid_tt=ee13ee12f018b0f94bfbddd5a0891bb7; sessionid=ee13ee12f018b0f94bfbddd5a0891bb7; sessionid_ss=ee13ee12f018b0f94bfbddd5a0891bb7; session_tlb_tag=sttt%7C1%7C7hPuEvAYsPlL-93VoIkbt__________Vmd3Jn5p1r1erbpwNFPT0fxQvYG6XQ8xi-Gb4nkc4Qtk%3D; is_staff_user=false; has_biz_token=false; store-region=cn-hb; store-region-src=uid; ticket_guard_has_set_public_key=1"

}
with open(r"C:\Users\Administrator\AppData\Roaming\Reqable\tmp\afa3e8e9-d260-4f60-b5dc-d4bf3e56e246", 'rb') as f:
    data = f.read()
response = requests.post(url, params=params, data=data, headers=headers)

print(response.text)


