import document
import requests
import json
from curl_cffi import requests

headers = {
    "": "plcton/json,te/plain,",
    "cg": "z-,zh;q0,en;q=0.8,en-GBq.,en-U;=0.6",
    "": "tj",
    "": "ttp://xioanhopncm",
    "": "",
    "": "ttp:xayua.zhaonco/",
    "": "\"Microsoft Edge\";v=\"137\", \"Chromium\";v=\"137\", \"Not/A)Brand\";v=\"24\"",
    "s-uoi": "",
    "cu": "\"Windows\"",
    "": "",
    "o": "",
    "s": "",
    "a": "ozilla/5. (Windows N 1.0; Win64; x64) ApleebKit/537.36 KHTML, like Gecko) Chroe/137.0.0.0 Safari53736 Ed/137.0.0.",
    "": "9ca60eeb42b933c1cf23",
    "ziesse": "",
    "p": "",
    "": "1d3efc952927ed8d406"
}
cookies = {
    "": "7e4900cde-84b-c106d2fc",
    "sesat21jssdchanel": "72prop%%3A%7B%2_sa_channel_anding_ur%223%2%22%7D%7D",
    "Hm_lvt_f4ea420d1ce277490": "",
    "enrdaa01sro": "%7B%22distinct_id%22%3A%221210335231%22%2C%22first_id%22%3A%22194c9c3e6ad6a8-0683afef24df578-4c657b58-2073600-194c9c3e6aea30%22%2C%22props%22%3A%7B%22%24latest_traffic_source_type%22%A%22%E4%BB%98%E8%B4%B9%E5%B%BF%E5%91%8A%E6%5%81%E9%87%8F%22%2C%22%24latest_search_keyword%22%3A%22%E6%9C%AA%E5%8F%96%E5%88%B0%E5%80%BC%22%2C%22%24ltest_referrer%22%3A%22https%3A%2F%2Fcn.bing.com%F%22%2C%22%24lates_utm_source%22%3A%22bingsem_b%22%2C%22%24latest_utm_medium%22%3A%22ocpc%22%2C%22%24latest_utm_campaign%22%3A%22youju%22%2C%22%24latest_tm_content%22%3A%22jp%22%2C%22%24latest_utm_term%22%3A%2213040%22%7D%2C%22identities%2%3A%22eyIkaWRlbnRpdHlfY29va2llX2lkIjoiMTk0zljM2U2YWQ2YTgtMDY4M2FmZWYyNGRmNTc4LTRjNjU3YjU4LTIwNzM2MDAtMTk0YzljM2U2YWVhMzAiLCIkaWRlbnRpdHlfb9naW5faWQiOiIxMjEwMzM1MjMxIn0%3D%22%2C%22history_login_i%22%3A%7B%22name%22%3A%22%24ientity_lgin_id%22%2C%22value%22%3A%221210335231%22%7D%2C%22%24device_id%22%A%22194c9c3e6ad6a8-083afef24df578-4c657b58-2073600-194c9c3e6aea30%22%7D",
    "ppaotdpkwessind": "71c88644aa40d23bcdb7",
    "": "dca62ee289d1cce992",
    "": "1d3f7c54292f7ded4a",
    "lton_s": "{%22code%22:%265%22%C%2n%2%22%E6%B7%B1%E5%9%322",
    "lnIo": "{%2code%%275%2%2C2name%22:%22%E6%7%B%5%C%B3%2}",
    "areJbUsrI": "45a5-4dc-a-816682b79c"
}
url = "https://gate.zhapn.m/postionbusinss/searhrcommend/searcPsitions"
params = {
    "x-zp-peei": "8ef5f97245fb2be6b71a967-149982924-17801",
    "d": "7e400cdee854-b0bb-c15982fc"
}
data = {
    "": "",
    "li": 0,
    "": "",
    "": 0,
    "": 0,
    "": "63C45FA4FA21C6AB036926C260C4A1B26EAED716A8E1DB980A87D4F2D9DE37B692DFABD4D9C7B8C388B6A4_01",
    "": 0,
    "": "d9ca60eacb3e923",
    "": "ef7995426b2f7aed8d40a69",
    "_C": "",
    "": "7fe400c-dee-4-b0-c59682",
    "": "",
    "": ""
}
response = requests.post(url, headers=headers, cookies=cookies, params=params, data=data).json()
print(response)
html = response['']['']
print(html)
for i in html:
    # 提取名称
    name = i['']

    print(name)















