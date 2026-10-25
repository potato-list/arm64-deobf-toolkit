from DrissionPage import ChromiumPage
# 导入表格模块
import csv
# 导入时间模块
import time
# 创建csv
f = open('抚远.csv', mode='a', encoding='utf-8-sig', newline='')
# 写入数据
data_csv = csv.DictWriter(f, fieldnames=[
'标题',
'内容',
'用户名',
'浏览次数'
])
# 写入表头
data_csv.writeheader()
dp = ChromiumPage()
dp.get('https://you.ctrip.com/place/fuyuan1446003.html?renderPlatform=#ctm_ref=www_hp_bs_lst')
for page in range(1, 100):
    # dp.wait(2)
    ls = dp.eles('css:.travel-list-item')
    for i in ls:
        # 标题
        title = i.ele('css:.travel-list-item-content-title').text
        # 内容
        content = i.ele('css:.travel-list-item-brief').text
        # 用户名称
        name = i.ele('css:.travel-list-item-content-user-name').text
        # 浏览次数
        tag = i.ele('css:.travel-list-item-extra-item span').text
        dit = {
            '标题':title,
            '内容':content,
            '用户名':name,
            '浏览次数':tag
        }
        data_csv.writerow(dit)
        print(dit)

















