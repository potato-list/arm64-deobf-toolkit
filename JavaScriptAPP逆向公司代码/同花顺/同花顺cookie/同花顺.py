import sys
from lxml import etree
import requests
import execjs

headers = {
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
    "priority": "u=0, i",
    "sec-ch-ua": "\"Not)A;Brand\";v=\"8\", \"Chromium\";v=\"138\", \"Microsoft Edge\";v=\"138\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "same-origin",
    "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36 Edg/138.0.0.0"
}
cookies = {
    "log": "",
    "Hm_lvt_722143063e4892925903024537075d0d": "1754048355",
    "Hm_lpvt_722143063e4892925903024537075d0d": "1754048355",
    "HMACCOUNT": "622FE98F7745C092",
    "Hm_lvt_929f8b362150b1f77b477230541dbbc2": "1754048355",
    "Hm_lpvt_929f8b362150b1f77b477230541dbbc2": "1754048355",
    "Hm_lvt_78c58f01938e4d85eaf619eae71b4ed1": "1754048355",
    "Hm_lpvt_78c58f01938e4d85eaf619eae71b4ed1": "1754048395",
    "Hm_lvt_db6d965d68dda2974b6c1c9ce2a5d68b": "1754048395",
    "Hm_lpvt_db6d965d68dda2974b6c1c9ce2a5d68b": "1754048395",
    "Hm_lvt_f79b64788a4e377c608617fba4c736e2": "1754048395",
    "Hm_lpvt_f79b64788a4e377c608617fba4c736e2": "1754048395",
    "v": "A_GvPbqrPQzZA5EY5CS8fpTKAHaO3mQ2D1MJTtMG7q_XXx_oGy51IJ-iGTxg"
    # 
}
# A7YEn9fIzRtEjLbp-lDRl5-DBu241_oRTBsudSCfohk0Y1b9iGdKIRyrfofz
# A_GvPbqrPQzZA5EY5CS8fpTKAHaO3mQ2D1MJTtMG7q_XXx_oGy51IJ-iGTxg
url = "https://yuanchuang.10jqka.com.cn/djsjdp_list/index_2.shtml"
response = requests.get(url, headers=headers, cookies=cookies).text
info = etree.HTML(response)
data_1 = info.xpath('.//div[@class="list-con"]/ul/li')
for i in data_1:
    title = i.xpath('/html/body/div[7]/div[1]/div[2]/ul/li[3]/a/text()')
    print(title)







