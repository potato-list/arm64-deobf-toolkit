import os
import shutil
import tempfile
import time
from DrissionPage import ChromiumOptions, ChromiumPage


class AppleTokenManager:
    def __init__(self, browser_path: str = r'C:\Users\Administrator\AppData\Local\Google\Chrome\Bin\chrome.exe'):
        self.browser_path = browser_path
        self.co = ChromiumOptions()
        if os.path.exists(self.browser_path):
            self.co.set_browser_path(self.browser_path)
        self.co.set_local_port(9333)

        self.user_data_dir = os.path.join(tempfile.gettempdir(), "AppleDrissionPageProfile9333")
        self.co.set_user_data_path(self.user_data_dir)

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

    def _extract_cookies_as_dict(self) -> dict:
        """安全提取 cookies 字典，兼容不同 DrissionPage 版本"""
        try:
            cookie_data = self.dp.cookies()
            if isinstance(cookie_data, dict):
                return cookie_data
            if isinstance(cookie_data, list):
                # 列表形式: [{'name': '...', 'value': '...'}, ...]
                return {item.get('name'): item.get('value') for item in cookie_data if
                        'name' in item and 'value' in item}
        except Exception:
            pass
        return {}

    def get_latest_credentials(self, target_sku_url: str = 'https://www.apple.com.cn/shop/buy-iphone'):
        self._ensure_browser()

        # 访问主入口建立有效浏览器 Session 环境
        self.dp.get(target_sku_url)
        time.sleep(3)  # 等待前置 JS 和安全 Cookie 落地

        cookies = self._extract_cookies_as_dict()

        user_agent = getattr(self.dp, 'user_agent',
                             'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36')

        headers = {
            'user-agent': user_agent,
            'accept': '*/*',
            'accept-language': 'zh-CN,zh;q=0.9',
            'sec-ch-ua': '"Chromium";v="130", "Google Chrome";v="130", "Not?A_Brand";v="99"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-origin',
        }

        return headers, cookies

    def close(self):
        if self.dp:
            try:
                self.dp.quit()
            except Exception:
                pass
            self.dp = None
        if os.path.exists(self.user_data_dir):
            try:
                shutil.rmtree(self.user_data_dir, ignore_errors=True)
            except Exception:
                pass