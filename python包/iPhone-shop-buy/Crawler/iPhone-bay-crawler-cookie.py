# -*- coding: utf-8 -*-

import json
import queue
import random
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

# ★ 深度反检测注入脚本：补齐 WebGL 扩展、Permissions、Window/Screen 等特征
STEALTH_INIT_JS = """
(() => {
    // 1. 抹除 webdriver 痕迹
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
    try {
        delete navigator.__proto__.webdriver;
    } catch (e) {}

    // 2. 伪装 Chrome 运行时对象
    if (!window.chrome) {
        window.chrome = {};
    }
    window.chrome.runtime = window.chrome.runtime || {
        PlatformOs: { MAC: 'mac', WIN: 'win', ANDROID: 'android', CROS: 'cros', LINUX: 'linux', OPENBSD: 'openbsd' },
        PlatformArch: { ARM: 'arm', X86_32: 'x86-32', X86_64: 'x86-64' },
        PlatformNaclArch: { ARM: 'arm', X86_32: 'x86-32', X86_64: 'x86-64' },
        RequestUpdateCheckStatus: { THROTTLED: 'throttled', NO_UPDATE: 'no_update', UPDATE_AVAILABLE: 'update_available' }
    };
    window.chrome.loadTimes = function() {};
    window.chrome.csi = function() {};
    window.chrome.app = { isInstalled: false };

    // 3. 补全 Permissions API（避免无头模式返回 denied 泄露）
    if (window.navigator.permissions && window.navigator.permissions.query) {
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission === 'denied' ? 'prompt' : Notification.permission, onchange: null }) :
                originalQuery(parameters)
        );
    }

    // 4. 伪装 WebGL 渲染管线（彻底移除 SwiftShader / Mesa 软解标记）
    const getParameterProxyHandler = {
        apply: function(target, thisArg, argumentsList) {
            const param = argumentsList[0];
            // UNMASKED_VENDOR_WEBGL
            if (param === 37445) {
                return 'Google Inc. (NVIDIA)';
            }
            // UNMASKED_RENDERER_WEBGL
            if (param === 37446) {
                return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)';
            }
            return Reflect.apply(target, thisArg, argumentsList);
        }
    };

    const addWebGLProxy = (contextType) => {
        const proto = window[contextType]?.prototype;
        if (proto && proto.getParameter) {
            proto.getParameter = new Proxy(proto.getParameter, getParameterProxyHandler);
        }
    };
    addWebGLProxy('WebGLRenderingContext');
    addWebGLProxy('WebGL2RenderingContext');

    // 5. 修复无头模式屏幕与窗口物理尺寸
    Object.defineProperty(window, 'outerWidth', { get: () => 1440 });
    Object.defineProperty(window, 'outerHeight', { get: () => 900 });
    Object.defineProperty(window.screen, 'availWidth', { get: () => 1440 });
    Object.defineProperty(window.screen, 'availHeight', { get: () => 860 });
    Object.defineProperty(window.screen, 'width', { get: () => 1440 });
    Object.defineProperty(window.screen, 'height', { get: () => 900 });
    Object.defineProperty(window.screen, 'colorDepth', { get: () => 24 });
    Object.defineProperty(window.screen, 'pixelDepth', { get: () => 24 });

    // 6. 伪装 userAgentData
    if (navigator.userAgentData) {
        const brands = [
            { brand: 'Google Chrome', version: '131' },
            { brand: 'Chromium', version: '131' },
            { brand: 'Not_A Brand', version: '24' }
        ];
        Object.defineProperty(navigator, 'userAgentData', {
            get: () => ({
                brands: brands,
                mobile: false,
                platform: 'Windows',
                getHighEntropyValues: async (hints) => ({
                    architecture: 'x86',
                    bitness: '64',
                    brands: brands,
                    fullVersionList: [
                        { brand: 'Google Chrome', version: '131.0.6778.86' },
                        { brand: 'Chromium', version: '131.0.6778.86' },
                        { brand: 'Not_A Brand', version: '24.0.0.0' }
                    ],
                    mobile: false,
                    model: '',
                    platform: 'Windows',
                    platformVersion: '15.0.0',
                    uaFullVersion: '131.0.6778.86'
                }),
                toJSON: () => ({ brands, mobile: false, platform: 'Windows' })
            })
        });
    }

    // 7. 伪装插件列表与系统语言
    Object.defineProperty(navigator, 'languages', { get: () => ['zh-HK', 'zh-CN', 'zh', 'en-US', 'en'] });
})();
"""

FETCH_JS = """async (url) => {
    try {
        const r = await fetch(url, {
            credentials: 'include',
            headers: { 'Accept': 'application/json' }
        });
        await r.text();
    } catch (e) {}
}"""

# =========================================================
# 选择器与容量候选列表
# =========================================================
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


# =========================================================
# 巨量 IP 动态代理池
# =========================================================
def _normalize_proxy(proxy: str) -> str:
    return proxy if "://" in proxy else f"http://{proxy}"


class JuliangProxyPool:
    def __init__(self, api_url: str, check_url: Optional[str] = None,
                 check_timeout: float = 6.0, max_fetch_rounds: int = 5):
        self.api_url = api_url
        self.check_url = check_url
        self.check_timeout = check_timeout
        self.max_fetch_rounds = max_fetch_rounds
        self._lock = threading.Lock()
        self._buf: "queue.Queue[str]" = queue.Queue()

    def _fetch(self) -> list:
        last_err: Optional[Exception] = None
        for _ in range(3):
            try:
                r = curl_requests.get(self.api_url, timeout=10)
                data = r.json()
                if data.get("code") == 200:
                    plist = data.get("data", {}).get("proxy_list") or []
                    if plist:
                        print(f" [proxy] 拉取到 {len(plist)} 个代理"
                              f"（剩余额度 {data['data'].get('surplus_quantity', '?')}）")
                        return plist
                    last_err = RuntimeError(f"代理列表为空: {data.get('msg')}")
                else:
                    last_err = RuntimeError(f"API 返回 code={data.get('code')} msg={data.get('msg')}")
            except Exception as e:
                last_err = e
            # time.sleep(1)
        raise RuntimeError(f"拉取代理失败: {last_err}")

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
        out = []
        rounds = 0
        with self._lock:
            while len(out) < n:
                try:
                    cand = self._buf.get_nowait()
                except queue.Empty:
                    if rounds >= self.max_fetch_rounds:
                        break
                    rounds += 1
                    for p in self._fetch():
                        self._buf.put(p)
                    continue
                if self.check_url and not self._check(cand):
                    print(f" [proxy] {cand} 探测失败，丢弃")
                    continue
                out.append(cand)
        if len(out) < n:
            raise RuntimeError(f"有效代理不足: 需要 {n} 个，实际 {len(out)} 个")
        return out


# =========================================================
# 页面行为与交互操作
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
        x, y = random.randint(100, 600), random.randint(100, 500)
        page.mouse.move(x, y)
        for _ in range(random.randint(2, 5)):
            x += random.randint(-50, 50)
            y += random.randint(-50, 50)
            page.mouse.move(max(0, x), max(0, y), steps=random.randint(10, 30))
            # time.sleep(random.uniform(0.02, 0.08))
        page.evaluate(f"window.scrollBy(0,{random.randint(180, 520)})")
        # time.sleep(random.uniform(0.1, 0.3))
        page.mouse.click(random.randint(200, 800), random.randint(200, 600))
        # time.sleep(random.uniform(0.1, 0.3))
        page.evaluate(f"window.scrollBy(0, -{random.randint(80, 320)})")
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


def _scroll_page_to_bottom(page):
    try:
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(800)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
        page.wait_for_timeout(600)
    except Exception:
        pass


def _try_click_capacity(page, cap_name: str, selectors: list) -> bool:
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            if loc.is_visible(timeout=1500):
                loc.scroll_into_view_if_needed(timeout=2000)
                loc.click(timeout=2000)
                print(f" [capacity] 已点击切换容量: {cap_name}")
                page.wait_for_timeout(1500)
                return True
        except Exception:
            continue
    return False


def _fill_pickup_location(page, location_text: str = "中環",
                          timeout: int = 6000,
                          retry_on_missing: bool = True) -> bool:
    try:
        _scroll_page_to_bottom(page)

        trigger_ready = False
        try:
            page.wait_for_selector(
                PICKUP_TRIGGER_SELECTOR,
                state="attached",
                timeout=timeout,
            )
            trigger_ready = True
            print(" [pickup] 默认规格(256GB)下取货触发器已就绪")
        except Exception:
            trigger_ready = False

        if not trigger_ready:
            print(" [pickup] 默认规格未渲染取货标签，开始尝试切换更高容量...")
            for cap_name, selectors in CAPACITY_FALLBACK_CANDIDATES:
                if _try_click_capacity(page, cap_name, selectors):
                    _scroll_page_to_bottom(page)
                    try:
                        page.wait_for_selector(
                            PICKUP_TRIGGER_SELECTOR,
                            state="attached",
                            timeout=4000,
                        )
                        trigger_ready = True
                        print(f" [pickup] 切换至 {cap_name} 后取货触发器成功就绪！")
                        break
                    except Exception:
                        print(f" [pickup] 切换至 {cap_name} 后仍无取货标签，继续轮询...")
                        continue

        if not trigger_ready:
            if retry_on_missing:
                print(" [pickup] 全容量轮询均无触发器，清空存储刷新重试...")
                _clear_all_storage(page)
                try:
                    page.reload(wait_until="load", timeout=int(timeout * 0.8))
                except Exception as e:
                    print(f" [pickup] reload 失败: {e}")
                page.wait_for_timeout(1500)
                return _fill_pickup_location(page, location_text, timeout, retry_on_missing=False)
            else:
                print(" [pickup] 刷新后仍未找到触发器，放弃")
                return False

        trigger = page.locator(PICKUP_TRIGGER_SELECTOR).first
        try:
            trigger.scroll_into_view_if_needed(timeout=timeout)
        except Exception:
            pass

        try:
            trigger.click(timeout=timeout)
        except Exception:
            try:
                trigger.evaluate("el => el.click()")
            except Exception as e:
                print(f" [pickup] 点击触发器失败: {e}")
                return False

        print(f" [pickup] 已点击取货地点触发器，准备填写：{location_text}")
        page.wait_for_timeout(1000)

        inp = None
        for sel in ['input[name="search"]', PICKUP_SEARCH_INPUT_SELECTOR]:
            try:
                candidate = page.locator(sel).first
                candidate.wait_for(state="attached", timeout=4000)
                inp = candidate
                break
            except Exception:
                continue

        if inp is None:
            print(" [pickup] 点击后未找到任何匹配的输入框")
            return False

        try:
            inp.scroll_into_view_if_needed(timeout=3000)
            inp.click(timeout=3000)
            inp.fill("")
            inp.press_sequentially(location_text, delay=80)
        except Exception as e:
            print(f" [pickup] 输入异常，回退 fill: {e}")
            inp.fill(location_text)
        page.wait_for_timeout(600)

        try:
            inp.press("Enter")
            print(f" [pickup] 已输入 {location_text} 并按 Enter")
        except Exception:
            page.keyboard.press("Enter")

        try:
            page.wait_for_selector(
                'li[role="option"], .rf-pickup-quote-overlay-result, [class*="search-result"]',
                state="attached",
                timeout=8000,
            )
            print(f" [pickup] 地区结果已显示，已选定 {location_text}")
        except Exception:
            print(f" [pickup] 未捕获到下拉列表，但已按回车提交 {location_text}")
            page.wait_for_timeout(1000)

        # ★★★ 新增：检测 rf-productlocator-buttontitle，存在则点击进入；不存在则跳过 ★★★
        try:
            title_btn = page.locator(
                ".rf-productlocator-buttontitle, #rf-productlocator-buttontitle"
            ).first
            if title_btn.is_visible(timeout=2000):
                title_btn.scroll_into_view_if_needed(timeout=2000)
                title_btn.click(timeout=3000)
                print(" [pickup] 检测到 rf-productlocator-buttontitle，已点击进入地区详情")
                page.wait_for_timeout(1500)
                try:
                    page.wait_for_load_state("networkidle", timeout=8000)
                except Exception:
                    pass
            else:
                print(" [pickup] 未发现 rf-productlocator-buttontitle，跳过")
        except Exception:
            # 没找到就直接忽略，不影响后面取 cookie
            print(" [pickup] 未发现 rf-productlocator-buttontitle，跳过")

        return True
    except Exception as e:
        print(f" [pickup] 操作流程异常: {e}")
        return False

# =========================================================
# 预热服务主体
# =========================================================
def warmup_many_http(n_sets: int, region_specs: dict,
                     proxy_pool: Optional[JuliangProxyPool] = None) -> list:
    proxies: list = [None] * n_sets
    if proxy_pool:
        try:
            proxies = proxy_pool.get(n_sets)
            for _i, _px in enumerate(proxies):
                print(f" [proxy][http][set={_i}] {_px}")
        except Exception as e:
            print(f" [proxy][!] 拉取代理失败，HTTP 预热回退直连: {e}")

    def _one_set(_idx: int) -> dict:
        proxy = proxies[_idx] if _idx < len(proxies) else None
        if proxy:
            purl = _normalize_proxy(proxy)
            s = curl_requests.Session(proxies={"http": purl, "https": purl})
        else:
            s = curl_requests.Session()
        s.trust_env = False
        out = {}
        for code, (homepage, api_url, _loc, _part) in region_specs.items():
            headers = _default_headers_for(homepage)
            try:
                s.get(homepage, headers=headers, timeout=12, impersonate="chrome131")
            except Exception:
                pass
            try:
                s.get(api_url, headers=headers, timeout=12, impersonate="chrome131")
            except Exception:
                pass
            cookies = {}
            try:
                for c in s.cookies.jar:
                    cookies[c.name] = c.value
            except Exception:
                pass
            out[code] = {"headers": headers, "cookies": cookies}
        return out

    with ThreadPoolExecutor(max_workers=min(n_sets, 8)) as ex:
        return list(ex.map(_one_set, range(n_sets)))


class AppleSessionProvider:
    def __init__(self, proxy: Optional[str] = None, headless: bool = True,
                 locale: str = "zh-HK", timezone_id: str = "Asia/Shanghai",
                 proxy_api_url: Optional[str] = None,
                 proxy_check_url: Optional[str] = None):
        self.proxy = proxy
        self.proxy_pool = (
            JuliangProxyPool(proxy_api_url, check_url=proxy_check_url)
            if proxy_api_url else None
        )
        self.headless = headless
        self.locale = locale
        self.timezone_id = timezone_id
        self._task_q: "queue.Queue" = queue.Queue()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self._ready_evt = threading.Event()
        self._init_error: Optional[Exception] = None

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
        return context

    def _run_loop(self):
        try:
            with sync_playwright() as p:
                args = [
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-infobars",
                    "--window-size=1440,900",
                    # 启用硬件加速仿真，避免 WebGL 回退到 SwiftShader 软解
                    "--use-gl=angle",
                    "--use-angle=d3d11",
                    "--enable-webgl",
                    "--enable-webgl2-compute-context",
                ]

                # 确保无头环境统一走 --headless=new 原生渲染
                if self.headless:
                    args.append("--headless=new")

                launch_kwargs = {
                    "headless": True if self.headless else False,
                    "args": args,
                }
                if self.proxy:
                    launch_kwargs["proxy"] = {"server": self.proxy}

                browser = p.chromium.launch(**launch_kwargs)
                self._ready_evt.set()

                while True:
                    task = self._task_q.get()
                    if task is None:
                        break
                    fn, args_item, result_q = task
                    try:
                        result = fn(browser, *args_item)
                        result_q.put(("ok", result))
                    except Exception as e:
                        result_q.put(("err", e))
                try:
                    browser.close()
                except Exception:
                    pass
        except Exception as e:
            self._init_error = e
            self._ready_evt.set()

    def warmup(self, homepage: str, api_url: str,
               part_no: str, location: str,
               wait_api_timeout: float = 20.0,
               extra_settle: float = 3.0) -> tuple[dict, dict]:
        self._ready_evt.wait(timeout=30)
        if self._init_error:
            raise RuntimeError(f"Playwright 初始化失败: {self._init_error}")
        result_q: "queue.Queue" = queue.Queue()
        self._task_q.put((
            self._warmup_impl,
            (homepage, api_url, part_no, location, wait_api_timeout, extra_settle),
            result_q,
        ))
        status, data = result_q.get()
        if status == "err":
            raise data
        return data

    def close(self):
        try:
            self._task_q.put(None)
            self._thread.join(timeout=5)
        except Exception:
            pass

    def warmup_many(self, n_sets: int, region_specs: dict) -> list:
        # ★ 地区互斥：只保留一个地区，避免同时打开香港与大陆页面
        if len(region_specs) > 1:
            for preferred in ("HK", "CN"):  # 优先级：香港 > 大陆
                if preferred in region_specs:
                    dropped = [k for k in region_specs if k != preferred]
                    print(f" [region] 检测到多地区 {list(region_specs)}，"
                          f"仅保留 {preferred}，忽略 {dropped}")
                    region_specs = {preferred: region_specs[preferred]}
                    break

        self._ready_evt.wait(timeout=30)
        if self._init_error:
            raise RuntimeError(f"Playwright 初始化失败: {self._init_error}")
        result_q: "queue.Queue" = queue.Queue()
        self._task_q.put((self._warmup_many_impl, (n_sets, region_specs), result_q))
        status, data = result_q.get()
        if status == "err":
            raise data
        return data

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

    def _warmup_many_impl(self, browser, n_sets, region_specs):
        ctxs = []
        try:
            codes = list(region_specs.keys())
            proxies: list = [None] * n_sets
            if self.proxy_pool:
                try:
                    proxies = self.proxy_pool.get(n_sets)
                    for _i, _px in enumerate(proxies):
                        print(f" [proxy][browser][set={_i}] {_px}")
                except Exception as e:
                    print(f" [proxy][!] 拉取代理失败，浏览器预热回退直连: {e}")
            for _i in range(n_sets):
                ctx = self._create_stealth_context(
                    browser, proxy=proxies[_i] if _i < len(proxies) else None)
                ctxs.append(ctx)
            pages = [ctx.new_page() for ctx in ctxs]
            captured_headers_list = [dict() for _ in range(n_sets)]

            def _make_req_listener(idx):
                def _on_req(req: Request):
                    if "fulfillment-messages" in req.url or "/shop/" in req.url:
                        try:
                            raw_h = req.all_headers()
                            clean_h = {
                                k.lower(): v for k, v in raw_h.items()
                                if k.lower() != "cookie"
                            }
                            if clean_h:
                                captured_headers_list[idx].update(clean_h)
                        except Exception:
                            pass

                return _on_req

            for idx, page in enumerate(pages):
                page.on("request", _make_req_listener(idx))

            result_sets = [dict() for _ in range(n_sets)]
            for code in codes:
                homepage, api_url, location, part = region_specs[code]
                for page in pages:
                    try:
                        page.goto(homepage, wait_until="domcontentloaded", timeout=20000)
                        # 无头模式预留探针脚本解析时间
                        page.wait_for_timeout(1500)
                    except Exception:
                        pass
                location_text = unquote(location) or ""
                for page in pages:
                    _fill_pickup_location(page, location_text)

                def _ctx_valid(ctx):
                    cd = self._clean_cookies(ctx.cookies(urls=[api_url]))
                    return self._session_cookies_valid(cd)

                deadline = time.time() + 25
                while time.time() < deadline:
                    if all(_ctx_valid(ctx) for ctx in ctxs):
                        break
                    for pg in pages:
                        _simulate_human(pg)
                    # time.sleep(0.8)

                bad = [i for i, ctx in enumerate(ctxs) if not _ctx_valid(ctxs[i])]
                if bad:
                    print(f" [warmup_many][{code}] {len(bad)} 组风控 Cookie 未就绪，重载页面补试..")
                    for i in bad:
                        try:
                            ctxs[i].pages[0].goto(homepage, wait_until="load", timeout=20000)
                        except Exception:
                            pass
                    deadline2 = time.time() + 15
                    while time.time() < deadline2:
                        if all(_ctx_valid(ctx) for ctx in ctxs):
                            break
                        for i in bad:
                            _simulate_human(ctxs[i].pages[0])
                        # time.sleep(0.8)

                for page in pages:
                    full_api = (
                        f"{api_url}?fae=true&pl=true&mt.0=regular"
                        f"&part.0={part}&location={location}"
                    )
                    try:
                        page.evaluate(FETCH_JS, full_api)
                    except Exception:
                        pass
                    # time.sleep(1)

                for i, ctx in enumerate(ctxs):
                    cd = self._clean_cookies(ctx.cookies(urls=[api_url]))
                    final_headers = _default_headers_for(homepage)
                    if captured_headers_list[i]:
                        final_headers.update(captured_headers_list[i])
                    final_headers["sec-ch-ua"] = SEC_CH_UA
                    result_sets[i][code] = {
                        "headers": final_headers,
                        "cookies": cd,
                    }

            ok = sum(
                1 for s in result_sets
                if all(self._session_cookies_valid(s.get(c, {}).get("cookies", {})) for c in codes)
            )
            print(f" [warmup_many] 生成 {n_sets} 组独立 session，{ok} 组风控 Cookie 全有效")
            return result_sets
        finally:
            for ctx in ctxs:
                try:
                    ctx.close()
                except Exception:
                    pass

    def _warmup_impl(self, browser, homepage, api_url, part_no, location,
                     wait_api_timeout, extra_settle):
        proxy = None
        if self.proxy_pool:
            try:
                proxy = self.proxy_pool.get(1)[0]
                print(f" [proxy][browser] 本次预热出口代理: {proxy}")
            except Exception as e:
                print(f" [proxy][!] 拉取代理失败，回退直连: {e}")

        context = self._create_stealth_context(browser, proxy=proxy)
        page = context.new_page()
        captured_headers = {}

        def _on_request(req: Request):
            if api_url in req.url or "fulfillment-messages" in req.url:
                try:
                    raw_h = req.all_headers()
                    for k, v in raw_h.items():
                        if k.lower() != "cookie":
                            captured_headers[k.lower()] = v
                except Exception:
                    pass

        page.on("request", _on_request)

        try:
            page.goto(homepage, wait_until="domcontentloaded", timeout=20000)
        except Exception as e:
            print(f" [warmup] page.goto 异常: {e}")

        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            print(" [warmup] networkidle 等待超时，继续")

        # ★ 无头模式关键补丁：给页面和探针传感器留出初始化时间并唤醒鼠标监听
        page.wait_for_timeout(2000)
        _simulate_human(page)

        # 触发地区填写
        location_text = unquote(location) or "中環"
        _fill_pickup_location(page, location_text, timeout=6000)

        def cookies_ready() -> bool:
            cd = self._clean_cookies(context.cookies())
            return self._session_cookies_valid(cd)

        deadline = time.time() + wait_api_timeout
        waited = 0.0
        got_ready = False
        while time.time() < deadline:
            if cookies_ready():
                print(f" [warmup] 风控与地区 Cookie 就绪，等待 {waited:.1f}s")
                got_ready = True
                break
            _simulate_human(page)
            page.wait_for_timeout(600)
            waited += 0.6

        if not got_ready:
            print(f" [warmup][!] 等待 {wait_api_timeout}s 仍未完全就绪，尝试补充发包触发...")
            full_api = (
                f"{api_url}?fae=true&pl=true&mt.0=regular"
                f"&parts.0={part_no}&location={location}"
            )
            try:
                page.evaluate(FETCH_JS, full_api)
            except Exception:
                pass
            page.wait_for_timeout(int(extra_settle * 1000))

        raw_cookies = context.cookies(urls=[api_url])
        cookie_dict = self._clean_cookies(raw_cookies)

        print("\n[DEBUG] 当前 Cookie 列表：")
        for k, v in cookie_dict.items():
            short = v[:60] + "..." if len(v) > 60 else v
            print(f" {k} = {short}")

        print("\n[DEBUG] Apple Shield / Akamai 关键 Cookie 检查：")
        for key_cookie in ["shld_bt_ck", "shld_bt_m", "as_loc", "as_ps", "sid2", "_abck"]:
            if key_cookie not in cookie_dict:
                print(f" [!!] 缺失: {key_cookie}")
            else:
                val = cookie_dict[key_cookie]
                print(f" [✓] {key_cookie}= {val[:60]}{'...' if len(val) > 60 else ''}")

        if self._session_cookies_valid(cookie_dict):
            print(" [warmup][✓] Session Cookie (shld_bt_ck & as_loc / _abck) 有效，可直接使用")
        else:
            print(" [warmup][!!] 未拿到核心风控或定位 Cookie，本次 session 可能无效")

        curl_cookie = "; ".join(f"{k}={v}" for k, v in cookie_dict.items())
        print(f"\n[DEBUG] curl 可用 Cookie：\n{curl_cookie}\n")

        headers_dict = _default_headers_for(homepage)
        if captured_headers:
            headers_dict.update(captured_headers)
        headers_dict["sec-ch-ua"] = SEC_CH_UA

        context.close()
        return headers_dict, cookie_dict


# =========================================================
# 测试执行入口（也可被 list_正式.py 以子进程方式调用）
#   python session_provider.py [--region HK]
# 最终 session 以 JSON 形式输出在 ===SESSION_JSON_BEGIN/END=== 标记之间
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
    # ★ 只保留 HK，从 CLI 层堵死"打开大陆页面"的可能
    _parser.add_argument("--region", default="HK", choices=["HK"])
    _args = _parser.parse_args()
    if _args.region != "HK":
        print(f"[!] --region={_args.region} 已禁用，强制使用 HK（避免打开大陆页面）")
        _args.region = "HK"
    _prof = REGION_PROFILES[_args.region]

    PROXY_API = (
        'http://v2.api.juliangip.com/company/dynamic/getips?auto_white=1&num=2&pt=1&result_type=json&split=1&trade_no=1414309551592750&sign=705cdc400c4dd6fef8be0b26fa2847c3'
    )

    # ★ headless 设置为 True，此时内部会加载 ANGLE 与 --headless=new，不再弹窗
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
        print(f"\n[✓] 预热完成（region={_args.region}），耗时 {elapsed:.2f}s")
        print(f" headers: {len(h)}, cookies: {len(c)}")
        print(f" Cookie keys: {sorted(c.keys())}")
        curl_cookie = "; ".join(f"{k}={v}" for k, v in c.items())
        print(f"\n[✓] curl - 可用 Cookie：\n{curl_cookie}\n")
        print(json.dumps({"headers": h, "cookies": c}, indent=2, ensure_ascii=False))
        # ★ 供父进程解析的紧凑 JSON（ASCII，单行，带标记）
        print(SESSION_JSON_BEGIN)
        print(json.dumps({"headers": h, "cookies": c}))
        print(SESSION_JSON_END)
    finally:
        provider.close()
        print("[*] Playwright 已关闭")





