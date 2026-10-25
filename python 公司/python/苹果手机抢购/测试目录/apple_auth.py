import os
import shutil
import tempfile
import time
from DrissionPage import ChromiumOptions, ChromiumPage
from DrissionPage.errors import PageDisconnectedError


class AppleTokenManager:
    def __init__(self, browser_path: str = r'C:\Users\Administrator\AppData\Local\Google\Chrome\Bin\chrome.exe'):
        self.browser_path = browser_path
        self.co = ChromiumOptions()
        self.co.set_browser_path(self.browser_path)
        self.co.set_local_port(9333)

        # 使用独立的临时用户目录
        self.user_data_dir = os.path.join(tempfile.gettempdir(), "AppleDrissionPageProfile9333")
        self.co.set_user_data_path(self.user_data_dir)

        # 【关键修改 1】：注释掉无痕模式，避免 CDP 附加卡死
        # self.co.incognito(True)

        self.co.set_argument('--no-first-run')
        self.co.set_argument('--no-default-browser-check')
        self.co.set_argument('--no-proxy-server')
        self.dp = None

    def _is_alive(self) -> bool:
        if self.dp is None:
            return False
        try:
            _ = self.dp.title
            return True
        except Exception:
            return False

    def _ensure_browser(self):
        if not self._is_alive():
            if self.dp is not None:
                try:
                    self.dp.quit()
                except Exception:
                    pass
                self.dp = None

            last_error = None
            for _ in range(3):
                try:
                    self.dp = ChromiumPage(self.co)
                    time.sleep(1)
                    return
                except Exception as exc:
                    last_error = exc
                    time.sleep(2)
            raise last_error

    def get_latest_credentials(self,
                               target_sku_url: str = 'https://www.apple.com.cn/shop/buy-iphone/iphone-18-pro'):
        self._ensure_browser()
        target_keyword = 'updateSummary'

        # ==========修复点1：先访问商店根路径，建立商店会话cookie，避免直接访问buy页面被重定向到/iphone/ ==========
        self.dp.get("https://www.apple.com.cn/shop/buy-iphone/iphone-18-pro", timeout=20)
        time.sleep(2.5)

        # ==========修复点2：启动监听之后，再访问目标机型选购页 ==========
        try:
            self.dp.listen.start(target_keyword)
        except Exception:
            self.dp.listen.stop()
            self.dp.listen.start(target_keyword)

        self.dp.get(target_sku_url, timeout=20)
        time.sleep(1)

        # ==========修复点3：校验页面是否被重定向到宣传首页，如果被跳转，重试一次 ==========
        current_url = self.dp.url
        if "/shop/buy-iphone" not in current_url:
            print(f"[WARN]页面被重定向到 {current_url}, 重新尝试访问目标页面")
            self.dp.get(target_sku_url, timeout=20)
            time.sleep(3)

        # 等待目标请求包（适度调大超时时间）
        packet = self.dp.listen.wait(timeout=20)
        headers = {}
        cookies = {}
        if packet:
            raw_headers = dict(packet.request.headers)
            req_cookie_str = raw_headers.pop('cookie', '') or raw_headers.pop('Cookie', '')
            headers = raw_headers
            if req_cookie_str:
                for item in req_cookie_str.split(';'):
                    item = item.strip()
                    if '=' in item:
                        k, v = item.split('=', 1)
                        cookies[k.strip()] = v.strip()
        # 等待页面 JS 状态落稳
        time.sleep(2)
        try:
            raw_cookies = self.dp.cookies(as_dict=True)
            if isinstance(raw_cookies, dict):
                cookies.update(raw_cookies)
        except Exception:
            pass
        try:
            self.dp.listen.stop()
        except Exception:
            pass
        cleaned_headers = {
            k: v for k, v in headers.items()
            if not k.startswith(':') and k.lower() not in ['host', 'content-length']
        }
        return cleaned_headers, cookies

    def close(self):
        if self.dp:
            try:
                self.dp.quit()
            except Exception:
                pass
            self.dp = None
        # 如果需要彻底干净的环境，退出后直接删除临时目录即可
        if os.path.exists(self.user_data_dir):
            try:
                shutil.rmtree(self.user_data_dir, ignore_errors=True)
            except Exception:
                pass