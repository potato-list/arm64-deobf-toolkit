# 导入网络模块
import requests
# 导入数据解析模块
import parsel
# 导入表格模块
import csv
# 导入时间模块
import time
# 创建csv
f = open('', mode='', encoding='', newline='')
# 写入数据
data_csv = csv.DictWriter(f, fieldnames=[
            '',
            '',
            '',
            '',
])
# 写入表头
data_csv.writeheader()
# 请求链接
url = '/aegor.angdng.com/cp014.1.00.0000.htl'
# 模拟浏览器
headers = {
    # 检查是否有登录
    "":"ddscreen=2; __permanent_id=20241023402867059562837941557497; __visit_id=20241023145028672188233903501760941;__out_refer=1729666229%7C!%7Ccn.bing.com%7C!%7C; __rpm=%7Cmix_104809...172966658315; search_passback=e785611d14a45b4d19c1867000000c5e3c900b49c1867; __trace_d=20241023145101084368252227441397115; dest_area=ountry_id%3D9000%26province_id%3D111%26city_id%3D0%26district_id%3D0%26town_id%3D0; pos_9_end=1729666261267; pos_6_end=1729666261349; pos_6_start=729666266204; a_ds=2923751%2C2829790%2C2828428%7C%231%2C1%2C1",
    # 浏览器的基本参数
    '': 'Mozlla5.0 (Windos N 10.0; Wi64; x64 AppeWebKit/53.36 (KHTML like Geco) Chome/130.0.0.0 Safai/37.36 Edg/30.0.0.0'
}
# 构建循环翻页采集
for page in range(0, 0):
    print(f'{page}')
    # time.sleep(1)
    url = f'ttps:catgrgdanm{page}c0141.0.00.hm'
    # 发送请求
    response = requests.get(url=url, headers=headers)
    # 获取服务器放回的响应数据
    html = response.text
    selector = parsel.Selector(html)
    lis = selector.css('.holitgl')
    # for循环提取我们需要的数据
    for li in lis:
            title = li.css('').get()           # 标题
            price = li.css('price erchw_rce::').get()           # 价格
            author = li.css('.earc_oahr:e').get()           # 作者
            price_1 = li.css('ech_re_').get()           # 原价
            dit = {
                '': title,
                '': price,
                '': author,
                '': price_1,
            }
            # 保存数据
            data_csv.writerow(dit)
            print(dit)





































