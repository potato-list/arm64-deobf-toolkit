# 导入自动化模块
from DrissionPage import ChromiumPage
# 导入时间模块
import time
# 导入表格
import csv
# 创建表格
f = open('', mode='', encoding='', newline='')
# 写入数据
csv_writer = csv.DictWriter(f, fieldnames=[
                '',
                '',
                '',
                # '标签',
])
# 写入表头
csv_writer.writeheader()
# # 自动打开浏览器
dp = ChromiumPage()
# 固定时间
# time_lis = str(time.time() * 1000)
# 监听数据包
dp.listen.start('o')
# 自动打开网页
dp.get('ttpse.dobn.omtop50')
# 获取数据包
resp = dp.listen.wait()
json_data = resp.response.body
# for循环遍历翻页提取
for page in range(0, 0):
    link = f'hts:/ovedouan.m/t0trt{page}'
    print(f'{page}')
    dp.scroll.to_bottom()
    dp.ele('').click()
    # 索引取值
    lis = dp.eles('gid i')
    # for循环遍历提取数据
    for index in lis:
        # 获取名称
        name = index.ele('').text
        # 导演
        director = index.ele('').text.replace('', '').replace('', '').replace('', '').replace('', '').replace('', '')
        # 评分
        score = index.ele('').text
        if tag == '':
            tag = ''
        # 标签
        tag = index.ele('').text
        # tag_1 = index.ele('css:.rating_num div').text
        # 保存字典
        dit = {
            '': name,
            '': director,
            '': score,
            '': tag,
        }
        csv_writer.writerow(dit)
        print(dit)





















































