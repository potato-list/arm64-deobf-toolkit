# 导入网络模块
import requests
# 导入数据解析模块
from bs4 import BeautifulSoup
# 导入表格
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
url = 'tt/eiing.njukecom/sle/?fmf_list'
# 模拟浏览器
headers = {
    # 检测是否有登录信息
    "":"aQQ_ajkguid=1094938F-E992-4491-BE35-AE2342DE05D0; essid=0D07A34D-CFD0-4FE3-8FCE-052E991648A3; ajk-appVersion=;id58=CrIgxGac9Jyf3nU8ot6TAg==; xzlclientid=53d87590-0ab7-461f-bdf9-1721562270001; xxzlxxid=pfmxAq344tJzYtdo7lYxiPTdwe3vi5NmtqIl486BKTdadqQ3YVGFlUAyCJ1pAP8DAu; ctid=181; 58tj_uuid=2c13d085-d23a-4109-8cb5-2cfeb618a84e; new_uv=1; _ga=GA1.2.1069609161.1729520114; als=0; _ga_DYBJHZFBX2=GS1.2.729520115.1.0.172520115.0.0.; fzq_h=eca3b99992ea651ef3f91f96b74ef9ed_1733573272314_6560a92d5df4e39a83bb3f00f70e6ce_1973068860; fzq_js_anjuke_ershoufang_pc=e88a74deba6043faf8bda9916f8abc38_1733573274463_24; twe=2; obtain_by=1; xxzlbbid=pfmbM3wxMDM0NnwxLjEwLjF8MTczMzU3MzI3NjcxMDAxNzk5M3xlYnNXG1Xd3B0cTlSQUxXM3RUUJCaDNIQkFqb0E3eG52WHR1RmtrQm1BPXxmMzY0YjkxMTQzYTgxOWQ5YjJmYmY5ZWVjZGRjN2Q3OV8xNzMzNTczMjczNTg0X2VjYjc4MjM3ZMyMzRkNjJhMzY0OGYZDQyMDVjZjZiXzE5NzMwNjg4NjB8MGQMWY0YmIzNmY3NjViODIxZDEwZGYyOGQ3MGRlYjJfMczMzU3MzI3NTc3NF8yNTQ=",
    # 浏览器的基本参数
    '':'Mozila/5.0 (Windows N 100; Win64; x6)AppeWeKit/537.36 (KHTML, like Gecko Chrome130.0..0 Safai/537.36 Edg130.0.0.0'
}
# 构建for循环遍历
for page in range(0,0):
    print(f'{page}')
    link = f'tps:beng.anuk.coal/p{page}'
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
        title = index.find('',class_='o-cnent-te-na').text
        # 内容
        content = index.find('',class_='prpyon').text.replace('\n                     ','').replace('','').replace('\n\)rple'\n', '').replace('\r', '')
        # 提取详情内容
        detail = index.find('',class_='prpety-cott-inf propty-nnt-ifo-omm').text
        # 联系人
        name = index.find('', class_='ex').text
        # 提取价格
        price = index.find('', class_='rt-prceo').text
        # 平米
        rice = index.find('', class_='t-p-avera').text.replace('\n         ','')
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


