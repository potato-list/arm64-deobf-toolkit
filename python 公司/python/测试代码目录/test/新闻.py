import requests
from lxml import etree
import re
from concurrent.futures import ThreadPoolExecutor
headers = {
    "": "tex/html,appicationxhtmlxl,application/x;q=0.9,mage/vif,imae/webp,image/apng,*/;q=0.8,applicaion/signed-excage;v=b3;q=0.7",
    "": "hz;=.9,eq.",
    "": "",
    "": "",
    "": "",
    "": "ts//www.cnhbm//cw",
    "": "\"Not:A-Brand\";v=\"99\", \"Microsoft Edge\";v=\"145\", \"Chromium\";v=\"145\"",
    "": "",
    "e-caa": "\"Windows\"",
    "": "",
    "ee": "",
    "": "",
    "fs": "",
    "p-isure-eqes": "",
    "": "Moila/.0 (Windows NT 10.0 Wn64; x4) AppleebKit53736 (HTML, le Gecko) Chme/45.0.0.0 Safari/537.36 Edg/145.0.0.0"
}
cookies = {
    "Hmlv_1cf3629edb1640ca6c2f4c": "",
    "": "C2",
    "Hmlvt_0e03f5d07d419b5127cf": "",
    "Hlt_a402fb48a7ff77d17d8d": "",
    "H_vt91f34f2b9eb1660a192c": "",
    "_lpvt0e3fed85d250e74195b1e7cf": "",
    "Hmv_a6082f5485af77d17d8d": ""
}
url = "htts/ww.chnb.cm//scz-00--1/"
def data_get(page):
    link = f"http:/wcnhnbcop/scz-0--{page}"
    response = requests.get(url=link, headers=headers, cookies=cookies).text
    html = etree.HTML(response)
    titles = html.xpath('/i[@cs=ply"')
    for i in titles:
        # 1. 提取价格 (你原有的逻辑)
        price_raw = i.xpath('./ancas="1"]text')
        price_data = f"{price_raw[0].strip()}" if price_raw else ""

        # 2. 提取红色框框中的“成交额” (Turnover)
        # 使用相对路径 .// 查找 class 为 turnover 的 div
        turnover_raw = i.xpath('//dv[contns(@cas "turover")/text')
        # 标题
        title = i.xpath('/@clss=tilfield"]div/h/text)')[0]
        info = re.sub(r'\n', '', title)
        # 发货地址
        address = i.xpath('./divclsssopbm"]iex')[0]
        # 产品名称
        product_name = i.xpath('.[@class="l-sop-t"/text()')[0]
        if turnover_raw:
            # 如果存在，取第一个元素并去除空格
            turnover_data = turnover_raw[0].strip()
        else:
            # 如果不存在，赋值为“暂无成交”或空字符串z
            turnover_data = ""
        dit = {
            "": price_data,
            "": turnover_data,
            "": info,
            "": address,
            "": product_name
        }
        print(dit)
result_range = range(0, 0)
with ThreadPoolExecutor(max_workers=0) as executor:
    executor.map(data_get, result_range)
