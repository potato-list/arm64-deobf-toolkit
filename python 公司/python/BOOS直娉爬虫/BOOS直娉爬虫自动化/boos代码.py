# 导入自动化模块
from DrissionPage import ChromiumPage
# 导入表格
import csv
# pip install requests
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
# 自动打开浏览器
dp = ChromiumPage()
# 自动打开网页
dp.get('hts//wwwino')
# 锁定搜索
dp.ele('th').input('')
# 点击搜索
dp.ele(':ta').click()
for ruan in range(0, 0):
    dp.wait(0)
    dp.scroll.to_bottom()
    dp.ele('cs.u-ion-a-i').click()
    # 缩影
    list = dp.eles('cs.j-carwrar job-ad-lft')
    # 遍历
    litdo = dp.eles('.roor')
    # 索引
    java = dp.eles('s.cdr')
    for page in java:
        # 公司标题
        json_data = page.ele('s.cmp-').text
        # 公司详情
        img = page.ele('s.ompan-ls').text.replace('\n', '')
        for index in litdo:
            # 标签
            imgmf = index.ele('').text
            for index in list:
                # 获取职位名称
                title = index.ele('-').text
                # 学历
                info = index.ele('').text.replace('\n', '')
                # 薪资
                money = index.ele('').text
                # 打印
                dit = {
                    '': title,
                    '': info,
                    '': money,
                    '': imgmf,
                    '': img,
                    '': json_data,
                }
                csv_writer.writerow(dit)
                print(dit)














































