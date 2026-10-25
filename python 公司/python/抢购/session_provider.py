# -*- coding: utf-8 -*-
"""
Apple Session 预热器
=====================================
封装 Playwright 无头捕获，提供 class 接口：
    provider = AppleSessionProvider(proxy=None)
    headers, cookies = provider.warmup(homepage, api_url, part_no, location)
    provider.close()

加速手段：
  - browser 实例长驻复用
  - wait_until="load" 等页面完全加载
  - 拦截图片/字体/CSS/统计脚本
  - 轮询等待 Akamai _abck 有效（不固定 sleep）
  - 长驻 Playwright 线程 + 任务队列，支持跨线程调用
"""
import random
import queue
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from curl_cffi import requests as curl_requests
from playwright.sync_api import sync_playwright, Response

# =========================================================
# 纯 HTTP 预热常量（UA 与 curl_cffi chrome131 TLS 指纹严格一致，
# 避免 UA 155 / TLS 131 混搭被 Akamai 识别）
# =========================================================
HTTP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
HTTP_SEC_CH_UA = '"Google Chrome";v="131", "Chromium";v="131", "Not(A:Brand";v="24"'

# =========================================================
# 默认常量（可被 warmup 参数覆盖）
# =========================================================
BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/155.0.0.0 Safari/537.36"
)

SEC_CH_UA = '"Google Chrome";v="155", "Chromium";v="155", "Not(A:Brand";v="24"'

# 拦截的资源类型（静态资源全部 abort，只保留 document/xhr/fetch/script）
BLOCKED_RESOURCE_TYPES = {"image", "media", "font", "stylesheet"}

# 拦截的 URL 关键字（统计、广告、追踪脚本）
BLOCKED_URL_KEYWORDS = [
    "googletagmanager",
    "google-analytics",
    "doubleclick",
    "facebook.com/tr",
    "hotjar",
    "adobedtm.com",
    "demdex.net",
    "omtrdc.net",
    "sc.omtrdc.net",
    "everesttech.net",
    "2o7.net",
]

# 页面内触发 API fetch 的 JS（让 Akamai 把 fetch 指纹计入 cookie）
FETCH_JS = """async (url) => {
    try {
        const r = await fetch(url, {
            credentials: 'include',
            headers: { 'Accept': 'application/json' }
        });
        await r.text();
    } catch (e) {}
}"""


def _simulate_human(page):
    """模拟真人浏览行为：随机鼠标轨迹 + 滚动 + 停顿。
    Akamai 传感器需要采集到足够的 mousemove/scroll 行为信号，
    才会把 _abck 从 ~-1~（未激活）刷新为有效值——纯静态加载页面永远拿不到有效 _abck。"""
    try:
        x, y = random.randint(150, 900), random.randint(120, 600)
        page.mouse.move(x, y)
        for _ in range(6):
            x += random.randint(-150, 150)
            y += random.randint(-100, 100)
            page.mouse.move(max(2, x), max(2, y), steps=random.randint(4, 14))
            time.sleep(random.uniform(0.04, 0.18))
        page.evaluate(f"window.scrollBy(0, {random.randint(180, 520)})")
        time.sleep(random.uniform(0.1, 0.3))
        page.mouse.click(random.randint(200, 1000), random.randint(200, 700))
        time.sleep(random.uniform(0.05, 0.15))
        page.evaluate(f"window.scrollBy(0, -{random.randint(80, 320)})")
    except Exception:
        pass


# =========================================================
# 纯 HTTP 预热（替代浏览器 warmup_many）
# ---------------------------------------------------------
# 实测无头浏览器下 Akamai 常年 0 组 _abck 激活，浏览器预热唯一产出是
# 「服务端 Set-Cookie 下发的基础 cookie」——纯 HTTP 请求首页+API 即可拿到，
# 且 curl_cffi chrome131 的 TLS 指纹与实际抓取完全一致（比浏览器 UA 155
# /TLS 131 混搭更干净）。启动耗时从 ~100s 压到 2-5s，且不再启动浏览器。
# =========================================================
def _http_headers_for(homepage: str) -> dict:
    return {
        "accept": "*/*",
        "accept-language": "zh-CN,zh;q=0.9",
        "priority": "u=1, i",
        "referer": homepage,
        "sec-ch-ua": HTTP_SEC_CH_UA,
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": HTTP_UA,
    }


def warmup_many_http(n_sets: int, region_specs: dict) -> list:
    """
    并行生成 n_sets 组互不相关的 session（纯 HTTP，不启动浏览器，秒级完成）。
    返回结构与 warmup_many 完全一致：[{code: {"headers":…, "cookies":…}}, ...]
    region_specs: {code: (homepage, api_url, location, part_no)}
    每组用独立 curl_cffi session 请求各地区「首页 + API」收割 Set-Cookie。
    """
    def _one_set(_idx: int) -> dict:
        s = curl_requests.Session()
        s.trust_env = False
        out = {}
        for code, (homepage, api_url, _loc, _part) in region_specs.items():
            headers = _http_headers_for(homepage)
            # 首页：触发 Akamai/业务 Set-Cookie
            try:
                s.get(homepage, headers=headers, timeout=10, impersonate="chrome131")
            except Exception:
                pass
            # API：补齐接口侧 Set-Cookie
            try:
                s.get(api_url, headers=headers, timeout=10, impersonate="chrome131")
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
    """
    封装 Apple 官网 session 捕获。
    所有 Playwright 操作在长驻线程里执行，可跨线程调用 warmup()。
    """

    def __init__(self, proxy: Optional[str] = None, headless: bool = True,
                 locale: str = "zh-CN", timezone_id: str = "Asia/Shanghai"):
        self.proxy = proxy
        self.headless = headless
        self.locale = locale
        self.timezone_id = timezone_id

        # 任务队列 + 长驻线程
        self._task_q: "queue.Queue" = queue.Queue()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

        # 用于第一次 warmup 前等待 browser 就绪
        self._ready_evt = threading.Event()
        self._init_error: Optional[Exception] = None

    # -----------------------------------------------------
    # 长驻线程：初始化 Playwright + Browser，循环处理任务
    # -----------------------------------------------------
    def _run_loop(self):
        try:
            with sync_playwright() as p:
                launch_kwargs = {
                    "headless": self.headless,          # ★ 关键：不是 "eadess"
                    "args": [
                        "--disable-blink-features=AutomationControlled",
                        "--no-sandbox",
                        "--disable-dev-shm-usage",
                        "--disable-gpu",
                        "--disable-extensions",
                        "--disable-background-networking",
                        "--disable-sync",
                        "--no-first-run",
                    ],
                }
                if self.proxy:
                    launch_kwargs["proxy"] = {"server": self.proxy}

                browser = p.chromium.launch(**launch_kwargs)
                self._ready_evt.set()

                while True:
                    task = self._task_q.get()
                    if task is None:
                        break
                    fn, args, result_q = task
                    try:
                        result = fn(browser, *args)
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

    # -----------------------------------------------------
    # 对外 API
    # -----------------------------------------------------
    def warmup(self, homepage: str, api_url: str,
               part_no: str, location: str,
               wait_api_timeout: float = 15.0,
               extra_settle: float = 1.5) -> tuple[dict, dict]:
        """
        预热并返回 (headers_dict, cookie_dict)。

        参数:
            homepage:          产品页 URL（用于建立 Cookie）
            api_url:           fulfillment-messages 接口 URL
            part_no:           SKU（如 "MJRP4ZA/A"）
            location:          门店 location 参数（URL 编码，如 "中環"）
            wait_api_timeout:  保留参数（未使用，兼容旧调用）
            extra_settle:      收到 API 响应后再等多久（秒）
        """
        # 等待 browser 就绪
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
        """关闭长驻线程与 browser"""
        try:
            self._task_q.put(None)
            self._thread.join(timeout=10)
        except Exception:
            pass

    # -----------------------------------------------------
    # 批量生成：一个浏览器并行开 N 个独立 context → N 组独立 session
    # -----------------------------------------------------
    def warmup_many(self, n_sets: int, region_specs: dict) -> list:
        """
        同一个浏览器内创建 n_sets 个互不相关的 incognito context，
        每个 context 依次访问各地区页面并触发 API fetch，
        产出 n_sets 份互相独立的 {code: {"headers":…, "cookies":…}}。
        region_specs: {code: (homepage, api_url, location, part_no)}
        """
        self._ready_evt.wait(timeout=60)
        if self._init_error:
            raise RuntimeError(f"Playwright 初始化失败: {self._init_error}")
        result_q: "queue.Queue" = queue.Queue()
        self._task_q.put((self._warmup_many_impl, (n_sets, region_specs), result_q))
        status, data = result_q.get()
        if status == "err":
            raise data
        return data

    def _warmup_many_impl(self, browser, n_sets, region_specs):
        ctxs = []
        try:
            codes = list(region_specs.keys())
            for _ in range(n_sets):
                ctx = browser.new_context(
                    user_agent=BROWSER_USER_AGENT,
                    viewport={"width": 1920, "height": 1080},
                    locale=self.locale,
                    timezone_id=self.timezone_id,
                )
                ctx.route("**/*", self._block_route)
                ctxs.append(ctx)
            pages = [ctx.new_page() for ctx in ctxs]

            def _headers_for(homepage):
                return {
                    "accept": "*/*",
                    "accept-language": "zh-CN,zh;q=0.9",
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

            result_sets = [dict() for _ in range(n_sets)]

            for code in codes:
                homepage, api_url, location, part = region_specs[code]

                # 完整加载页面（wait_until="load"：必须等 Akamai JS 跑完才会写入有效 _abck；
                # 实测 commit 会导致 12 组 cookie 全部缺失 _abck → HK 全部 541）
                for page in pages:
                    try:
                        page.goto(homepage, wait_until="load", timeout=25000)
                    except Exception:
                        pass

                def _abck_valid(ctx):
                    cd = {c["name"]: c["value"] for c in ctx.cookies(urls=[api_url])}
                    abck = cd.get("_abck", "")
                    return bool(abck) and not abck.startswith("~-1~")

                # 轮询等待本地区域全部 context 的 _abck 生效（期间持续注入真人行为信号）
                # ★ 实测无头+行为模拟下 Akamai 仍常年 0 组激活：8s 内有效的早就有效，
                #   无效的等再久也没用 → 18s/12s 缩到 8s/6s 省一半 warmup 时间；
                #   当前链路（HK 直连 + CN 深度验证代理）均不依赖有效 _abck
                deadline = time.time() + 8.0
                while time.time() < deadline:
                    if all(_abck_valid(ctx) for ctx in ctxs):
                        break
                    for pg in pages:
                        _simulate_human(pg)
                    time.sleep(0.5)

                # 仍无效的 context：重新完整加载一次页面再短等（同样带行为模拟）
                bad = [i for i, ctx in enumerate(ctxs) if not _abck_valid(ctx)]
                if bad:
                    print(f"    [warmup_many][{code}] {len(bad)} 组 _abck 未就绪，重载页面补试...")
                    for i in bad:
                        try:
                            ctxs[i].pages[0].goto(homepage, wait_until="load", timeout=25000)
                        except Exception:
                            pass
                    deadline2 = time.time() + 6.0
                    while time.time() < deadline2:
                        if all(_abck_valid(ctx) for ctx in ctxs):
                            break
                        for i in bad:
                            _simulate_human(ctxs[i].pages[0])
                        time.sleep(0.5)

                # 页面当前就在该地区域上 → 触发一次 API fetch
                for page in pages:
                    full_api = (
                        f"{api_url}?fae=true&pl=true&mts.0=regular"
                        f"&parts.0={part}&location={location}"
                    )
                    try:
                        page.evaluate(FETCH_JS, full_api)
                    except Exception:
                        pass
                time.sleep(1.2)

                # 收割该地区的 cookies（按域过滤，不混入另一地区的 cookie）
                for i, ctx in enumerate(ctxs):
                    cd = {c["name"]: c["value"] for c in ctx.cookies(urls=[api_url])}
                    result_sets[i][code] = {
                        "headers": _headers_for(homepage),
                        "cookies": cd,
                    }

            ok = 0
            for s in result_sets:
                if all(
                    s.get(c, {}).get("cookies", {}).get("_abck")
                    and not s[c]["cookies"]["_abck"].startswith("~-1~")
                    for c in codes
                ):
                    ok += 1
            print(f"    [warmup_many] 生成 {n_sets} 组独立 session（{ok} 组 _abck 完全有效）")
            return result_sets
        finally:
            for ctx in ctxs:
                try:
                    ctx.close()
                except Exception:
                    pass

    # -----------------------------------------------------
    # 实际的 warmup 实现（在长驻线程里执行）
    # -----------------------------------------------------
    def _warmup_impl(self, browser, homepage, api_url, part_no, location,
                     wait_api_timeout, extra_settle):

        context = browser.new_context(
            user_agent=BROWSER_USER_AGENT,
            viewport={"width": 1920, "height": 1080},
            locale=self.locale,
            timezone_id=self.timezone_id,
        )
        context.route("**/*", self._block_route)
        page = context.new_page()

        # 1) 打开页面（用 load，等 JS/CSS/关键资源加载完）
        try:
            page.goto(homepage, wait_until="load", timeout=20000)
        except Exception:
            pass

        # 2) ★ 轮询等待 Akamai 传感器 cookie 出现且生效
        #    关键：_abck 必须存在且不是 ~-1~ 开头的未验证状态
        def cookies_ready() -> bool:
            cd = {c["name"]: c["value"] for c in context.cookies()}
            abck = cd.get("_abck", "")
            return bool(abck) and not abck.startswith("~-1~")

        deadline = time.time() + 12.0
        waited = 0.0
        got_ready = False
        while time.time() < deadline:
            if cookies_ready():
                print(f"    [warmup] Akamai cookie 就绪，等待了 {waited:.1f}s")
                got_ready = True
                break
            page.wait_for_timeout(500)
            waited += 0.5
        if not got_ready:
            print(f"    [warmup][!] 等待 12s 仍未拿到有效 _abck，继续尝试发请求...")

        # 3) 主动在页面上下文发 fetch（用真实浏览器网络栈）
        full_api = (
            f"{api_url}?fae=true&pl=true&mts.0=regular"
            f"&parts.0={part_no}&location={location}"
        )
        try:
            page.evaluate(
                """async (url) => {
                    try {
                        const r = await fetch(url, {
                            credentials: 'include',
                            headers: { 'Accept': 'application/json' }
                        });
                        await r.text();
                    } catch (e) {}
                }""",
                full_api,
            )
        except Exception:
            pass

        # 4) 再等一小段，让 Akamai 把这次 fetch 的指纹也计入 cookie
        page.wait_for_timeout(int(extra_settle * 1000))

        # ============ 提取 Cookie ============
        cookies = context.cookies()
        cookie_dict = {c["name"]: c["value"] for c in cookies}

        # ============ ★ 调试打印 ============
        print("\n[DEBUG] 当前 cookie 清单：")
        for k, v in cookie_dict.items():
            short = v[:60] + "..." if len(v) > 60 else v
            print(f"    {k} = {short}")

        print("\n[DEBUG] Akamai 关键 cookie 检查：")
        for key_cookie in ["_abck", "bm_sz", "ak_bmsc", "s_sq", "s_cc"]:
            if key_cookie not in cookie_dict:
                print(f"    [!!] 缺失: {key_cookie}")
            elif key_cookie == "_abck":
                val = cookie_dict[key_cookie]
                if val.startswith("~-1~"):
                    print(f"    [!!] {key_cookie} 处于未验证状态 (~-1~)：{val[:60]}...")
                elif "~0~" in val or "~1~" in val:
                    print(f"    [✓] {key_cookie} 已通过验证 (含 ~0~/~1~)")
                else:
                    print(f"    [?] {key_cookie} 状态未知：{val[:60]}...")
            else:
                val = cookie_dict[key_cookie]
                print(f"    [✓] {key_cookie} = {val[:60]}{'...' if len(val) > 60 else ''}")

        # ============ 5) 最终校验 ============
        abck = cookie_dict.get("_abck", "")
        if not abck:
            print("    [warmup][!!] 最终仍未拿到 _abck，本次 session 大概率无效")
        elif abck.startswith("~-1~"):
            print("    [warmup][!!] _abck 仍为未验证状态 ~-1~，可能被判定为 bot")
        else:
            print("    [warmup][✓] _abck 有效，可以继续")

        headers_dict = {
            "accept": "*/*",
            "accept-language": "zh-CN,zh;q=0.9",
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
        context.close()
        return headers_dict, cookie_dict

    def _block_route(self, route):
        """拦截静态资源与追踪脚本"""
        req = route.request
        if req.resource_type in BLOCKED_RESOURCE_TYPES:
            return route.abort()
        url = req.url.lower()
        for kw in BLOCKED_URL_KEYWORDS:
            if kw in url:
                return route.abort()
        return route.continue_()


# =========================================================
# 单独运行本文件时：自测
# =========================================================
if __name__ == "__main__":
    import json

    provider = AppleSessionProvider()
    t0 = time.time()
    try:
        h, c = provider.warmup(
            homepage=(
                "https://www.apple.com/hk-zh/shop/buy-iphone/iphone-18-pro/"
                "6.3-%E5%90%8B%E9%A1%AF%E7%A4%BA%E5%99%A8-256gb-%E9%BB%91%E8%89%B2"
            ),
            api_url="https://www.apple.com/hk-zh/shop/fulfillment-messages",
            part_no="MJRP4ZA/A",
            location="%E4%B8%AD%E7%92%B0",
        )
        elapsed = time.time() - t0
        print(f"\n[✓] 预热完成，耗时 {elapsed:.2f} 秒")
        print(f"    headers: {len(h)} 项, cookies: {len(c)} 项")
        print(f"    Cookie keys: {sorted(c.keys())}")
        print()
        print(json.dumps({"headers": h, "cookies": c}, indent=4, ensure_ascii=False))
    finally:
        provider.close()
    print("[*] Playwight roidr关。")