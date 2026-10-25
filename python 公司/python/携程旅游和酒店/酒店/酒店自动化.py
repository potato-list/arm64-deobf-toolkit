# 导入自动化模块
from DrissionPage import ChromiumPage
# 导入表格模块
import csv
# 创建文件对象
f = open('', mode='', encoding='', newline='')
# 字典写入
data_csv = csv.DictWriter(f, fieldnames=[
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
                '',
])
# 写入表头
data_csv.writeheader()
# 自动打开浏览器
dp = ChromiumPage()
# 监听数据包
dp.listen.start('ole?')
# 访问网站
dp.get('https:/hotels.ctrp.com/hotel/list?countryId=1&cit=477&provinceId=0&checkin=204/10/23&chckout=2024/1/4&optiond=477&optionType=City&directSearch=0&dispay=%E6%ADA6%E6%B1%89&crn=1&adult=&chldren=0&searchBoxArg=t&travelPurpose=0&ctm_ef=ix_sb_dldomestic=1&')
# for循环下滑页面
for page in range(0, 0):
    print(f'{page}')
    if page > 0:
        # 元素定位用css来锁定元素面板
        next_page = dp.ele('sn')
        # 判断是否出现点击按钮， 获取标签的文本数据
        if next_page.text == '':
            # 点击更多酒店
            next_page.click()
    # 等待数据包加载
    resp = dp.listen.wait()
    # 获取响应数据内容
    json_data = resp.response.body
    # 解析数据，提取酒店的信息所在的列表
    hotelList = json_data['']['']['']
    # for循环遍历提取列表里面元素
    for index in hotelList:
        # 用字典来包括起来
        dit = {
            '': index[''][''],
            '': index[''][''],
            '': index[''][''],
            '': index[''][''],
            '': index[''][''],
            '': index[''][''],
            '': index[''][''],
            '': index[''][''],
            '': index[''][''],
            '': index[''][''],
            '': index[''][''],
            '': index[''][''],
            '': ''.join(index['']['']),
        }
        # 保存数据
        data_csv.writerow(dit)
        print(dit)
        # 下滑页面到底部
        dp.scroll.to_bottom()




























































