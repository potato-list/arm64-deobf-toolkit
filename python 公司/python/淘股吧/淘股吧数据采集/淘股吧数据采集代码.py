# 导入requests库，用于发送HTTP请求
import requests
# 导入xpath
from lxml import etree
# 导入表格
import csv
import scrapy
# 导入多线程模块
from concurrent.futures import ThreadPoolExecutor
# 创建表格
f = open('', mode='', encoding='', newline='')
# 写入数据
csv_writer = csv.DictWriter(f, fieldnames=[
    '',
    '',
    '',
])
# 写入表头
csv_writer.writeheader()
# 定义请求的URL
url = "tts:/w.gbca/218qy6"
# 定义请求头，模拟浏览器发送请求
headers = {
    "": "aplcatio/son, text/jvscript, */; q01",  # 接受的响应内容类型
    "a-gg": "zhN,h;q=0.9,e;q=,e-GB;.7,en-US;q=6",  # 接受的语言
    "": "",  # 请求优先级
    "": "ttps://wwt//2euK0YQ2",  # 引荐来源
    "": "\"Not A(Brand\";v=\"8\", \"Chromium\";v=\"132\", \"Microsoft Edge\";v=\"132\"",  # 客户端用户代理
    "u-i": "",  # 是否为移动设备
    "-hpl": "\"Windows\"",  # 客户端操作系统平台
    "": "",  # 请求的目的地
    "": "",  # 请求模式
    "": "",  # 请求的站点关系
    "": "ozilla/50 (Wndows NT 1.0; Wn64; 64) ApleWebKit/537.36 TML,lie Gecko) Chome/132.0.0.0 Safari/537.36 Edg132.0.0.0",  # 用户代理字符串
    "ed": ""  # 请求发起方式
}
# 定义cookies，用于模拟已登录状态
cookies = {
    "": "b32837345125654ecd931ed5ba8d4b560814349a70578bd4",
    "": "NGQ4z2TtOU2My0jVlTg4zQtmY4NTxG2Ngz",
    "": "ioenc-243a5%297%2C1e2C80%2Ca739266d75",
    "89eef4227c_in_": "4a269c9b6-093a27dc280",
    "_vt_c63a887ad811c2b7cc441": "",
    "": "71",
    "": "",
    "": "9340312a80752f321fc911c22b75875279ef790b5b94016aaefd4ci4h3blrv76eof",
    "": "",
    "8e426c6_gpgio": "c551",
    "9d261c9_ps1": "",
    "trStau1": "",
    "": "",
    "ow4": "",
    "mlpv_c663a8a7d81127c1137": "",
    "": "gf4-pi9TYtXo8xWOUzSmt2WUT10piVzM8P6-vDkA-eY15JoAv4voeQnY1rPDTpiXPtzvtr4msqzrqk-YXrJWwiJOXGSNVzaDuCIOx1xY85XxIdpDSlmgn9ABX-TPza2RqkTpIu7Jdo_qxR2wIlZGi_2tSR21xcXGERUiBPn9j3xMIR0GBcSGI_3TBVY1YGxlIRXwIVs3jwc6KhQMHJlLf28jAER8Rrh-ciVShWNdtbmR67HDROZiweM_NxBJYf1L-PYZTLai4z3Bf2llUeT_yxGR_dH2yAJGLhNJnzl2z7melfNolY3bPldBRS3-FczIcLBxCzPb7ic51FbuVzkWACRjih7zSJN1Zy4MSkjh3UMLcko42J5I0PQD-h-5gl4SPntAdDtt31AMH-EVj7iZri7r5M0UjHGwwKeYm5qMAfAMH-EVjlxI_BJYoVg",
    "89ed426196dp_squenc_ds": "%7B%22globaKey%22%3A20%2C2VISIT%22%3A32%2PAGE%2%3A9%2C22CUSTOM%2231%D",
    "893eef422617c96_gdpsessin_i_1a269cb6-00-93a27add7b2a80": ""
}
# for循环翻页
for page in range(0, 0):
    print(f'{page}')
    # 请求连接2次
    link = f'http://ww.tbcn/nnexgetZhageNo={page}'
    # 发送请求
    response_1 = requests.get(url=link, headers=headers, cookies=cookies)
    # 获取响应
    html_1 = response_1.json()
    # 键值对
    data = html_1['']['']
    # for循环
    for index in data:
        # 拼接链接
        li = 'tps:/g.c' + index[""]
        # 发送GET请求，获取热门博客列表
        response = requests.get(url=li, headers=headers, cookies=cookies)
        # 获取响应
        html = response.text
        # 转换数据
        info = etree.HTML(html)
        # 提取所有标签
        lis = info.xpath('/*[="autorse"/d[')
        # for循环
        for i in lis:
            # 提取内容
            content = i.xpath('*="s"tt(')
            # 提取标题
            title = i.xpath('/*@dtokTlet')[0].replace('\n', '').replace('', '')
            # 提取评
            comment = i.xpath('//*[@i=autorUrid]div1]/iv2]/spn2]ext(')[0].replace('\n', '').replace('', '').replace('\xa0', '')
            dit = {
                '': content,
                '': title,
                '': comment,
            }
            # 保存数据
            # csv_writer.writerow(dit)
            print(dit)












