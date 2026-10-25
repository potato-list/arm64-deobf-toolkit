# 导入网络模块
import requests
# 导入数据解析
import parsel
# 导入表格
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
])
# 写入表头
data_csv.writeheader()
# 链接地址
url = ' https://p.qnar.om/dayrip/list.htm?region=%E58C%97%E4%BA%AC&from=mldaytrip_city&eyword=&sgNames=&page=1subject=&tgCode=&tagType= '
# 模拟浏览器来访问服务器
headers = {
    # 检测是否有登录信息
    '': 'QN1=00013a0034fc666d3908c293; qunar-assist={%22version%22:%2220211215173359.925%22%2C%22show%22:false%2C%22audio%22:false%2C%22speed%22:%22middle%22%2C%22zomm%22:1%2C%22cursor%22:false%2C%22pointer%22:false%2C%22bigtext%22:false%2C%22overead%22:false%2C%22readscreen22:false%2C%22theme%22:%22default%22}; QN205=s%3Dbing; QN277=s%3Dbing; csrfToken=WT1tbNoKxrjYst61WTYDeBATf284NoVC; QN300=common.qunarzz.com; QN269=D8AEA330902811EF895D5AAED0135406; _i=VInJOUJJr6wCY0r1MXdZZamSJM7q; _vi=G68vrcp4GJtbKokezR5cNIRKTIW_rfjnuMKGfVmTMjw83wIz3kNHocUkfvtPQ1jsCJVi4AYCfj_A68jYDdBprIpFGV6VxC2LgcZlDNEi0nGCAMwZWC9_VBn3TMZ6OPqT07qDhmxa2KigxrP9O0yCY1M85esPyjiuM0viE2wvQMzL; fid=086730a8-5cf8-40d3-8151-360467a9ac9; QN99=7177; QN57=17295690699920.8362625068954246; QunarGlobal=10.80.126.68_56f09d1b_1926a97faa8_1823|172959072148; QN48=tc_cdfdda0e53648d0e_192b259a495_73e3; RT=s=1729569089730&r=https%3A%2F%2Ftrain.qunar.com%2F; QN71="MTExLjYwLjI0Ni4xOTM65YyX5LqsOjE="; QN267=019152651345b82ef0b; QN58=1729569069992%7C1729569182003%7C5; ariaDefaultTheme=undefined; QN271=f4eff0b1-83b5-43c9-af97-1806dbfc2ded; JSSSIONID=B3ACCE11CF3BCE44B3CF78511705BEEB; __qt=v1%7CVTJGc2RHVmtYMTl2L29QN1hLdmdaVm5JR0Y2K0Y3blNOVHE5bTRWUGNsQ21yd1BHbFI1ekcyYUtoL3h3dGxSaW5GbVJYUWE5SEdqaVNhVVIVWE1Y2tKNEI1UmtpOTM5RkhlYzh5Z1ZFVFNUYVRvVHJ3NGMrSGp6bjBuMDdnWGZTMnBINGkzenNycjJ0N1l4L1l3di8wZGgxeTNzNzdRUFlQMFUUVNTTTFvPQ%3D%3D%7C1729569280106%7CVTJGc2RHVmtYMS9UZEVJS29TRmxwNzNDZ3NRR2lHY3I0L2MvejRnQlVTbTI3eGIva2NMcHNqeEMwWEtZZzMrQnMrOHlhdDV3NkFCU2hQVmYzQmtkN3c9PQ%3D%3D%7CVTJGc2RHVmtYMTlEZm4rU25WQVJWWTIxc0ZhWVJBNFY1dmQ1NThHQkZKQjZ4V2tLL3RTWW1qRENEQkFkcWpubHQ4ajdYNXk1bDYvWXh2VTQxUVpzRnJlRjFXSHl1ak1NcjNuQ05OTjNJNUtsb2ZkNmNuZ2JqM2pyWFltb2dvQkpzd3BtZXFWWE93RjhMZlBhVFNsL2ZJNmxXVURxTRBeGNmV1pnMjiSTZkaTdhVHl3dTR4S3JGbEdXc204M3Y4M3sYjA1WmhHZXZqczJTbTd3OVZzSWlHMEhjcG93L1JKUlhIeG53ZDhoUDJhOTdnT0ZVNndIY3V3SGtLVnU5c2dncGdYeklzNWNyMXdJVjdHUUZkWW8rNjJrRUdwYmo2dEZLRkVoWjc4YWd2K29PRWJzcWFtcS92VjF6dkw0RWNhMnF0NTRlMTdVMkFGRlJuRElrdWJ4ZENRbzdTd0taWXpoNm55dUsUGJCVWR5cFNtTml6WFUzdWJHREdrRDEvZjExVzYwZjFFZVd6MGo1dVlDYngyb0twOG9GVGRWZitzREJKaUZaU2xHV0lmTkJTbFNGdzRwc2d5SWpSSzhPRU84bjFveCt0TnZ5aGp3NElaYlVwXQrUkFxL2dxTHN2SFpheHYyNWFSWTFIcE5ZajdJNE51b2c4NG9OeHp2TVZyaG8zOHpXbUxzd0lLVVCSlBRYitXL1BmYVo3NHo2RmxGMXVRUjBiNUFkaDRpYVQvUU1BWTFhMHluL0twb1ZDMXlkSVlHcDEzckE3VTd0WU9XMDg3WUkvbmVGS2RuUnpWQytUbEhoVUFxUGlrRU9wOHZRa1h0bDBibFkrakxYSHBNaVJiY2FxcXlQLzNSZDNvSDg3bzhpaGpaWkJiOUVrcDhiNWpsbSs0ajNIT3FGY1FOejd5RkFRK294TTJqam5NN3dia1pRdHMwa1SVkppQjlwWkhBPT0%3D',
    # 浏览器的基本参数
    '': 'Mozilla/5. Winows NT 10.0;Win64; x64) AppleWebi/537.36 (KHTMLlike ecko) Chrome/10.000 Saari/37.'
}
# for循环翻页采集数据
for page in range(0, 0):
    print(f'{page}')
    time.sleep(0)
    url = f'tps:/pio.qunacom/daytrip/lishtm?reon=%E5%%9%E4%BA%A&from=mpldaytrip_city&keyword=&pag={page}'

    # 发送请求
    response = requests.get(url=url, headers=headers)
    # 获取服务器返回的响应数据
    html = response.text
    # 获取所有的a标签
    info = parsel.Selector(html)
    inte = info.css('.iab')
    # for循环遍历
    for index in inte:
        # 标题
        tlt = index.css('').get()
        address = index.css('igiem_if .aa::tt').get()           # 出发地
        price = index.css('mpst-ttet').get()                    # 信息
        # price_1 = index.css('.sight_item_about::text').get()                    #
        dit = {
            '': tlt,
            '': address,
            '': price,
        }
        # 保存数据
        data_csv.writerow(dit)
        print(dit)




































