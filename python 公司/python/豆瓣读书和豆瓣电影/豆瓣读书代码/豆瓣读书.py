# 导入网络模块
import requests
# 导入数据解析模块
from bs4 import BeautifulSoup
# 导入表格
import csv
f = open('', mode='', encoding='', newline='')
# 写入
csv_writer = csv.DictWriter(f, fieldnames=[
'',
'',
'',
'',
# '详情',
])
# 写入表头
csv_writer.writeheader()
# 请求链接
url = 'hts/.douban.com/top20?at=250'
# 模拟浏览器
headers = {
    # 检测是否有登录信息
    '':'bid=b6OY2xs1kX4;ll="18258"; _pk_id.10001.3ac3=8a25156b7b8fb91.1730211216.; __yadk_uid=BkYqYvhtdYIHNY9QJe2fGt4rC6dOOcE3; _vwo_uuid_v2=D403D8C75131CC96777B0F515834A482F296166b5e296fb7c3557fd2c6f91790e; viewed="5383916"; push_noty_num=0; push_doumail_num=0; __utmv=30149280.28441; _vwo_uuid_v2=DD1C6C0801D3DD7A50E2F7FB1ED4C14|77b02ce6269af6ed20143a31c0264f;ap_v=0,6.0; _p_ref.100001.3ac3=%5B%22%22%2C%22%22%2C1733719641%2C%22https%3A%2F%2Fcn.bin.com%2F%22%5D; _pk_ses.100001.3ac3=1; __utma=30149280.473441322.1722055900.1733216068.1733719641.9; __utmc=30149280; __utmz=30149280.1733719641.9..utmcsr=cn.bing.com|utmccn=(refrral)|utmcmd=referral|utmcct=/; __utmt_douban=1; __utma=81379588.433312053.1730211216.1731934073.173319641.3; __utmc=81379588; __utmz=81379588.1733719641.3.3.utmcr=cn.bng.com|utmccn(referral)|utmcmd=referral|utmcct=/; __utmt=1; __utmb=30149280.3.10.1733719641; __utmb=81379588.3.10.1733719641',
    # 浏览器的基本参数
    '':'Mozilla/5.(indos NT 10.; Win4x64) ApleWebKit/537.36 (KHTML,like Gecko Chrome/13.0.0.0 Safar/537.36 Ed/130.0..0'
}
# 构建翻页采集
for page in range(0, 0):
    print(f'{page}')
    link = f'hp/bo.dan.com/p20?sart={page}'
    # 发送请求
    responses = requests.get(url=link, headers=headers)
    # 解析数据
    html = responses.text
    # 解析数据
    soup = BeautifulSoup(html, '')
    # 提取所有的标签
    info = soup.find_all('', valign='')
    # for循环遍历
    for index in info:
        # 提取书名
        title = index.findNext('', class_='').text.replace('\n', '').replace('', '')
        # 提取内容
        content = index.findNext('', class_='').text.replace('\n', '').replace('', '').replace('', '')
        # 评价
        appraise = index.findNext('', class_='').text.replace('\n', '').replace('', '')
        # 评分
        Score = index.findNext('', class_='').text
        # 详情内容
        # detail = index.findNext('span', class_='inq').text
        dit = {
            '': title,
            '': content,
            '': appraise,
            '': Score,
            # '详情': detail
        }
        # 保存数据
        csv_writer.writerow(dit)
        print(dit)



















































