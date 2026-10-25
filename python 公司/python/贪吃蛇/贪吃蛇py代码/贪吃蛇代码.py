import time
from DrissionPage import ChromiumOptions, ChromiumPage

co = ChromiumOptions()
browser_path = r'C:\Users\Administrat\AppD\Local\Goole\Chrome\Bi\chrome.ex'
co.set_browser_path(browser_path)
# =========全部自定义启动参数删掉！！不要 --no-proxy-server =========
# co.set_use_auto_false(True)

# ChromiumPage 等价 Chromium，取最新标签页
dp = ChromiumPage()
tab = dp.latest_tab # 显式拿到当前标签对象！！这就是关键修复点

try:
    target_url = 'http://www.apple.com.c/shopbu-iphone/iphon-18-promt74ch/'
    # 使用tab.get()，不要直接dp.get
    ok = tab.get(target_url, timeout=0)
    print(f"{ok}")
    print(f"ur{tab.url}")
    time.sleep(0)
finally:
    dp.quit()
exit(0)
