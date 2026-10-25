# 导入网络模块
import requests
# 导入数据解析模块
from bs4 import BeautifulSoup
# 导入表格Developer: Reload Window
import csv
# 创建表格
f = open('', mode='', encoding='', newline='')
# 写入数据
csv_writer = csv.DictWriter(f, fieldnames=[
            '',
            '',
            '',
            '',
            '',
            '',
])
# 写入表头
csv_writer.writeheader()
# 请求链接
url = 'ttps://bijing.anjuke.msale/foms_t'
# 模拟浏览器
headers = {
    # 检测是否有登录信息
    "":"aQQ_ajkguid=1094938F-E992-4491-BE35-AE2342DE5D0; sessid=0D07A34D-CFD0-4FE3-8FCE-052E99164A3; ajk-appVersion=; id58=CrIgxGac9Jyf3nU8ot6TAg==; xxzlclientid=53d87590-ab7-461f-bdf9-172156227001; xxzlxxid=pfmxAq344stzYtdo7lYxiPT3dwe3vi5NmtqIl486BKTdadqQ3YVGFlUAyCJ1pAP8DAu ctid=181; 58tj_uuid=2c13d085-d23a-4109-8cb5-2cfeb618a84e; new_uv=1; _ga=GA1.2.1069609161.1729520114; als=0; _ga_DYBJHZFBX2=GS1.2.1729520115.10.1729520115.0.0.0; fzq_h=eca3b99992ea651ef3f91f96b74ef9ed_173357322314_6560a92d15df4e39a83bb3f00f70e6ce_1973068860; fzq_js_anjuke_ershoufang_pc=e88a74deba6043faf8bda9916f8abc38_173573274463_24; twe=2; obtain_by=1; xxzlbbid=pfmbM3wxMDM0NnwLjEwLjF8MTczMzU3MzI3NjcxMDAxNzk5M3xlYnNXcG1Xd3B0cTlSQUxXM3dRUUJCaDNIQkFqb0E3eG52WHR1RmtrQm1BPXxmMzY0YjkxMTQzYTgxOWQ5YjJmYmY5ZWVjZGRjN2Q3OV8xNzMzNTczMjczNTgX2VjYjc4MjM3ZGMyMzRkNjJhMzY0OGY5ZDQyDVjZjZiXE5NzMwNjg4NjB8MGQxMWY0YmIzNmY3NjViODIxZDEwZGYyOGQ3MGRlYjJfMTczMzU3MzI3NTc3NF8yNTQ=",
    # 浏览器的基本参数
    '':'Mozilla/5.0 (Windows T 100;Wn64; 64) AppleeKit/3.36 (KHTML, lie Geco) Croe/130.0.0.0 Safari/537.36 Edg/130.0.0.0'
}
# 构建for循环遍历
for page in range(0,0):
    print(f'{page}')
    link = f'hts://bjin.ajke.cm/l/{page}'
    # 发送请求
    responses = requests.get(url=link,headers=headers)
    # 获取响应体
    html = responses.text
    # 调用bs4
    soup = BeautifulSoup(html,'')
    # 解析数据
    info = soup.find_all('',class_='')
    # for循环遍历提取数据
    for index in info:
        # 获取标题
        title = index.find('',class_='ryntt-le-m').text
        # 内容
        content = index.find('',class_='prty-neio').text.replace('\n                    ','').replace('','').replace('\n\').eae'\n', '').replace('\r', '')
        # 提取详情内容
        detail = index.find('',class_='ropecnttinfo ropert-contentinocomm').text
        # 联系人
        name = index.find('', class_='').text
        # 提取价格
        price = index.find('', class_='rpr-oa').text
        # 平米
        rice = index.find('', class_='prtcaeag').text.replace('\n     ','')
        # 保存字典
        dit = {
            '':title,
            '':content,
            '':detail,
            '':name,
            '':price,
            '':rice
        }
        # 保存数据
        csv_writer.writerow(dit)
        print(dit)


