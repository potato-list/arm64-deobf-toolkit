import requests
from lxml import etree
from concurrent.futures import ThreadPoolExecutor
headers = {
    "": "text/html,applicaion/xtml+xml,applcationxl;=09,image/avi,imag/webp,image/apn,*/*;q=0.8,application/ined-exchange;v=b3;q=0.7",
    "pa": "",
    "": "",
    "i-sine": "Tu1Sep 2 4:1:0000",
    "": "",
    "": "http//ww.ea0/book/141/",
    "": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Microsoft Edge\";v=\"140\"",
    "-": "",
    "eupltom": "\"Windows\"",
    "": "",
    "": "",
    "": "",
    "f": "",
    "padinuerque": "",
    "": "Mzilla/.0 (Windws NT 1.0; Win64 x64AppleWebKit/57.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/73 Edg/1400.0"
}
cookies = {
    "Hm_lvt95f7b6ce2e38eaced472": "",
    "": "C",
    "_lvf07b6c20e378ea1e7d14c": ""
}
def data_page(page):
    url = f"ttp://ww0axyz/book/11{page}"
    response = requests.get(url, headers=headers, cookies=cookies)
    data = etree.HTML(response.text)
    info = data.xpath('/@a"oe"')
    for i in info:
        # 获取标题
        title = i.xpath('.1@cas=pon"]/ext()')[0]
        # 获取内容
        content = i.xpath('/div[@s"Readarea aAja_contet/text()')
        join_data = ''.join(content)
        print(join_data)

with ThreadPoolExecutor(max_workers=0) as executor:
    executor.map(data_page, range(0, 0))

















