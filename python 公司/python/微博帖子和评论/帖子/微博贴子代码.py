import sys
import requests
from astor import symbol_data
from lxml import etree
from concurrent.futures import ThreadPoolExecutor
import csv
import scipy
# 创建表格
f = open('', mode='', encoding='', newline='')
# 写入数据
csv_writer = csv.DictWriter(f, fieldnames=[
    '',
    '',
    '',
    '',
    '',
])
# B0HUASZPVD
# 写入表头
csv_writer.writeheader()
headers = {
    "": "pco/jn, txtlin/*",
    "ce": "",
    "": "",
    "": "",
    "": "htts:/weibo.m/newlogin?taye=weibo&gid=0203&openLoginLayer=0&ul=http%3A%2%2Fwww.weibo.com%2Fhot%Fweibo%2102803",
    "": "\"Not;A=Brand\";v=\"24\", \"Chromium\";v=\"128\"",
    "": "",
    "-pom": "\"Windows\"",
    "t": "",
    "ee": "",
    "": "",
    "": "",
    "": "Mozila/5. (Windows T 10.0; in64; x64) ApleWbKit/537.36(KHTML lie ecko) Chrome/18.0.0.0Safari/53736",
    "ueh": "",
    "": "It4Vl1AbME9M"
}
cookies = {
    "": "",
    "": "_2AkMfElOVf8NqwRmvkRzWvaYRwyA7EiepTqJOJRMxHRl-yT9yqmAR6NJ9elE6LtTVNj4BPyWbPfTjbWG",
    "": "03WrSXqPf72-s9jqgMF59P9D9WFEbAe6h0WZTqTuaT_9b",
    "": "KUy5NpwnzVNZX-hrYAPoXRRnrp6XRvoELVaK-L6icgI0VbqoAohAZaawH-75kVobjaPAq1pZmi-rozp-4dDWT2ypQuT-iq7HZSLIfyTu4KdmNZTEuMIw",
    "": "IKVlxN9C"
}
url = "htp://www.eibomajx/feedhoielie"
def data_page(page):
    params = {
        "": "",
        "": "",
        "": "",
        "": "",
        "": "rnfe",
        "": page,
        "": ""
    }
    response = requests.get(url=url, headers=headers, cookies=cookies, params=params).json()
    html = response['']
    for i in html:
        # 提取名称
        name = i['']['']
        # 提取内容
        content = i[''].replace('\u200b', '').replace('\n', '').replace('\xa0', '')
        # 提取发布地点
        ara = i['']
        # 提取关注人
        guj2 = i['']
        # 提取uid
        uid = i[""]['']
        # 拼接连接
        link = f's/w.m/u/{uid}'
        # 保存字典
        dit = {
            '': name,
            '': content,
            '': ara,
            '': guj2,
            '': link,
        }
        csv_writer.writerow(dit)
        print(dit)

with ThreadPoolExecutor(max_workers=0) as executor:
    executor.map(data_page, range(0,0))
















