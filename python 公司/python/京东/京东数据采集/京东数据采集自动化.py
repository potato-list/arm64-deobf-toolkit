# 导入自动化
from DrissionPage import ChromiumPage
# 导入时间模块
import time
dp = ChromiumPage()
# 固定时间
time_1 = int(time.time()*0)
# 自动打开网页
dp.get('p/wwo')
# 监听数据包
dp.listen.start('ttps:/pi.m.jd.com/?appid=serchpc-java&funcionId=c_serch_s_new&client=pc&cientVerson1..0&t=tim_1}')
# 锁定搜索框
dp.ele('_r').input('')
# 点击搜索
dp.ele('').click()
# for循环翻页采集
for page in range(0, 0):
    # 下滑到最下面
    dp.scroll.to_bottom()
    # 延时等待
    dp.wait(0)
    dp.ele('').click()
    # 点击下一页的按钮
    print(f'{page}')
    # 获取所有的li标签
    lis = dp.eles('ss:.s-s-v2 .gliem.giwrp')
    # for循环遍历
    for index in lis:
        # 获取商品名称
        title = index.ele('').text
        # 获取价格
        price = index.ele('').text
        # 店铺名
        shop = index.ele('ssd').text
        # 评论数量
        comments = index.ele('').text
        # 保存到字典
        dit = {
            '': title,
            '': price,
            '': shop,
            '': comments,
        }
        print(dit)

























