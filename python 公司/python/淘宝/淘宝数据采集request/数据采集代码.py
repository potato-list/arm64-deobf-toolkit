# 导入requests库，用于发送HTTP请求
import requests
# 导入哈希
import hashlib
# 导入json
import json
# 导入正则
import re
# 导入表格
import csv
import threading
# 创建表格
f = open('', mode='', encoding='', newline='')
# 写入数据
data_csv = csv.DictWriter(f, fieldnames=[
'',
'',
'',
'',
'',
'',
])
# 写入表头
data_csv.writeheader()
# 构建加密
MD5 = hashlib.md5()
# 加密值
em = '5e80a461281bfdcea706'
# 时间戳
eE = '1'
# 固定值
eS = ''
# 重要处理参数
ep = '{appId":"345","params":"{\\"device\\":\\"HMA-AL00\\",\\"isBeta\\":\\"false\\",\\"grayHair\\":\\"false\\",\\"from\\":\\"nt_history\\",\\"brand\\":\\"HUAWEI\\",\\"info\\":\\"wifi\\",\\"indx\\":\\"4\\",\\"rainbow\\":\\"\\",\\"schemaType\\":\\"auction\\",\\"elderHome\\":\\"false\\",\\"isEnterSrpSearch\\":\\"true\\",\\"newSearch\\":\\"false\\",\\"network\\":\\"wifi\\",\\"sbtype\\":\\"\\",\\"hasPreposeFilter\\":\\"alse\\",\\"prepositionVersion\\":\\"v2\\",\\"client_os\\":\\"Android\\",\\"gpsEnabled\\":\\"false\\",\\"searchDoorFrom\\":\\"srp\\",\\"debug_rerankNewOpenCard\\":\\"false\\",\\"homePageVersion\\":\\"v7\\",\\"searchElderHomeOpen\\":\\"false\\"\\"search_action\\":\\"initiative\\",\\"sugg\\":\\"_4_1\\",\\"sversion\\":\\"13.6\\",\\"stle\\":\\"list\\",\\"ttid\\":\\"600000@taobao_pc_10.7.0\\",\\"needTabs\\":\\"true\\",\\"areaCoe\\":\\"N\\",\\"vm\\":\\"nw\\",\\"countryNum\\":\\"156\\",\\"m\\":\\"pc\\",\\"page\\":2,\\"n\\":48,\\"q\\":\\"%E6%97%B6%E7%A9%BA%E7%8C%8E%E4BA%BA%E6%88%90%E5%93%81%E5%8F%B7\\",\\"qSurce\\":\\"url\\",\\"pageSource\\":\\"a21bo.jianhua/a.201856.d13\\",\\"tab\\":\\"all\\",\\"pageSize\\":\\"48\\",\\"totalPage\\":\\"15\\",\\"totalResults\\":\\"690\\",\\"sourcS\\":\\"0\\",\\"sort\\":\\"_coefp\\",\\"bcoffset\\":\\"-6\\",\\"ntoffset\\":\\"10\\",\\"filterTag\\":\\"\\",\\"service\\":\\"\\",\\"prop\\":\\"\\",\\"loc\\":\\"\\",\\"start_price\\":null,\\"end_price\\":null,\\"startPrice\\":null,\\"endPrice\\":null,\\"categorp\\":\\"\\",\\"ha3Kvpairs\\":null,\\"myCNA\\":\\"jDwWIBCRBTACAW889mm/JgY9\\"}"}'
# 拼接参数
sign = em + "" + eE + "" + eS + "" + ep
# 构建utf-8
MD5.update(sign.encode(''))
# 获取加密
sign = MD5.hexdigest()
# 加密参数
li = {
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "sES": "",
    "": "",
    "": "",
    "": "",
    "sros": "",
    "orsn": "",
    "": "",
    "": "",
    "": "",
    "degranwped": "",
    "": "",
    "ahEHmen": "",
    "c": "",
    "": "",
    "": "",
    "": "",
    "": "0tobao_70",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": 0,
    "": 0,
    "": "%E9B6%E7%A%BA%E7%8C%8E%E4%A%BAE6889E5%9381%E5%8F",
    "": "",
    "": "21nha/20185.d",
    "": "",
    "": 0,
    "": 0,
    "": 0,
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": None,
    "": None,
    "": None,
    "": None,
    "": None,
    "": None,
    "": None,
    "": "",
    "": None,
    "": "jWRTACW88m/g"
}
print(sign)
# 设置请求的URL
url = "ttps://hapi.m.taoaocom/5mto.relatinrecomend.wieessrecommedrecommend2.0/"
# 设置请求头，模拟浏览器请求
headers = {
    "": "",
    "aa": "-N,zh;q.,en;q=0.8,e-Gq=.7,e-;q=0.6",
    "": "https://staobao.com/searchcommend=all&ie=utf8&intiative_id=tbindexz_20170306&page=3&preLoadOrgin=https%3A%2F%2Fwww.taobao.com&q=%E6%97%B6%E7%A9%BA%E7%8C%8E4%BA%BA%6%88%90%E5%93%81%E5%8F%B7&search_ype=item&sourceId=tb.ine&sp=a21bo.jianhua%2Fa.201856.d13&ssid=5-e&tab=all",
    "": "\"Not A(Brand\";v=\"8\", \"Chromium\";v=\"132\", \"Microsoft Edge\";v=\"132\"",
    "-l": "",
    "shao": "\"Windows\"",
    "": "",
    "h": "",
    "": "",
    "": "Mzilla/5.0 Widows N 10.0; Win64; x64) AppleWebit/537.36 (KHTML,lieGeko) Chrome/132.0.0.0 Safari/537.36Ed/32.0.0."
}
# 设置请求的Cookies
cookies = {
    "": "",
    "": "6b561efb5efa5b32ef",
    "": "5afe94e1ff8b5674bd",
    "": "brhQ%3D",
    "": "",
    "": "DICA88mmJg",
    "": "",
    "s": "",
    "": "",
    "": "",
    "": "eyJoaWQiOjQxODxzcNDUsInNIjoiZmM3NTljZmYIzM2EOTNiOTkyMDdjNWFlYTQzZTYiCJzaXRlIjowLCJ0b2tlbiI6IF2RE1lSE9c1VYUFzdHlFVNfbjhnIn0",
    "": "",
    "": "F%BgJXjuUwJ6WNvokPmkn6ZzIBDMm3mb",
    "": "",
    "": "",
    "": "21dad994121d1ab2b557",
    "mo_tied_dec": "",
    "": "50a7461f51b4369de786_173760852",
    "": "14c825585cca725c6c3",
    "m": "",
    "": "4",
    "": "",
    "": "VyE4%3D",
    "": "",
    "": "",
    "": "",
    "": "UI%BIUmblmTBwXcQNuhdBlxr%2F%2BIHyd8%3",
    "": "",
    "hvski": "1",
    "": "E100ORJocJFn5w%2BGf9WHjmIeKqnXrQTc1Yt8Xb7u3YGUpW5nCFfRNq8elY29DKuSQf1CfPepAM%2BZiTbhwTZASwHNHevAPu8nAMZNkLN7OJhIg6VmuMOUxTn",
    "": "bd4d94a1d1b66ab7e",
    "3_": "",
    "": "4",
    "": "cookie1=UoYdWtdK48RnA%3D%3D&cookie15=V32FPkk%2w0dUvg3%Dpas=&cooie21=W5iHLLyFeDV1cfTOQA%3D%3D&cooi16=U%2GCWk%274Mx5tgzv3dWpnhjPaQ%3D%3D&eistShop=true",
    "": "n2=F5RASpnsHF4N9U%3Did=Vy0bQrlEjhQ%3D3Dvt=F8dD2EwFJuQX7Vo4d6E%3D&lg2=Vq8l2BKCL3%2F65%DD",
    "": "",
    "": "a7",
    "": "Mz4D4wD",
    "": "nk4=0%40Y4L5jNfq9p1zCU1wRFnWui9uw%3D%3d4=%40XVEP%2FhbyF31oIXCYwfIOen6Zi",
    "": "It",
    "": "7b2274223a31373337373832340302c22733b32223a226165313832339313064333837326664222c2617365727665723b3322322307c43507a6f30627747454e2f2f6f7537352f2f2f2f277561444451784f446b784da63334e445537d54434377532332f52f2f2f2f842227d",
    "": "gVSsNZZ5nfcs2HVc-2eNXZ_jQtflJrr1x9AEtnZHhK9Mw6lGCy0Sh7BG6CB6cygSEdfsLc7IRwGn6cNJPz4uWInYYa7rrU4F4SnAY0nUev5kpkPz4uWTWdxVp7SwNKCJtLovDFLvJ9dHhcHOMEpLdKpq6qnOMJ6ptKutkcLTvXM3IKvDsBLdKApBnLtgjDWhPOGCR_gngL3BB9OmnAXoY6NOgqDmIBCFsBB6PUM96QT3d9g5X6WAbGY3SV-cLa1fks4r-h6AWhpPIliBOQFcpS43qOOLM6dxFHxW9sX1UI9RxiVFhpAME_3N0J6bwTf2m9OCy1aKG3YNNdU_BrpLKhVKNzTSDyGEsZB8kh1FwunBvEIPL0R5Km3jdUmXdQyQdq00iImd3ldAyT9KdTUdJGOoFpHdQyQdq0DWpv6UJwI6Zf..",
    "": "BIaGan_8HQ4J67r8mOWi158qhJzcPUCdmGcaNHMsFgS-_8K5"
}
# 设置请求参数
params = {
    "": "",  # 可能是JavaScript版本
    "": "",  # 应用密钥
    "": eE,  # 可能是时间戳
    "": sign,  # 请求签名
    "": "mtop.reationreommndierecome.recomen",  # API名称
    "": "",  # API版本
    "": "",  # 超时时间（毫秒）
    "": "",  # 请求类型为JSONP
    "": "",  # 数据类型为JSONP
    "": "",  # JSONP回调函数名
    "": ep  # 具体请求数据
}
# 构建翻页
for page in range(0, 0):
    link = f'htts://s.taoba.com/searh?cmmndll&ieutf8&initiative_id=tindxz_0170306&pge={page}&preLoadOrigin=https%3A%2F%2Fww.taobao.comq=%E6%97%B6%E7%A9%BA%E7%8C%8%E4BA%BA%E6%88%90%5%93%81%E5%8F%B7&search_typ=item&sourceId=tb.index&sp=a21bo.jianhua%2Fa.201856d13&sid=s5-e&tab=ll'
    params[''] = sign
    # 发送GET请求
    response = requests.get(url, headers=headers, cookies=cookies, params=params)
    # 获取响应数据据
    html = response.text
    # print(html)
    # 正则取值
    list = re.findall('\d+\((', html)[0][:-0]
    # 转换为json数据
    json_data = json.loads(list)
    # 键值对取值
    info = json_data['']['']
    # for循环
    for i in info:
        # 提取标题
        title = i[''].replace('saa', '').replace('', '')
        # 提取店铺
        showpk = i['']
        # 发货地点
        sp = i['']
        # 购买人数
        buycount = i['']
        # 价格
        price = i['']
        # 提取图片链接
        img = i['']
        dit = {
            '': title,
            '': showpk,
            '': sp,
            '': buycount,
            '': price,
            '': img,
        }
        # 保存数据
        data_csv.writerow(dit)
        print(dit)






























