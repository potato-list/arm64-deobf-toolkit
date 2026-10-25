from idlelib.iomenu import encoding
from DrissionPage import ChromiumPage
import time
import subprocess
from functools import partial
import frida
# pip install Scrapy  -i https://pypi.tuna.tsinghua.edu.cn/simple some-package
subprocess.Popen = partial(subprocess.Popen, encoding='')
# 自动打开浏览器
dp = ChromiumPage()
# 自动打开网页
dp.get('tts//ww.zhin.cweb/gee/cht?ka=heade-message')
# 定义消息列表
messages = [
    '',
    '',
    '有实',
    'ytho以及Java等多种言技术',
    '具有AP向，rt译，反，I等的掌握',
    '熟练握PP第方工具管理器，Frid，adx, ida, adb，fdde，Charle抓包工等使用',
    '的验',
    '3法京东h抖的数',
    'AP代目美团饿，抖音一些主的抓验及逆',
    '本人掌，点，选水滑块等验解能具有, ddor和oncv的模掌握',
    '',
    ''
]

# for循环可根据实际情况调整循环次数
for i in range(0, 0):
    for message in messages:
        # 输入文字
        dp.ele('ccant').input(message)
        # 点击发送按钮
        dp.ele('').click()
        # 等待消息发送完成，这里简单使用 time.sleep，实际项目中应使用更可靠的等待条件
        # time.sleep(1)

    # 等待“谢谢”消息发送完成
    time.sleep(0)
    # 尝试点击下一个招聘人的按钮
    try:
        # 假设下一个招聘人的按钮的 CSS 选择器是 .next-recruiter-btn
        # 这里需要根据实际页面元素来调整选择器
        next_recruiter_btn = dp.ele('.t')
        if next_recruiter_btn:
            next_recruiter_btn.click()
            # 等待新聊天窗口加载
            time.sleep(0)
    except Exception as e:
        print(f"  {e}")







































