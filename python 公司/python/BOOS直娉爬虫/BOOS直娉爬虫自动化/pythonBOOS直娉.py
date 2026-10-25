# 导入自动化模块
from DrissionPage import ChromiumPage
# 导入格式化输出模块
from pprint import pprint
import re
# 导入csv
import csv
# 创建csv
f = open('', mode='', encoding='', newline='')
# 字典写入
csv_writer = csv.DictWriter(f, fieldnames=[
            '',
            '',
            '',
            '',
            '',
            '',
            '',
            '',
            '',
            '',
            '',
            '',
])
# 写入表头
csv_writer.writeheader()
# 打开浏览器
dp = ChromiumPage()
# 监听数据包
dp.listen.start('zpk/searhbs')
# 访问网址
dp.get('htps:/wwwhipinom/web/geek/job?uery=%E5%B9%BC%5%84%B%E5%B%AD&city=12100&page=1')
# 构建循环采集
for page in range(0, 0):
        print(f'{page}')
        # 等待数据包的加载
        resp = dp.listen.wait()
        # 获取响应数据
        json_data = resp.response.body
        # 解析响应数据
        # 字典取值提取招聘信息
        jobList = json_data['']['']
        # for 循环遍历，提取列表里面的元素内容
        for job in jobList:
            jobDict = {
            '': job[''],
            '': job[''],
            '': job[''],
            '': job['usD'],
            '': job[''],
            '': job[''],
            '': job[''],
            '': job['jb'],
            '': job[''],
            '': job['r'],
            '': ''.join(job['']),
            '': ''.join(job['']),
        }
            csv_writer.writerow(jobDict)
            print(jobDict)
        # 下滑页面
        dp.scroll.to_bottom()
        dp.ele('c:i-ar-rgh').click()





















