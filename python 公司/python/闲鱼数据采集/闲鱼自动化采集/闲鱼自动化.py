# 导入自动化模块
from DrissionPage import ChromiumPage
# 导入时间模块
import time
# 导入表格模块
import csv
from pyecharts.charts import Bar
from pyecharts import options as opts
# 创建表格
f = open('', mode='', encoding='', newline='')
# 写入数据
csv_writer = csv.DictWriter(f, fieldnames=[
            '',
            '',
            '',
])
# 写入表头
csv_writer.writeheader()
# 固定时间值
time_1 = str(time.time()*0)
# 自动打开浏览器
dp = ChromiumPage()
# 监听数据包
dp.listen.start('https://h5pi.m.goofish.comh5/mtop.taoba.idlemtosrchpc.searh/1.0/?js=2.7.2&appKey383810&t=time_1}')
# 自动打开网页
dp.get('hww.gih.o/')
# 锁定搜索框
dp.ele('cs:.seahin-2lQ3').input('')
# 自动点击搜索
dp.ele('ss.arhcn--ewLHU').click()
# for循环翻页采集
for page in range(0, 0):
    # 滑动到最下面
    dp.scroll.to_bottom()
    # 点击下一页的按钮
    dp.ele('css:.sarhanatirw-riht-CKU78u4z').click()
    print(f'{page}')
    # 提取所有的标签
    lis = dp.eles('s:.fds-m-rap-rGdH_K')
    # for循环遍历提取
    for index in lis:
        # 提取标题
        title = index.ele('mi-tl--sJa').text
        # 提取价格
        price = index.ele('s:b-K1M').text
        # 地址
        address = index.ele('cseetet-R3Eb').text
        # # 内容
        # content = index.ele('css:.cpv--R1RkOhUI').text
        # 保存到字典
        dit = {
            '':title,
            '':price,
            '':address,
        }
        # 保存数据
        csv_writer.writerow(dit)
        print(dit)





















































