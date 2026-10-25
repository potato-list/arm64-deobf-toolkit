# -*- coding: utf-8 -*-
"""
Apple Session 预热器（每次全新浏览器，无任何缓存/会话复用）
- 每次 warmup() 启动独立 playwright + 独立浏览器进程
- 每次全新 context，无 cookie/localStorage/sessionStorage 残留
- 资源拦截（image/font/media）加速页面解析
- goto 不等 networkidle；后台 fetch 与 pickup 并行
- 极简 pickup（超时砍半，跳过冗余等待）
- 短轮询 150ms
- 代理并发检查（2s 超时）
- 全流程静默，仅输出最终 headers/cookies

输出约定：
  stdout  : 紧凑 JSON  + ===SESSION_JSON_BEGIN/END=== 标记
  stderr  : 一行 "# elapsed: xx.xxs"（仅用于测速，可删）
"""
import json
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Optional
from urllib.parse import unquote

from curl_cffi import requests as curl_requests
from playwright.sync_api import sync_playwright, Request

# =========================================================
# 浏览器与 HTTP 常量
# =========================================================
HTTP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
BROWSER_USER_AGENT = HTTP_UA
SEC_CH_UA = '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"'

STEALTH_INIT_JS = r"""
(() => {
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
    try { delete navigator.__proto__.webdriver; } catch (e) {}
    if (!window.chrome) { window.chrome = {}; }
    window.chrome.runtime = window.chrome.runtime || {
        PlatformOs: { MAC: 'mac', WIN: 'win', ANDROID: 'android', CROS: 'cros', LINUX: 'linux', OPENBSD: 'openbsd' },
        PlatformArch: { ARM: 'arm', X86_32: 'x86-32', X86_64: 'x86-64' },
        PlatformNaclArch: { ARM: 'arm', X86_32: 'x86-32', X86_64: 'x86-64' },
        RequestUpdateCheckStatus: { THROTTLED: 'throttled', NO_UPDATE: 'no_update', UPDATE_AVAILABLE: 'update_available' }
    };
    window.chrome.loadTimes = function() {};
    window.chrome.csi = function() {};
    window.chrome.app = { isInstalled: false };
    if (window.navigator.permissions && window.navigator.permissions.query) {
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (p) => (
            p.name === 'notifications'
                ? Promise.resolve({ state: Notification.permission === 'denied' ? 'prompt' : Notification.permission, onchange: null })
                : originalQuery(p)
        );
    }
    const getParameterProxyHandler = {
        apply: function(target, thisArg, args) {
            const param = args[0];
            if (param === 37445) return 'Google Inc. (NVIDIA)';
            if (param === 37446) return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)';
            return Reflect.apply(target, thisArg, args);
        }
    };
    const addWebGLProxy = (t) => {
        const proto = window[t]?.prototype;
        if (proto && proto.getParameter) proto.getParameter = new Proxy(proto.getParameter, getParameterProxyHandler);
    };
    addWebGLProxy('WebGLRenderingContext');
    addWebGLProxy('WebGL2RenderingContext');
    Object.defineProperty(window, 'outerWidth', { get: () => 1440 });
    Object.defineProperty(window, 'outerHeight', { get: () => 900 });
    Object.defineProperty(window.screen, 'availWidth', { get: () => 1440 });
    Object.defineProperty(window.screen, 'availHeight', { get: () => 860 });
    Object.defineProperty(window.screen, 'width', { get: () => 1440 });
    Object.defineProperty(window.screen, 'height', { get: () => 900 });
    Object.defineProperty(window.screen, 'colorDepth', { get: () => 24 });
    Object.defineProperty(window.screen, 'pixelDepth', { get: () => 24 });
    if (navigator.userAgentData) {
        const brands = [
            { brand: 'Google Chrome', version: '131' },
            { brand: 'Chromium', version: '131' },
            { brand: 'Not_A Brand', version: '24' }
        ];
        Object.defineProperty(navigator, 'userAgentData', {
            get: () => ({
                brands, mobile: false, platform: 'Windows',
                getHighEntropyValues: async () => ({
                    architecture: 'x86', bitness: '64', brands, mobile: false, model: '',
                    platform: 'Windows', platformVersion: '15.0.0', uaFullVersion: '131.0.6778.86',
                    fullVersionList: [
                        { brand: 'Google Chrome', version: '131.0.6778.86' },
                        { brand: 'Chromium', version: '131.0.6778.86' },
                        { brand: 'Not_A Brand', version: '24.0.0.0' }
                    ]
                }),
                toJSON: () => ({ brands, mobile: false, platform: 'Windows' })
            })
        });
    }
    Object.defineProperty(navigator, 'languages', { get: () => ['zh-HK', 'zh-CN', 'zh', 'en-US', 'en'] });
})();
"""

BACKGROUND_FETCH_JS = """(url) => {
    try {
        fetch(url, { credentials: 'include', headers: { 'Accept': 'application/json' } })
            .then(r => r.text()).catch(() => {});
    } catch (e) {}
}"""

PICKUP_TRIGGER_SELECTOR = (
    "label.rf-pickup-quote-overlay-trigger.as-buttonlink.icon.icon-after.icon-pluscircle, "
    ".rf-pickup-quote-overlay-trigger.as-buttonlink.icon.icon-after.icon-pluscircle"
)
PICKUP_SEARCH_INPUT_SELECTOR = (
    'input[name="search"], '
    'input[type="text"][data-autom="zipCode"], '
    'input[placeholder*="中環"], '
    'input[placeholder*="地區"], '
    'input[placeholder*="地区"]'
)
CAPACITY_FALLBACK_CANDIDATES = [
    ("512GB", [
        'input[value*="512gb"] + label',
        'input[value*="512GB"] + label',
        'button:has-text("512GB")',
        'label:has-text("512GB")',
        '[data-autom*="dimensionCapacity512GB"]',
    ]),
    ("1TB", [
        'input[value*="1tb"] + label',
        'input[value*="1TB"] + label',
        'button:has-text("1TB")',
        'label:has-text("1TB")',
        '[data-autom*="dimensionCapacity1TB"]',
    ]),
    ("2TB", [
        'input[value*="2tb"] + label',
        'input[value*="2TB"] + label',
        'button:has-text("2TB")',
        'label:has-text("2TB")',
        '[data-autom*="dimensionCapacity2TB"]',
    ]),
]

_BLOCKED_TYPES = ("image", "font", "media")

def _block_unused(route):
    try:
        if route.request.resource_type in _BLOCKED_TYPES:
            route.abort()
        else:
            route.continue_()
    except Exception:
        try:
            route.continue_()
        except Exception:
            pass


# =========================================================
# 代理池（并发检查 + 短超时）
# =========================================================
def _normalize_proxy(proxy: str) -> str:
    return proxy if "://" in proxy else f"http://{proxy}"


class JuliangProxyPool:
    def __init__(self, api_url: str, check_url: Optional[str] = None,
                 check_timeout: float = 2.0, max_fetch_rounds: int = 2):
        self.api_url = api_url
        self.check_url = check_url
        self.check_timeout = check_timeout
        self.max_fetch_rounds = max_fetch_rounds
        self._lock = threading.Lock()

    def _fetch(self) -> list:
        for _ in range(2):
            try:
                r = curl_requests.get(self.api_url, timeout=6)
                data = r.json()
                if data.get("code") == 200:
                    plist = data.get("data", {}).get("proxy_list") or []
                    if plist:
                        return plist
            except Exception:
                continue
        return []

    def _check(self, proxy: str) -> bool:
        purl = _normalize_proxy(proxy)
        try:
            r = curl_requests.get(
                self.check_url,
                proxies={"http": purl, "https": purl},
                timeout=self.check_timeout,
                allow_redirects=False,
            )
            return r.status_code < 500
        except Exception:
            return False

    def get(self, n: int = 1) -> list:
        with self._lock:
            cands = []
            for _ in range(self.max_fetch_rounds):
                cands.extend(self._fetch())
                if len(cands) >= max(n, 2):
                    break
            if not cands:
                raise RuntimeError("拉取代理失败")
            if self.check_url:
                with ThreadPoolExecutor(max_workers=min(len(cands), 8)) as ex:
                    results = list(ex.map(self._check, cands))
                valid = [c for c, ok in zip(cands, results) if ok]
            else:
                valid = cands
            if len(valid) < n:
                raise RuntimeError(f"有效代理不足: 需要 {n} 个，实际 {len(valid)} 个")
            return valid[:n]


# =========================================================
# 页面辅助
# =========================================================
def _default_headers_for(homepage: str) -> dict:
    return {
        "accept": "application/json, text/javascript, */*; q=0.01",
        "accept-language": "zh-HK,zh-CN;q=0.9,zh;q=0.8,en;q=0.7",
        "priority": "u=1, i",
        "referer": homepage,
        "sec-ch-ua": SEC_CH_UA,
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": BROWSER_USER_AGENT,
    }


def _simulate_human(page):
    try:
        page.mouse.move(random.randint(200, 800), random.randint(150, 500))
        page.evaluate(f"window.scrollBy(0,{random.randint(200, 400)})")
    except Exception:
        pass


def _clear_all_storage(page):
    try:
        page.context.clear_cookies()
    except Exception:
        pass
    try:
        page.evaluate("try { localStorage.clear(); } catch(e) {}")
    except Exception:
        pass
    try:
        page.evaluate("try { sessionStorage.clear(); } catch(e) {}")
    except Exception:
        pass


def _try_click_capacity(page, cap_name: str, selectors: list) -> bool:
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            if loc.is_visible(timeout=500):
                loc.click(timeout=800)
                page.wait_for_timeout(300)
                return True
        except Exception:
            continue
    return False


def _fast_pickup(page, location_text: str, allow_reload: bool = True) -> bool:
    try:
        try:
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(150)
        except Exception:
            pass

        trigger_ready = False
        try:
            page.wait_for_selector(PICKUP_TRIGGER_SELECTOR, state="attached", timeout=800)
            trigger_ready = True
        except Exception:
            trigger_ready = False

        if not trigger_ready:
            for cap_name, selectors in CAPACITY_FALLBACK_CANDIDATES[:1]:
                if _try_click_capacity(page, cap_name, selectors):
                    try:
                        page.wait_for_selector(
                            PICKUP_TRIGGER_SELECTOR, state="attached", timeout=1200)
                        trigger_ready = True
                        break
                    except Exception:
                        continue

        if not trigger_ready:
            if allow_reload:
                _clear_all_storage(page)
                try:
                    page.reload(wait_until="domcontentloaded", timeout=6000)
                except Exception:
                    pass
                page.wait_for_timeout(500)
                return _fast_pickup(page, location_text, allow_reload=False)
            return False

        trigger = page.locator(PICKUP_TRIGGER_SELECTOR).first
        try:
            trigger.click(timeout=1000)
        except Exception:
            try:
                trigger.evaluate("el => el.click()")
            except Exception:
                return False

        page.wait_for_timeout(200)

        inp = None
        for sel in ['input[name="search"]', PICKUP_SEARCH_INPUT_SELECTOR]:
            try:
                candidate = page.locator(sel).first
                candidate.wait_for(state="attached", timeout=1200)
                inp = candidate
                break
            except Exception:
                continue

        if inp is None:
            return False

        try:
            inp.fill("")
            inp.fill(location_text)
        except Exception:
            return False

        try:
            inp.press("Enter")
        except Exception:
            try:
                page.keyboard.press("Enter")
            except Exception:
                pass

        page.wait_for_timeout(400)

        try:
            title_btn = page.locator(
                ".rf-productlocator-buttontitle, #rf-productlocator-buttontitle"
            ).first
            if title_btn.is_visible(timeout=300):
                title_btn.click(timeout=800)
                page.wait_for_timeout(200)
        except Exception:
            pass

        return True
    except Exception:
        return False


# =========================================================
# 单次预热（每次全新浏览器）
# =========================================================
class AppleSessionProvider:
    def __init__(self, proxy: Optional[str] = None, headless: bool = True,
                 locale: str = "zh-HK", timezone_id: str = "Asia/Shanghai",
                 proxy_api_url: Optional[str] = None,
                 proxy_check_url: Optional[str] = None):
        self.proxy = proxy
        self.headless = headless
        self.locale = locale
        self.timezone_id = timezone_id
        self.proxy_pool = (
            JuliangProxyPool(proxy_api_url, check_url=proxy_check_url)
            if proxy_api_url else None
        )

    # -----------------------------------------------------
    # 每次 warmup 都启动全新 playwright + 全新浏览器
    # -----------------------------------------------------
    def _launch_browser(self, p):
        args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-infobars",
            "--window-size=1440,900",
            "--use-gl=angle",
            "--use-angle=d3d11",
            "--enable-webgl",
            "--enable-webgl2-compute-context",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-sync",
            "--disable-extensions",
            "--disable-background-networking",
            "--disable-ipc-flooding-protection",
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
        ]
        if self.headless:
            args.append("--headless=new")
        launch_kwargs = {"headless": bool(self.headless), "args": args}
        if self.proxy:
            launch_kwargs["proxy"] = {"server": _normalize_proxy(self.proxy)}
        return p.chromium.launch(**launch_kwargs)

    def _create_stealth_context(self, browser, proxy: Optional[str] = None):
        ctx_kwargs = dict(
            user_agent=BROWSER_USER_AGENT,
            viewport={"width": 1440, "height": 900},
            screen={"width": 1440, "height": 900},
            locale=self.locale,
            timezone_id=self.timezone_id,
            extra_http_headers={
                "sec-ch-ua": SEC_CH_UA,
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": '"Windows"',
                "accept-language": "zh-HK,zh-CN;q=0.9,zh;q=0.8,en;q=0.7",
            },
        )
        if proxy:
            ctx_kwargs["proxy"] = {"server": _normalize_proxy(proxy)}
        context = browser.new_context(**ctx_kwargs)
        context.add_init_script(STEALTH_INIT_JS)
        context.route("**/*", _block_unused)
        return context

    # -----------------------------------------------------
    # 对外接口：单 session（全新浏览器）
    # -----------------------------------------------------
    def warmup(self, homepage: str, api_url: str, part_no: str, location: str,
               wait_api_timeout: float = 8.0, extra_settle: float = 1.0) -> tuple[dict, dict]:
        proxy = None
        if self.proxy_pool:
            try:
                proxy = self.proxy_pool.get(1)[0]
            except Exception:
                proxy = None

        with sync_playwright() as p:
            browser = self._launch_browser(p)
            try:
                return self._warmup_impl(
                    browser, proxy, homepage, api_url, part_no, location,
                    wait_api_timeout, extra_settle,
                )
            finally:
                try:
                    browser.close()
                except Exception:
                    pass

    # -----------------------------------------------------
    # 对外接口：多 session
    #   每个 session 都启动独立浏览器（严格隔离，无任何复用）
    # -----------------------------------------------------
    def warmup_many(self, n_sets: int, region_specs: dict) -> list:
        result_sets = []
        for _ in range(n_sets):
            out = {}
            for code, (homepage, api_url, location, part) in region_specs.items():
                h, c = self.warmup(homepage, api_url, part, location)
                out[code] = {"headers": h, "cookies": c}
            result_sets.append(out)
        return result_sets

    def close(self):
        # 无持久后台资源需要关闭（每次 warmup 内部已自动关闭浏览器）
        pass

    @staticmethod
    def _clean_cookies(raw_cookies: list) -> dict:
        cookie_dict = {}
        for c in raw_cookies:
            name = c.get("name", "")
            value = c.get("value", "")
            if "path=" in value.lower():
                value = value.split(";")[0].split(",")[0].strip()
            if name:
                cookie_dict[name] = value
        return cookie_dict

    @staticmethod
    def _session_cookies_valid(cd: dict) -> bool:
        abck = cd.get("_abck", "")
        abck_ok = bool(abck) and not abck.startswith("~1~")
        shield_ok = bool(cd.get("shld_bt_ck")) and bool(cd.get("as_loc"))
        return abck_ok or shield_ok

    # -----------------------------------------------------
    # 核心实现（每次全新 context）
    # -----------------------------------------------------
    def _warmup_impl(self, browser, proxy, homepage, api_url, part_no, location,
                     wait_api_timeout, extra_settle):
        context = self._create_stealth_context(browser, proxy=proxy)
        try:
            page = context.new_page()
            captured_headers = {}

            def _on_request(req: Request):
                if "fulfillment-messages" in req.url:
                    try:
                        for k, v in req.all_headers().items():
                            if k.lower() != "cookie":
                                captured_headers[k.lower()] = v
                    except Exception:
                        pass
            page.on("request", _on_request)

            # ① goto（domcontentloaded + 10s 上限）
            try:
                page.goto(homepage, wait_until="domcontentloaded", timeout=10000)
            except Exception:
                pass

            # ② 风控脚本初始化窗口
            page.wait_for_timeout(600)

            # ③ 立刻后台 fetch（与 pickup 并行）
            full_api = (
                f"{api_url}?fae=true&pl=true&mt.0=regular"
                f"&parts.0={part_no}&location={location}"
            )
            try:
                page.evaluate(BACKGROUND_FETCH_JS, full_api)
            except Exception:
                pass

            # ④ 极简 pickup
            location_text = unquote(location, encoding="utf-8") or "中環"
            _fast_pickup(page, location_text)

            # ⑤ 短轮询 cookie（150ms 就绪即退）
            deadline = time.time() + wait_api_timeout
            cookie_dict = {}
            while time.time() < deadline:
                cookie_dict = self._clean_cookies(context.cookies(urls=[api_url]))
                if self._session_cookies_valid(cookie_dict):
                    break
                page.wait_for_timeout(150)

            # ⑥ headers 组合
            headers_dict = _default_headers_for(homepage)
            if captured_headers:
                headers_dict.update(captured_headers)
            headers_dict["sec-ch-ua"] = SEC_CH_UA

            return headers_dict, cookie_dict
        finally:
            try:
                context.close()
            except Exception:
                pass


# =========================================================
# 主入口：仅输出 headers / cookies
# =========================================================
SESSION_JSON_BEGIN = "===SESSION_JSON_BEGIN==="
SESSION_JSON_END = "===SESSION_JSON_END==="

REGION_PROFILES = {
    "HK": {
        "homepage": (
            "https://www.apple.com/hk-zh/shop/buy-iphone/iphone-18-pro/"
            "6.3-%E5%90%8B%E9%A1%AF%E7%A4%BA%E5%99%A8-256gb-%E9%BB%91%E8%89%B2"
        ),
        "api_url": "https://www.apple.com/hk-zh/shop/fulfillment-messages",
        "part_no": "YND3ZA/A",
        "location": "%E4%B8%AD%E7%92%B0",
    },
    "CN": {
        "homepage": (
            "https://www.apple.com.cn/shop/buy-iphone/iphone-18-pro/"
            "6.3-%E5%90%8B%E9%A1%AF%E7%A4%BA%E5%99%A8-256gb-%E9%BB%91%E8%89%B2"
        ),
        "api_url": "https://www.apple.com.cn/shop/fulfillment-messages",
        "part_no": "YND3ZA/A",
        "location": "%E5%B9%BF%E4%B8%9C%20%E6%B7%B1%E5%9C%B3%20%E5%8D%97%E5%B1%B1%E5%8C%BA",
    },
}

if __name__ == "__main__":
    import argparse
    _parser = argparse.ArgumentParser()
    _parser.add_argument("--region", default="HK", choices=["HK"])
    _args = _parser.parse_args()
    _prof = REGION_PROFILES["HK"]

    PROXY_API = (
        'http://v2.api.juliangip.com/company/dynamic/getips?auto_white=1&num=2&pt=1&result_type=json&split=1&trade_no=1414309551592750&sign=705cdc400c4dd6fef8be0b26fa2847c3'
    )

    provider = AppleSessionProvider(
        headless=True,
        proxy_api_url=PROXY_API,
        proxy_check_url="https://www.apple.com/hk-zh/",
    )

    t0 = time.time()
    try:
        h, c = provider.warmup(
            homepage=_prof["homepage"],
            api_url=_prof["api_url"],
            part_no=_prof["part_no"],
            location=_prof["location"],
        )
        elapsed = time.time() - t0

        payload = json.dumps({"headers": h, "cookies": c}, ensure_ascii=False)
        print(payload)
        print(SESSION_JSON_BEGIN)
        print(json.dumps({"headers": h, "cookies": c}))
        print(SESSION_JSON_END)

        print(f"# elapsed: {elapsed:.2f}s", file=sys.stderr)
    finally:
        provider.close()