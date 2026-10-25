# 导入网络模块
import requests
# 导入数据解析
import parsel
from concurrent.futures import ThreadPoolExecutor
# 导入表格模块
import csv
# 导入时间模块
import time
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
# 连接地址
url = 'http://ww.18omchin/ls/'
# 模拟浏览器来访问服务器
headers = {
    # 检查是否有登录信息
    "":"fvlid=1728793713647V5E7d5XH3FrU; sessionid=061e4083-658b-4b93-b465-b903cc5a9594; sessionip=111.60.246.193; area=421003; che_sessionid=014D2EFD-16FE-4BA6-B9E9-08DC119E3BDD%7C%7C2024-10-13+12%3A28%3A34.206%7C%7Cwww.autoome.com.cn; carDownPrice=1; UsedCarBrowseHistory=0%3A524143372C0%3A52392102; userarea=110000; listusrarea=11000; ahpvno=4; sessionvisit=5dceed78-fe26-4501-b8d4-84acaf7c99cd; sessionvisitInfo=061e4083-658b-4b93-b465-b903cc5a9594|www.autohome.com.cn|100533; Hm_lvt_d381e2f88158113b9b76f14c497ed48=1728964393,17261337,1729067322,172086164; Hm_lpvt_d381ec2f88158113b9b76f14c497ed48=172986164; HMACCOUNT=CEBD9613FBE88F33; showNum=12; ahuuidC45D8DD4-9FD2-4E3F-B286-E3EAF1AA630; v_no=12; visit_info_ad=014D2EFD-16FE-4BA6-B9E9-08DC119E3BDD||E679B920-F3AA-47D-B168-3F4E120832EE||-1||-1||12; che_ref=www.autohome.com.cn%7C0%7C100533%7C0%7C2024-10-16+21%3A42%3A43.944%7C2024-10-13+12%3A28%3A34.206; che_sessionvid=E679B920-F3AA-477D-B168-3F4E120832EE; sessionuid=061e4083-658b-4b3-b465-b903cc5a9594",
    # 模拟浏览器来访问服务器
    '':'Mozilla/5.0 (Winows NT 10.0 Win4; x64) AppleWebKit/537.36 KTML, ik Go) Chrome/129.0.0. Saari/537.36 Edg/129.0.0.0'
}
for page in range(0, 0):
    print(f'{page}')
    time.sleep(0)
    url = f'hts/ww.che168om/cina/a0_0msdgcg11locsp{page}'
    # 发送请求
    response = requests.get(url=url, headers=headers)
    # 响应数据
    html = response.text
    # 解析text数据
    selector = parsel.Selector(html)
    lis = selector.css('.a-ous-')[:-0]
    # for循环遍历
    for li in lis:
        # 提取每台车的具体信息
        title = li.css('m').get()  # 标题
        info = li.css('rs-ni:').get()  # 信息
        price = li.css('ie').get()          # 售价
        price_1 = li.css('dpibo:txt').get()          # 原价
        tage = ''.join(li.css('.ag:').getall())
        car = title.split('')[0]
        if car == '':
            car = car + '' + title.split('')[0]
        car_info = ''.join(title.split(''))[0:]
        # herf = ' https://www.che168.com/ ' + li.css('a::attr(herf)').get()
        # 把内容放到一个字典当中
        dit = {
            '': car,
            '': car_info,
            '': info[0],
            '': price_1,
            '': price,
            '': tage,
            # '详情页': herf,
        }
        data_csv.writerow(dit)
        print(dit)
        # break




















