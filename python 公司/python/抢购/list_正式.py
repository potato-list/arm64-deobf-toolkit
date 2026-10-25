# -*- coding: utf-8 -*-
"""
Apple 官网 iPhone SKU + 全国直营店到店取货库存抓取（HK + CN）
===========================================================
- 方案 B：核心商圈锚点遍历 + 全国直营店 storeNo 去重
- 导出格式严格遵循标准 JSON（含 round, collectTime, items, stores 等字段）
"""

import html.parser
import json
import os
import random
import re
import socket
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
from multiprocessing import Queue as MPQueue
from queue import Empty, Queue
from urllib.parse import urlencode, urlsplit

from curl_cffi import requests

import requests as std_requests
from session_provider import AppleSessionProvider, warmup_many_http


# =========================================================
# 全局配置
# =========================================================
NUM_PROCESSES = 6                    # 运行时变量：main 启动时按「预验证通过的有效代理数」动态覆盖
PROXY_MAX_WORKERS = 30               # 进程数上限（有效代理有多少用多少，全部启用不遗漏，仅防极端情况）
PROXIES_PER_PROCESS = 3              # 每个进程独占绑定的有效代理数
PROXY_CANDIDATES_PER_PROCESS = 2     # 每个进程分配的候选数（1 主 + 1 备用，主候选验证失败自动换备用）
PROXY_VALIDATE_URL = "https://www.apple.com.cn/favicon.ico"   # 轻量验证地址（375KB 首页太慢）
PROXY_VALIDATE_TIMEOUT = 5           # 验证超时（秒）
PROXY_COOLDOWN_407 = 45.0            # 407（网关并发拒绝）冷却时长：临时拒绝，稍后即恢复
PROXY_COOLDOWN_ERR = 90.0            # 连接超时/拒绝 冷却时长

# ---- 图片链接配置（不下载，仅输出高清图 URL 到 imgUrl 字段）----
IMG_CDN_BASE = "https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/"
IMG_DL_PARAMS = {"wid": "2048", "hei": "2048", "fmt": "jpeg", "qlt": "90"}

# ---- 库存批量查询配置（降低 541 的核心手段：请求量降 ~93%）----
PICKUP_BATCH_SIZE = 20                # 每次批量库存查询的 SKU 数（实测 Apple 上限 20）
TZ_SHANGHAI = timezone(timedelta(hours=8))
LOOP_INTERVAL_SECONDS = 60   # 从 10 秒拉到 60 秒
# ★ 实测：15s 间隔 + 123 请求/轮连跑几小时会把本机 IP 信誉打崩（541 全灭）。
#   90s 间隔 ≈ 0.8 请求/秒，接近真人浏览节奏，Akamai 才会持续放行——
#   稳定 > 快，慢而稳的轮询才能 7x24 跑下去

# ---- 请求链路控制（fulfillment-messages 是唯一会被 541 的接口）----
# 实测结论（日志实证）：
#   1) 直连 fulfillment-messages 携带无效 _abck 时 541 率极高（本机 IP 已被 Akamai 标记）；
#      代理（新鲜 IP）反而更容易通过 → risky 请求代理优先、直连仅兜底。
#   2) 代理网关 407/460 是 token 级并发限制（6 路并发仍全挂）→ 全局代理并发闸门压到 3 条。
#   3) updateSummary（阶段1）直连零 541 → 纯直连，不占代理资源。
DIRECT_RPS = 0.5                                # 直连 fulfillment-messages 全局速率（请求/秒，跨进程令牌桶）
                                      # ★ 实测 4/s 连跑多轮会把本机 IP 信誉打崩（541/500 全出），2/s 保平安
DIRECT_TOKEN_BUCKET = 8               # 直连令牌桶容量（允许小突发）
PROXY_GLOBAL_CONCURRENCY = 2          # 全局同时在线代理隧道上限（跨进程许可）
                                      # ★ 网关对「新隧道建立频率」限流（日志实证并发 4 时所有代理
                                      #   第一次建隧道就 407/460），2 条以内成功率高很多

# ---- 自动捕获配置 ----
AUTO_CAPTURE_ENABLED = True
CAPTURE_PROXY = None
# ★ 必须按地区分别捕获：HK/CN 是两个 Akamai 域，HK 的 _abck 在 .apple.com.cn 上无效，
#   通用 session 会导致 CN 门店接口全部 541 被风控（实测验证）
CAPTURE_PER_REGION = True

# 捕获用参数（HK）
CAPTURE_HOMEPAGE_HK = (
    "https://www.apple.com/hk-zh/shop/buy-iphone/iphone-18-pro/"
    "6.3-%E5%90%8B%E9%A1%AF%E7%A4%BA%E5%99%A8-256gb-%E9%BB%91%E8%89%B2"
)
CAPTURE_API_HK = "https://www.apple.com/hk-zh/shop/fulfillment-messages"
CAPTURE_PART_NO = "MJRP4ZA/A"
CAPTURE_LOCATION_HK = "%E4%B8%AD%E7%92%B0"

# 捕获用参数（CN）
CAPTURE_HOMEPAGE_CN = (
    "https://www.apple.com.cn/shop/buy-iphone/iphone-18-pro/"
    "6.3-%E5%90%8B%E9%A1%AF%E7%A4%BA%E5%99%A8-256gb-%E9%BB%91%E8%89%B2"
)
CAPTURE_API_CN = "https://www.apple.com.cn/shop/fulfillment-messages"
CAPTURE_LOCATION_CN = "广东%20深圳%20南山区"

# ---- IP 代理池配置（来自 手机.py 的 ip_pool_sdk，一个线程绑定一个专属代理）----
USE_PROXY_POOL = True
JULIANG_API_URL = 'http://v2.api.juliangip.com/company/dynamic/getips?auto_white=1&filter=1&num=18&pt=1&result_type=json&split=1&trade_no=1414309551592750&sign=8ae106092536a0474ee5425e92171478'
JULIANG_TRADE_NO = "1414309551592750"
JULIANG_SIGN = "8ae106092536a0474ee5425e92171478"
JULIANG_TIMEOUT = 10

# ---- 刷新控制 ----
_refresh_lock = threading.Lock()
_last_refresh_ts = 0.0
_REFRESH_MIN_INTERVAL = 25.0     # 冷却窗口（秒）
_refresh_generation = 0          # 版本号：驱动 Session 失效

# ---- 线程级 session 缓存 ----
_thread_local = threading.local()

# ---- IP 代理池状态 ----
# _ip_client = None
_proxy_queue = Queue()
_proxy_blacklist = {}          # 主进程：验证失败的代理 -> 黑名单过期时间戳
_distributed_proxies = {}      # 主进程：已分发过的代理 -> 分发时间戳（10 分钟内不重复分发，保证 worker 独占）
PROXY_BLACKLIST_TTL = 240      # 黑名单时长（秒）。★ 池子 24 个 IP 高度重叠（日志实证黑名单
                               # 跳过 17~19/24），太久 = 无新 IP 可拉，4 分钟后允许重测
_proxy_pool_lock = threading.Lock()
_last_pool_fetch_ts = 0.0
_POOL_FETCH_MIN_INTERVAL = 1   # 池子耗尽后的最小重拉间隔（秒），黑名单空转期间少拉

# ---- SKU 发现缓存 ----
_sku_cache = {}                  # region_code -> {"tasks": [...], "ts": float}
_SKU_CACHE_TTL = 1800            # 30 分钟

# ---- 全局 Provider 单例（懒加载：仅主进程首次使用时创建，
#      避免子进程 import 本模块时各自启动 Playwright 浏览器）----
_provider = None


def get_provider() -> AppleSessionProvider:
    global _provider
    if _provider is None:
        # ★ 无头模式：实测 Akamai 已对这套浏览器流程停发 _abck（有头/无头均为 0 组），
        #   而 HK 直连与 CN 代理链路均无需 _abck 即可正常请求，无头无功能损失。
        _provider = AppleSessionProvider(proxy=CAPTURE_PROXY, headless=True)
    return _provider


# ---- 进程池相关 ----
_mp_proxy_queue = None                # 主进程创建，向各子进程分发候选代理
_session_sets_queue = None            # 主进程创建，向各子进程分发「独立 session 组」
SESSION_SETS = 2                      # session 组数（纯 HTTP 生成，秒级完成；1 组主用 + 1 组备用，
                                      # worker 共享——实测 541 主因是 IP 信誉而非 cookie 关联）


class RateLimitedError(Exception):
    """子进程所有代理均被 541 风控，需主进程刷新 session 后重试"""


# =========================================================
# ★ 硬编码 Cookie
# =========================================================
HARDCODED_COOKIES = {
    "s_sq": "%5B%5BB%5D%5D",
    "as_sfa": "Mnxjbnxjbnx8emhfQ058Y29uc3VtZXJ8aW50ZXJuZXR8MHwwfDE",
}


# =========================================================
# 机型白名单
# =========================================================
ALLOWED_SERIES_SLUGS = {"iphone-18-pro", "iphone-duo"}


# =========================================================
# 全国直营店定位锚点清单（方案 B 商圈细分）
# =========================================================
CN_NATIONWIDE_LOCATIONS = [
    # 多店城市细化行政区定位（防止 Apple 只返回临近的 3-6 家门店）
    # ★ 直辖市必须用「市 市 区」三段格式，否则 Apple 地理编码失败、返回 0 家门店（实测验证）
    # 上海（8 家直营店）
    "上海 上海 浦东新区", "上海 上海 黄浦区", "上海 上海 静安区", "上海 上海 普陀区", "上海 上海 徐汇区",
    # 北京（5 家直营店）
    "北京 北京 朝阳区", "北京 北京 西城区", "北京 北京 东城区",
    # 广东（深圳 3 家 + 广州 2 家）
    "广东 深圳 南山区", "广东 深圳 罗湖区", "广东 深圳 宝安区",
    "广东 广州 天河区",
    # 重庆（3 家直营店）
    "重庆 重庆 江北区", "重庆 重庆 渝中区", "重庆 重庆 九龙坡区",
    # 天津（3 家直营店）
    "天津 天津 和平区", "天津 天津 南开区", "天津 天津 河西区",
    # 四川（成都 2 家直营店）
    "四川 成都 锦江区", "四川 成都 成华区",
    # 浙江（杭州 2 家直营店 + 宁波 1 家）
    "浙江 杭州 上城区", "浙江 杭州 拱墅区", "浙江 宁波 鄞州区",
    # 辽宁（沈阳 2 家 + 大连 2 家）
    "辽宁 沈阳 和平区", "辽宁 沈阳 大东区",
    "辽宁 大连 中山区", "辽宁 大连 沙河口区",
    # 单店核心城市
    "江苏 南京 玄武区",
    "江苏 苏州 姑苏区",
    "江苏 无锡 梁溪区",
    "湖北 武汉 江汉区",
    "陕西 西安 碑林区",
    "湖南 长沙 芙蓉区",
    "河南 郑州 二七区",
    "福建 福州 晋安区",
    "福建 厦门 思明区",
    "广西 南宁 青秀区",
    "山东 济南 历下区",
    "山东 青岛 市南区",
    "云南 昆明 五华区",
    "贵州 贵阳 南明区",
]

HK_NATIONWIDE_LOCATIONS = [
    "中環",
    "銅鑼灣",
    "九龍塘",
    "尖沙咀",
    "沙田",
]


# =========================================================
# 多地区配置
# =========================================================
REGIONS = {
    "HK": {
        "base_host": "https://www.apple.com",
        "path_prefix": "/hk-zh",
        "sku_suffix": "ZA/A",
        "locations": HK_NATIONWIDE_LOCATIONS,
        "display_location": "香港全域直营店",
        "output_file": "iphone_hk_specs_with_pickup.json",
        # ★ HK 走直连：实测国内代理 IP 访问 apple.com 国际站会被 Akamai 541，
        #   而本机直连（TLS 浏览器指纹 + Apple cookies）无需 _abck 即可 200。
        #   HK 每轮仅 ~50 个请求，直连完全可承受。
        "no_proxy": True,
        "headers": {},
        "cookies": {},
    },
    "CN": {
        "base_host": "https://www.apple.com.cn",
        "path_prefix": "",
        "sku_suffix": "CH/A",
        "locations": CN_NATIONWIDE_LOCATIONS,
        "display_location": "全国直营店",
        "output_file": "iphone_cn_specs_with_pickup.json",
        "headers": {},
        "cookies": {},
    },
}

ACTIVE_PROXIES = None
TRUST_ENV = False


# =========================================================
# 自动捕获 / 刷新（带节流）
# =========================================================
def refresh_regions_session(target_regions=None, force=False):
    global _refresh_generation, _last_refresh_ts

    if not AUTO_CAPTURE_ENABLED:
        print("[跳过] AUTO_CAPTURE_ENABLED=False，使用 REGIONS 内手填的 headers/cookies")
        return

    with _refresh_lock:
        now = time.time()
        elapsed = now - _last_refresh_ts
        if not force and elapsed < _REFRESH_MIN_INTERVAL:
            print(f"  [跳过刷新] 距上次仅 {elapsed:.1f}s < {_REFRESH_MIN_INTERVAL:.0f}s，复用现有 session")
            return

        if CAPTURE_PER_REGION:
            pairs = {
                "HK": (CAPTURE_HOMEPAGE_HK, CAPTURE_API_HK, CAPTURE_LOCATION_HK, CAPTURE_PART_NO),
                "CN": (CAPTURE_HOMEPAGE_CN, CAPTURE_API_CN, CAPTURE_LOCATION_CN, CAPTURE_PART_NO),
            }
            # ★ 纯 HTTP 预热：不启动浏览器（_abck 反正拿不到有效值），curl_cffi
            #   chrome131 TLS 指纹与实际抓取一致，启动耗时从 ~100s 压到 2-5s
            print(f"\n[自动捕获] 纯 HTTP 并行生成 {SESSION_SETS} 组独立 session（秒级）...")
            t0 = time.time()
            sets = warmup_many_http(SESSION_SETS, pairs)
            # REGIONS 使用第 0 组（主线程 SKU 发现用）
            for code in pairs:
                REGIONS[code]["headers"] = dict(sets[0][code]["headers"])
                REGIONS[code]["cookies"] = dict(sets[0][code]["cookies"])
            # 其余组分发到子进程队列：每个进程一份独立 cookie，
            # 彻底消除「几十个 session 共用一份 _abck」的关联风控（541 主因）
            if _session_sets_queue is not None:
                while not _session_sets_queue.empty():
                    try:
                        _session_sets_queue.get_nowait()
                    except Empty:
                        break
                for s in sets[1:1 + NUM_PROCESSES]:
                    _session_sets_queue.put(s)
                print(f"  [✓] 已向子进程分发 {min(len(sets) - 1, NUM_PROCESSES)} 组独立 session")
            print(f"  [✓] 捕获完成，耗时 {time.time()-t0:.1f}s")
        else:
            print("\n[自动捕获] 正在捕获通用 session（HK 页面）...")
            t0 = time.time()
            headers, cookies = get_provider().warmup(
                CAPTURE_HOMEPAGE_HK, CAPTURE_API_HK, CAPTURE_PART_NO, CAPTURE_LOCATION_HK
            )
            print(f"  [✓] 捕获完成，耗时 {time.time()-t0:.2f}s "
                  f"(headers={len(headers)}, cookies={len(cookies)})")

            if target_regions is None:
                target_regions = list(REGIONS.keys())
            for code in target_regions:
                if code not in REGIONS:
                    continue
                REGIONS[code]["headers"] = dict(headers)
                REGIONS[code]["cookies"] = dict(cookies)
                print(f"  [✓] REGIONS[{code}] 已全量替换 "
                      f"(headers={len(headers)}, cookies={len(cookies)})")

        _last_refresh_ts = time.time()
        _refresh_generation += 1
        print(f"  [✓] 全局 session 已刷新，当前 gen={_refresh_generation}")


# =========================================================
# IP 代理池（一个线程绑定一个专属代理）
# =========================================================
def fetch_juliang_proxies(num: int = None) -> list:
    if num is None:
        # 按需：进程数 × 每进程代理数，单次上限 100
        num = min(NUM_PROCESSES * PROXIES_PER_PROCESS, 100)
    url = f"http://v2.api.juliangip.com/company/dynamic/getips?auto_white=1&filter=1&num={num}&pt=1&result_type=json&split=1&trade_no=1414309551592750&sign=8ae106092536a0474ee5425e92171478"
    try:
        r = std_requests.get(url, timeout=JULIANG_TIMEOUT)
        data = r.json()
        if data.get("code") != 200:
            print(f"[代理池] API错误: code={data.get('code')} msg={data.get('msg')}")
            return []
        payload = data.get("data") or {}
        proxy_list = payload.get("proxy_list") or []
        print(f"[代理池] API成功: 返回 {len(proxy_list)} 个, 剩余可用 {payload.get('surplus_quantity')}")
        return proxy_list
    except Exception as e:
        print(f"[代理池] 提取异常: {e}")
        return []


def init_proxy_pool():
    """初始化：拉取第一批代理"""
    reload_proxy_pool(force=True)


def reload_proxy_pool(force: bool = False) -> int:
    """从巨量IP拉取代理 → 剔除黑名单 → 预验证 → 有效的进入分发队列"""
    global _last_pool_fetch_ts, _proxy_blacklist, _distributed_proxies
    with _proxy_pool_lock:
        now = time.time()
        if not force and (now - _last_pool_fetch_ts) < _POOL_FETCH_MIN_INTERVAL:
            return _proxy_queue.qsize()

        proxy_list = fetch_juliang_proxies()
        _last_pool_fetch_ts = time.time()

        if not proxy_list:
            print("[代理池] 未获取到可用代理")
            return _proxy_queue.qsize()

        # 去重 + 黑名单过滤
        seen, candidates, skipped_bl = set(), [], 0
        for raw in proxy_list:
            if raw in seen:
                continue
            seen.add(raw)
            expire = _proxy_blacklist.get(raw)
            if expire is not None:
                if expire > now:
                    skipped_bl += 1
                    continue
                del _proxy_blacklist[raw]
            candidates.append(raw)

        # 深度预验证
        n_pass = n_fail = dup_distributed = 0
        with ThreadPoolExecutor(max_workers=15) as ex:
            future_map = {ex.submit(validate_proxy, raw, False): raw for raw in candidates}
            for fut in as_completed(future_map):
                raw = future_map[fut]
                ok = False
                try:
                    ok = bool(fut.result())
                except Exception:
                    ok = False
                if not ok:
                    _proxy_blacklist[raw] = time.time() + PROXY_BLACKLIST_TTL
                    n_fail += 1
                    continue
                ts = _distributed_proxies.get(raw)
                if ts is not None and now - ts < 600:
                    dup_distributed += 1
                    continue
                _distributed_proxies[raw] = time.time()
                _proxy_queue.put(raw)
                n_pass += 1

        print(f"[代理池] 提取 {len(proxy_list)} 个 → 去重+黑名单跳过 {skipped_bl} → "
              f"深度验证通过 {n_pass}/{len(candidates)} → "
              f"重复分发跳过 {dup_distributed}，待分发: {_proxy_queue.qsize()}")
        return _proxy_queue.qsize()

def _resupply_candidates() -> int:
    """把主进程验证池中的候选拨发给子进程分发队列。
    need = 进程数 × 每进程代理数 + 备用"""
    handed = 0
    need = NUM_PROCESSES * PROXIES_PER_PROCESS + 6   # 18×3+6 = 60
    while handed < need:
        try:
            _mp_proxy_queue.put_nowait(_proxy_queue.get_nowait())
            handed += 1
        except Empty:
            break
    return handed

def _proxy_resupply_thread():
    while True:
        time.sleep(45)
        try:
            if _mp_proxy_queue is None:
                continue
            # 阈值：每个进程至少 3 个 + 6 备用
            low_watermark = NUM_PROCESSES * PROXIES_PER_PROCESS + 6
            if _mp_proxy_queue.qsize() >= low_watermark:
                continue
            if _proxy_queue.empty():
                reload_proxy_pool()
            n = _resupply_candidates()
            if n:
                print(f"[代理补给] 已向分发队列补充 {n} 个候选（当前 {_mp_proxy_queue.qsize()}）")
        except Exception as e:
            print(f"[代理补给] 异常: {e}")

def assign_thread_proxy():
    """为当前线程分配代理：先判断是否有可用代理，有则直接取用；没有才向 IP 池重新拉取"""
    while True:
        try:
            raw = _proxy_queue.get_nowait()
            src = "直接取用可用代理"
        except Empty:
            # 队列里没有可用代理，向 IP 池重新拉取
            reload_proxy_pool()
            try:
                raw = _proxy_queue.get_nowait()
                src = "使用新拉取代理"
            except Empty:
                print(f"[代理池] 线程 {threading.get_ident()} 暂无可用代理，使用直连")
                _thread_local.proxy = None
                return None

        proxy = {"http": f"http://{raw}", "https": f"http://{raw}"}
        _thread_local.proxy = proxy
        print(f"[代理池] 线程 {threading.get_ident()} {src} -> {raw}")
        return proxy


def get_thread_proxy():
    """获取当前线程绑定的代理（不存在则现场分配）"""
    proxy = getattr(_thread_local, "proxy", None)
    if proxy is not None:
        return proxy
    return assign_thread_proxy()


def rotate_thread_proxy():
    """当前线程代理请求失败时，更换一个新代理"""
    old = getattr(_thread_local, "proxy", None)
    _thread_local.proxy = None
    if old:
        print(f"[代理池] 线程 {threading.get_ident()} 弃用失效代理 {old['http']}，重新分配")
    return assign_thread_proxy()


# =========================================================
# 线程级 session 工厂（主进程发现任务用）
# =========================================================
def build_session(region_cfg: dict, proxy) -> requests.Session:
    """按指定代理构建 session"""
    s = requests.Session()
    s.trust_env = TRUST_ENV
    if proxy:
        s.proxies = proxy

    s.headers.update(region_cfg["headers"])

    domain = ".apple.com" if "hk" in region_cfg["path_prefix"] else ".apple.com.cn"

    merged_cookies = {**region_cfg["cookies"], **HARDCODED_COOKIES}
    for k, v in merged_cookies.items():
        s.cookies.set(k, v, domain=domain, path="/")

    return s


def create_session(region_cfg: dict) -> requests.Session:
    if region_cfg.get("no_proxy"):
        proxy = None                      # 该地区配置为直连（如 HK）
    elif USE_PROXY_POOL:
        proxy = get_thread_proxy()
    else:
        proxy = ACTIVE_PROXIES
    return build_session(region_cfg, proxy)


def get_thread_session(region_code: str) -> requests.Session:
    if region_code not in REGIONS:
        raise KeyError(f"未知地区: {region_code}")

    key_sess = f"sess_{region_code}"
    key_gen = f"gen_{region_code}"
    sess = getattr(_thread_local, key_sess, None)
    gen = getattr(_thread_local, key_gen, -1)

    if REGIONS[region_code].get("no_proxy"):
        current_proxy = None              # 直连地区（HK）
    elif USE_PROXY_POOL:
        current_proxy = get_thread_proxy()
    else:
        current_proxy = ACTIVE_PROXIES

    # session 需重建的情况：首次创建 / session 版本更新 / 线程绑定的代理发生更换
    if (
        sess is None
        or gen != _refresh_generation
        or getattr(_thread_local, "sess_proxy", None) != current_proxy
    ):
        sess = create_session(REGIONS[region_code])
        setattr(_thread_local, key_sess, sess)
        setattr(_thread_local, key_gen, _refresh_generation)
        _thread_local.sess_proxy = current_proxy
        print(f"    [session] 线程 {threading.get_ident()} 建立 {region_code} session (gen={_refresh_generation})")
    return sess


# =========================================================
# 子进程 worker：代理验证 / 每进程绑定 3 个有效代理 / 请求封装
# =========================================================
_worker_proxies = []          # 当前子进程绑定的有效代理（轮询使用）
_worker_rr_index = 0          # 轮询游标
_worker_rr_lock = threading.Lock()
_worker_regions = {}          # 主进程下发的地区配置快照
_worker_sess_cache = {}       # (region_code, proxy_url) -> session
_worker_sess_gen = None       # session 对应的 session 版本号
_session_sets_q = None        # 主进程下发的「独立 session 组」队列（每个进程一份独立 cookie）
_worker_session_set = {}      # 本进程专属的 session 组 {region_code: {headers, cookies}}
_proxy_cooldown = {}          # 代理 -> 冷却到期时间戳（407/连接错误 ≠ 永久死亡，到期自动恢复）
_proxy_407_count = {}         # 代理 -> 连续 407 次数（连续 2 次才冷却）
_worker_last_good = {}        # region -> 上次成功的代理（worker 级粘性：一个 worker 钉一个代理）
_direct_541_cooldown = {}     # region -> 直连 541 冷却到期时间（无效 _abck 下直连必败，冷却期内不硬碰）
_proxy_permits = None         # 跨进程「代理并发许可」队列引用（全局同时最多 PROXY_GLOBAL_CONCURRENCY 条隧道）
_direct_tokens = None         # 跨进程「直连限速令牌」队列引用（主进程 feeder 按 DIRECT_RPS 投放）


def _cooldown_proxy(proxy, seconds: float, reason: str):
    """把代理放入冷却队列：到期后自动重新参与轮询，不再触发验证风暴"""
    if not proxy:
        return
    key = proxy["http"]
    _proxy_cooldown[key] = time.time() + seconds
    _proxy_407_count.pop(key, None)
    print(f"[worker {os.getpid()}] 代理 {key.split('//')[-1]} 冷却 {seconds:.0f}s（{reason}）")


def _proxy_in_cooldown(proxy) -> bool:
    if not proxy:
        return False
    until = _proxy_cooldown.get(proxy["http"])
    return until is not None and time.time() < until


def _acquire_proxy_permit(timeout: float = 0.0) -> bool:
    """借一枚代理并发许可（用完必须 _release_proxy_permit 归还）。
    队列未初始化时放行，不做限制。"""
    if _proxy_permits is None:
        return True
    try:
        if timeout <= 0:
            _proxy_permits.get_nowait()
        else:
            _proxy_permits.get(timeout=timeout)
        return True
    except Exception:
        return False


def _release_proxy_permit():
    if _proxy_permits is None:
        return
    try:
        _proxy_permits.put_nowait(1)
    except Exception:
        pass


def _pick_proxy_with_permit(wait: float = 0.0, prefer=None):
    """持并发许可挑一个非冷却代理。返回 (proxy, permit_held)；
    拿不到许可或无可用代理时返回 (None, False)。
    prefer：粘性代理（本 worker 上次成功的），非冷却时优先复用，
    避免多个 worker 同时打同一个代理触发网关单代理限流。"""
    if not _acquire_proxy_permit(wait):
        return None, False
    if prefer is not None and not _proxy_in_cooldown(prefer):
        proxy = prefer
    else:
        proxy = _worker_next_proxy()
    if proxy is None:
        _release_proxy_permit()
        return None, False
    return proxy, True


def _take_direct_token(timeout: float = 0.0) -> bool:
    """取一枚直连限速令牌。timeout=0 非阻塞；False 表示当前速率已满。"""
    if _direct_tokens is None:
        return True
    try:
        if timeout <= 0:
            _direct_tokens.get_nowait()
        else:
            _direct_tokens.get(timeout=timeout)
        return True
    except Exception:
        return False


def _direct_token_feeder(q):
    """主进程守护线程：按 DIRECT_RPS 匀速向队列投放直连令牌（桶满即停，防突发齐射 541）"""
    interval = 1.0 / DIRECT_RPS
    while True:
        try:
            if q.qsize() < DIRECT_TOKEN_BUCKET:
                q.put_nowait(1)
        except Exception:
            pass
        time.sleep(interval)


def _refresh_worker_session_set():
    """gen 变化时从队列领取一份新的独立 session 组（非阻塞，取不到沿用旧的）"""
    global _worker_session_set
    if _session_sets_q is None:
        return
    try:
        s = _session_sets_q.get_nowait()
        _worker_session_set = s
        print(f"[worker {os.getpid()}] 领取新的独立 session 组（{list(s.keys())}）")
    except Exception:
        pass


def _worker_region_cfg(region_code: str) -> dict:
    """合并地区快照与本进程专属 session 组（独立 headers/cookies）"""
    cfg = dict(_worker_regions.get(region_code) or REGIONS.get(region_code) or {})
    sset = _worker_session_set.get(region_code) or {}
    if sset.get("cookies"):
        cfg["headers"] = dict(sset.get("headers") or cfg["headers"])
        cfg["cookies"] = dict(sset["cookies"])
    return cfg


def make_proxy(raw: str) -> dict:
    return {"http": f"http://{raw}", "https": f"http://{raw}"}


# 深度验证 URL：真实业务接口（fulfillment-messages，单 SKU 小响应）。
# ★ favicon.ico 通过 ≠ 业务接口能通（大量代理 favicon 200 但业务接口半途超时/被拒），
#   深度验证标准与实际抓取完全一致，worker 拿到即可用
_DEEP_VALIDATE_URL = (
    "https://www.apple.com.cn/shop/fulfillment-messages"
    "?pl=true&src=apd&parts.0=MJRP4ZA/A"
    "&location=%E5%B9%BF%E4%B8%9C%20%E6%B7%B1%E5%9C%B3%20%E5%8D%97%E5%B1%B1%E5%8C%BA"
)


# 全局配置（第 33 行）
# PROXY_VALIDATE_URL = "https://www.apple.com.cn/favicon.ico"

# validate_proxy 函数（第 856 行附近）
def validate_proxy(raw: str, deep: bool = False) -> bool:
    try:
        s = requests.Session()
        s.trust_env = False
        s.proxies = make_proxy(raw)

        if deep:
            # 深度验证（业务接口）——保留但不用于代理池
            r = s.get(_DEEP_VALIDATE_URL, headers=..., cookies=..., timeout=12)
            return r.status_code == 200 and "pickupMessage" in r.text

        # 浅验证：只测连通性（百度），能连上就放行
        r = s.get("http://www.baidu.com", timeout=6)
        return r.status_code == 200
    except Exception:
        return False

def validate_proxies_parallel(
    raw_list: list, max_workers: int = 8, quiet: bool = False, tag: str = None,
    deep: bool = False,
) -> list:
    """并发验证一批代理，返回有效的原始地址列表（保持原顺序）"""
    if not raw_list:
        return []
    results = {}
    with ThreadPoolExecutor(max_workers=min(max_workers, len(raw_list))) as ex:
        future_map = {ex.submit(validate_proxy, raw, deep): raw for raw in raw_list}
        for fut in as_completed(future_map):
            raw = future_map[fut]
            try:
                results[raw] = bool(fut.result())
            except Exception:
                results[raw] = False
    if not quiet:
        prefix = tag or f"worker {os.getpid()}"
        for raw in raw_list:
            print(f"[{prefix}] 代理验证 {raw}: {'有效 ✓' if results.get(raw) else '无效 ✗'}")
    return [raw for raw in raw_list if results.get(raw)]


def _worker_fetch_more_candidates() -> list:
    """子进程补充候选代理：只从主进程分发的共享队列领取（主进程统一去重 + 独占分配）。
    ★ 禁止 worker 自行向 IP 池拉取：多个 worker 直拉会撞到同一个代理，
      造成单代理被多 worker 并发使用 → 网关对该代理 407（日志实证：
      58.217.206.125:11480 同时被 3 个 worker 使用，全部 407/460）。
    候选耗尽时等待主进程补给线程（45s 周期）或代理冷却恢复。"""
    owned = {p["http"] for p in _worker_proxies}
    cands = []
    if _mp_proxy_queue is not None:
        for _ in range(PROXY_CANDIDATES_PER_PROCESS):
            try:
                raw = _mp_proxy_queue.get_nowait()
                if f"http://{raw}" not in owned:
                    cands.append(raw)
            except Exception:
                break
    if not cands:
        print(f"[worker {os.getpid()}] 候选队列已空，等待主进程补给 / 代理冷却恢复 ...")
    return cands


def worker_init(mpq, session_sets_q, permit_q, token_q, regions_snapshot: dict):
    """子进程入口：领取候选代理 + 独立 session 组 + 代理并发许可队列 + 直连限速令牌队列"""
    global _mp_proxy_queue, _worker_regions, _worker_proxies, _session_sets_q, _worker_session_set
    global _proxy_permits, _direct_tokens
    _mp_proxy_queue = mpq
    _session_sets_q = session_sets_q
    _proxy_permits = permit_q
    _direct_tokens = token_q
    _worker_regions = regions_snapshot

    # 领取本进程专属的独立 session 组（每个进程一份，互不关联）
    try:
        _worker_session_set = session_sets_q.get(timeout=60)
        print(f"[worker {os.getpid()}] 领取独立 session 组（{list(_worker_session_set.keys())}）")
    except Exception:
        print(f"[worker {os.getpid()}] [!] 未领到独立 session 组，回退共享 cookies")

    # 每个进程只领 1 个主候选（保证候选数 = 进程数时人人有份，一个 IP 都不遗漏）；
    # 主候选验证失败再通过下面的补充循环领备用
    cands = []
    try:
        cands.append(mpq.get(timeout=30))
    except Exception:
        print(f"[worker {os.getpid()}] [!] 未领到候选代理，等待主进程补给...")
    # ★ 免二次验证：主进程已用真实业务接口深度验证，worker 直接绑定使用。
    #   二次验证会白白消耗共享代理仅有的几十秒寿命，日志实证 8 个验证通过的代理
    #   到 worker 二次验证时死了 7 个（「无效 ✗」全是寿命耗尽，不是代理坏）
    _worker_proxies = []
    if cands:
        _worker_proxies = [make_proxy(cands[0])]
        print(f"[worker {os.getpid()}] 直接绑定主进程深度验证过的代理: {cands[0]}")

    # 补充候选（同样免验证，直接绑定）
    extra = _worker_fetch_more_candidates()
    owned = {p["http"] for p in _worker_proxies}
    for raw in extra:
        if f"http://{raw}" not in owned and len(_worker_proxies) < PROXIES_PER_PROCESS * 2:
            _worker_proxies.append(make_proxy(raw))

    print(f"[worker {os.getpid()}] 绑定 {len(_worker_proxies)}/{PROXIES_PER_PROCESS} 个代理: "
          f"{[p['http'].split('//')[-1] for p in _worker_proxies]}")


def _worker_next_proxy():
    """取用本进程的有效代理：优先粘性代理，其次轮询；全部冷却中时尝试补充新代理，
    补充不到则直连（绝不触发验证风暴）"""
    global _worker_rr_index
    if not _worker_proxies:
        _maybe_replenish_proxy()
        if not _worker_proxies:
            return None
    n = len(_worker_proxies)
    with _worker_rr_lock:
        for i in range(n):
            proxy = _worker_proxies[(_worker_rr_index + i) % n]
            if not _proxy_in_cooldown(proxy):
                _worker_rr_index = (_worker_rr_index + i + 1) % n
                return proxy
    # 全部在冷却中 → 尝试从主进程领新候选补充；仍没有则直连兜底
    _maybe_replenish_proxy()
    return None


_last_replenish_ts = 0.0


def _maybe_replenish_proxy():
    """本进程代理全部冷却/缺失时，从主进程分发队列领新候选直接绑定（30s 节流，上限 2 个）。
    ★ 免二次验证：候选已由主进程深度验证，worker 验证只会浪费代理寿命"""
    global _last_replenish_ts, _worker_proxies
    now = time.time()
    if now - _last_replenish_ts < 30:
        return
    _last_replenish_ts = now
    try:
        extra = _worker_fetch_more_candidates()
        owned = {p["http"] for p in _worker_proxies}
        for raw in extra:
            if f"http://{raw}" not in owned and len(_worker_proxies) < PROXIES_PER_PROCESS * 2:
                _worker_proxies.append(make_proxy(raw))
                print(f"[worker {os.getpid()}] 补充绑定新代理 {raw}")
    except Exception as e:
        print(f"[worker {os.getpid()}] 补充代理异常: {e}")


def _worker_mark_request_error(proxy, err_msg: str):
    """请求异常处理：407/460 = 网关并发限制（临时），连续 2 次才冷却；其他错误冷却 90s。
    不剔除代理、不触发补充验证循环。调用方随后切换直连兜底。"""
    if not proxy:
        return
    key = proxy["http"]
    if "407" in err_msg or "tunnel" in err_msg.lower() or "460" in err_msg:
        cnt = _proxy_407_count.get(key, 0) + 1
        _proxy_407_count[key] = cnt
        if cnt >= 2:
            _cooldown_proxy(proxy, PROXY_COOLDOWN_407, "连续407网关拒绝")
        else:
            print(f"[worker {os.getpid()}] 407 网关限流 {key.split('//')[-1]} (第{cnt}次)，切直连兜底")
    else:
        _cooldown_proxy(proxy, PROXY_COOLDOWN_ERR, "连接错误")


def _worker_get_session(region_code: str, proxy, gen: int) -> requests.Session:
    """按 (地区, 代理, gen) 缓存 session；gen 变化时领取新 session 组并全部重建"""
    global _worker_sess_gen
    if gen != _worker_sess_gen:
        _worker_sess_cache.clear()
        _worker_sess_gen = gen
        _refresh_worker_session_set()   # 领取本进程的新独立 session 组

    region_cfg = _worker_region_cfg(region_code)
    key = (region_code, proxy["http"] if proxy else "direct")
    if key not in _worker_sess_cache:
        _worker_sess_cache[key] = build_session(region_cfg, proxy)
        print(f"    [session] worker {os.getpid()} 建立 {region_code} session "
              f"(proxy={key[1]}, gen={gen}, 独立组={bool(_worker_session_set)})")
    return _worker_sess_cache[key]


def worker_safe_request(region_code: str, region_cfg: dict, method: str, url: str,
                        gen: int, risky: bool = False, **kwargs):
    """子进程请求封装（代理优先、直连兜底、链路交替降级）。

    risky=False（updateSummary 等接口）：纯直连（实测零 541，不占代理资源）。
    risky=True（fulfillment-messages）：代理优先（须持全局并发许可，压网关 407），
      失败 → 直连兜底（须持全局限速令牌，压直连 541）→ 再失败回代理 …… 交替。
    no_proxy 地区（HK）：任何情况都直连。
    """
    no_proxy = bool(region_cfg.get("no_proxy"))
    rate_limited = False
    last_mode = None          # 上一次失败路径："direct" / "proxy"
    http500 = 0               # 连续 HTTP 500 计数（疑似该 session/cookie 组损坏）

    for attempt in range(2):
        proxy, permit_held, got_token = None, False, False
        # ---- 选路 ----
        if no_proxy or not risky:
            mode = "direct"
        elif last_mode == "proxy":
            mode = "direct"                       # 代理刚失败 → 直连兜底
        elif last_mode == "direct":
            # 直连刚失败 → 代理兜底；直连在 541 冷却期内时愿意等许可（直连必败不硬碰）
            wait = 2.0 if time.time() < _direct_541_cooldown.get(region_code, 0) else 0.0
            proxy, permit_held = _pick_proxy_with_permit(wait)
            mode = "proxy" if proxy else "direct"
        else:
            # 首次：优先复用本 worker 上次成功的代理（粘性，防多 worker 撞同一代理）
            sticky = _worker_last_good.get(region_code)
            if sticky is not None and not _proxy_in_cooldown(sticky):
                proxy, permit_held = _pick_proxy_with_permit(0, prefer=sticky)
            if proxy is None:
                proxy, permit_held = _pick_proxy_with_permit(0)
            mode = "proxy" if proxy else "direct"

        if mode == "direct" and risky and not no_proxy:
            # 直连 541 冷却期内（无效 _abck 直连必败）→ 先试着换成代理
            if time.time() < _direct_541_cooldown.get(region_code, 0):
                if proxy is None and last_mode != "proxy":
                    proxy, permit_held = _pick_proxy_with_permit(2.0)
                if proxy:
                    mode = "proxy"
            if mode == "direct":
                # 直连必须持限速令牌；令牌满且还没试过代理时，借机试一次代理
                if not _take_direct_token(0):
                    if proxy is None and last_mode != "proxy":
                        proxy, permit_held = _pick_proxy_with_permit(1.5)
                    if proxy:
                        mode = "proxy"
                    else:
                        _take_direct_token(2.5)   # 无代理可用：等直连令牌
                got_token = True

        sess = _worker_get_session(region_code, proxy, gen)
        try:
            resp = sess.request(method, url, **kwargs)
            if resp.status_code == 200:
                if proxy:
                    _proxy_407_count.pop(proxy["http"], None)   # 成功清零连续 407 计数
                    _worker_last_good[region_code] = proxy      # 粘性记录：下次优先复用
                return resp

            if resp.status_code == 541:
                rate_limited = True
                if mode == "direct":
                    # 直连被 541 = 本机 IP 被 Akamai 标记（标记通常持续 10-30 分钟），
                    # 冷却 180s：期间 risky 请求优先等代理许可，不再硬碰直连加深标记
                    _direct_541_cooldown[region_code] = time.time() + 180.0
                print(f"  [541] worker {os.getpid()} [{mode}] {url.split('/')[-1]} 被风控 "
                      f"(attempt {attempt+1}/5)")
                time.sleep(min(2 * (attempt + 1), 4))   # 退避 2/4/4/4s
                last_mode = mode
                continue

            if resp.status_code == 500:
                http500 += 1
                last_mode = mode
                print(f"    [HTTP 500] worker {os.getpid()} [{mode}] {url.split('/')[-1]} "
                      f"(连续第{http500}次)")
                if http500 >= 3:
                    # 连续 3 次 500 = IP 级拒绝（重建 session 无效，日志实证），提前放弃省时间
                    print(f"    [HTTP 500] worker {os.getpid()} 判定 IP 级拒绝，放弃该任务")
                    break
                if http500 == 2:
                    # 连续 2 次：先重建该 session/cookie 组自愈一次
                    skey = (region_code, proxy["http"] if proxy else "direct")
                    if _worker_sess_cache.pop(skey, None) is not None:
                        print(f"    [HTTP 500] worker {os.getpid()} 重建 {region_code} session 后重试")
                    time.sleep(0.5)
                else:
                    time.sleep(1)
                continue

            if resp.status_code == 407 and proxy:
                _worker_mark_request_error(proxy, "HTTP 407")   # 计数，连续 2 次冷却 45s
                last_mode = mode
                time.sleep(random.uniform(0.3, 0.8))            # 立即切直连，不恋战
                continue

            print(f"    [HTTP {resp.status_code}] worker {os.getpid()} "
                  f"[{mode}] {url.split('/')[-1]}")
            last_mode = mode
            time.sleep(1)
        except requests.exceptions.RequestException as e:
            err_msg = str(e)
            print(f"    [req err] worker {os.getpid()} [{mode}] {err_msg[:110]}")
            if proxy:
                _worker_mark_request_error(proxy, err_msg)   # 407/460 计数冷却；超时类冷却 90s
                time.sleep(random.uniform(0.3, 0.8))
            else:
                time.sleep(1)
            last_mode = mode
        finally:
            if permit_held:          # 许可只在单次请求期间持有，防止泄漏
                _release_proxy_permit()
                permit_held = False

    if rate_limited:
        time.sleep(5)   # 冷却，避免立刻投入下一个任务再次触发风控
        raise RateLimitedError(f"worker {os.getpid()} 直连+代理均被 541 风控: {url}")
    return None


# =========================================================
# SKU 高清主图链接生成（不下载，仅输出 URL 到 imgUrl 字段。
# 实测：CDN 的 jpeg/png 支持任意改尺寸参数，
# summary 图 URL 里的 _AVN 后缀去掉即为主图名）
# =========================================================
def product_image_hd_url(img_url: str):
    """由 updateSummary 的图 URL 推导高清主图地址（2048px jpeg）"""
    if not img_url:
        return None
    try:
        name = urlsplit(img_url).path.rsplit("/", 1)[-1]
        base = re.sub(r"_AV\d+$", "", name)
        return f"{IMG_CDN_BASE}{base}?{urlencode(IMG_DL_PARAMS)}"
    except Exception:
        return img_url


# =========================================================
# 网络自检 / 请求封装
# =========================================================
def get_current_iso_time() -> str:
    return datetime.now(TZ_SHANGHAI).isoformat(timespec="seconds")


def detect_network_environment():
    global ACTIVE_PROXIES, TRUST_ENV
    print("[自检] 正在测试直连 Apple 官网...")
    test_session = requests.Session()
    test_session.trust_env = False
    try:
        r = test_session.get("https://www.apple.com.cn/shop/buy-iphone", timeout=5)
        if r.status_code == 200:
            print("[自检] 直连成功。")
            ACTIVE_PROXIES = None
            TRUST_ENV = False
            return
    except Exception:
        print("[自检] 直连超时，排查本地代理端口...")

    for port in [7890, 7897, 10809, 10808, 8888, 8080]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.5)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                proxy_url = f"http://127.0.0.1:{port}"
                try:
                    p_session = requests.Session()
                    p_session.proxies = {"http": proxy_url, "https": proxy_url}
                    r = p_session.get("https://www.apple.com.cn/shop/buy-iphone", timeout=5)
                    if r.status_code == 200:
                        print(f"[自检] 挂载本地代理: {proxy_url}")
                        ACTIVE_PROXIES = {"http": proxy_url, "https": proxy_url}
                        TRUST_ENV = False
                        return
                except Exception:
                    continue

    print("[自检] 使用系统默认配置。")
    TRUST_ENV = True
    ACTIVE_PROXIES = None


def safe_request(region_code: str, method: str, url: str, **kwargs):
    max_retries = 3
    session = get_thread_session(region_code)

    for attempt in range(max_retries):
        try:
            resp = session.request(method, url, **kwargs)
            if resp.status_code == 200:
                return resp

            if resp.status_code == 541:
                print(f"  [541] {url.split('/')[-1]} 被风控 (attempt {attempt+1}/{max_retries})")
                if USE_PROXY_POOL and not REGIONS[region_code].get("no_proxy"):
                    # 541 被风控 → 当前线程立即弃用旧代理，重新分配一个新代理（直连地区不轮换）
                    rotate_thread_proxy()
                if AUTO_CAPTURE_ENABLED:
                    refresh_regions_session()
                session = get_thread_session(region_code)
                time.sleep(1.5)
                continue

            time.sleep(1)
        except requests.exceptions.RequestException as e:
            print(f"    [req err] {e}")
            if USE_PROXY_POOL and not REGIONS[region_code].get("no_proxy"):
                rotate_thread_proxy()
                session = get_thread_session(region_code)
            time.sleep(1)
    return None


# =========================================================
# 到店取货库存抓取 —— 批量接口（一次请求查多个 SKU）
# 实测：fulfillment-messages 支持 parts.0..N 批量（上限约 20 个 SKU/次），
# 每商圈 1~3 次请求替代原先每 SKU 1 次，CN 每轮请求量 1677 -> ~117，大幅降低 541
# =========================================================
def _parse_pickup_store(store: dict, sku: str) -> dict:
    """解析单个门店在指定 SKU 上的库存信息（字段结构对齐样例）"""
    addr_obj = store.get("address", {}) or {}
    address = " ".join(
        filter(None, [addr_obj.get("address2", ""), addr_obj.get("address3", "")])
    ).strip()

    parts_dict = store.get("partsAvailability", {}) or {}
    part_info = parts_dict.get(sku)
    if not part_info:
        for k, v in parts_dict.items():
            if k.upper() == sku.upper() or k.split("/")[0] == sku.split("/")[0]:
                part_info = v
                break
    part_info = part_info or {}

    status = part_info.get("pickupDisplay", "unavailable")
    regular = (part_info.get("messageTypes") or {}).get("regular") or {}
    if status == "unavailable" and regular.get("storeSelectionEnabled"):
        status = "available"

    quote = regular.get("storePickupQuote") or part_info.get("pickupSearchQuote", "")
    if status == "unavailable":
        quote = ""
    elif status == "available" and not quote:
        quote = f"今天；Apple {store.get('storeName', '')}"
    elif status == "ineligible":
        quote = "目前暂不提供 Apple Store 零售店取货服务"

    timings = [
        f"{h.get('storeDays', '')} {h.get('storeTimings', '')}".strip()
        for h in (store.get("storeHours", {}) or {}).get("hours", []) or []
    ]

    # 精确对齐 stores 对象输出字段
    return {
        "storeNo": store.get("storeNumber"),
        "storeName": store.get("storeName"),
        "address": address,
        "supplyStatus": status,
        "pickupTip": quote,
        "businessHours": " | ".join(filter(None, timings)),
        "phone": store.get("phoneNumber"),
    }


def get_pickup_availability_batched(
    region_code: str, skus: list, location: str, referer_url: str, region_cfg: dict, req
) -> dict:
    """单个商圈批量查询全部 SKU 库存，返回 {sku: [门店信息...]}"""
    url = f"{region_cfg['base_host']}{region_cfg['path_prefix']}/shop/fulfillment-messages"
    req_headers = {
        "referer": referer_url,
        "accept": "application/json, text/javascript, */*; q=0.01",
        "x-requested-with": "XMLHttpRequest",
    }

    stores_by_sku = {sku: {} for sku in skus}   # sku -> {storeNo: 门店信息}

    for chunk_start in range(0, len(skus), PICKUP_BATCH_SIZE):
        chunk = skus[chunk_start: chunk_start + PICKUP_BATCH_SIZE]
        if chunk_start > 0:
            time.sleep(random.uniform(0.5, 1.0))   # 批次间隔抖动（并行模式下稍加大，抑制 541）
        params = {"pl": "true", "src": "apd", "location": location}
        for i, sku in enumerate(chunk):
            params[f"parts.{i}"] = sku

        resp = req("GET", url, params=params, headers=req_headers, timeout=9)
        if not resp:
            continue

        try:
            data = resp.json()
        except Exception:
            print(f"    [!] 商圈 [{location}] 响应非 JSON，跳过该批")
            continue

        pickup_msg = data.get("body", {}).get("content", {}).get("pickupMessage", {}) or {}
        for store in pickup_msg.get("stores", []) or []:
            store_no = store.get("storeNumber")
            if not store_no:
                continue
            for sku in chunk:
                if sku not in stores_by_sku or store_no in stores_by_sku[sku]:
                    continue
                stores_by_sku[sku][store_no] = _parse_pickup_store(store, sku)

    return {sku: list(m.values()) for sku, m in stores_by_sku.items()}


# =========================================================
# 子进程任务：单个商圈批量库存查询（任务粒度 = 商圈而非 SKU）
# =========================================================
def fetch_location_pickup(task_data: dict) -> dict:
    location = task_data["location"]
    skus = task_data["skus"]
    region_cfg = task_data["region_cfg"]
    region_code = task_data["region_code"]
    gen = task_data["gen"]

    def req(method, url, **kw):
        # risky=True：fulfillment-messages 是唯一会被 541 的接口，
        # 走「代理优先(持全局并发许可) + 直连兜底(持限速令牌)」交替链路
        return worker_safe_request(region_code, region_cfg, method, url, gen, risky=True, **kw)

    time.sleep(random.uniform(0.2, 1.0))   # 抖动，避免全部进程同时齐射

    stores_by_sku = get_pickup_availability_batched(
        region_code, skus, location,
        referer_url=task_data["referer_url"], region_cfg=region_cfg, req=req,
    )
    return {"location": location, "stores_by_sku": stores_by_sku}


# =========================================================
# 入口页链接解析器
# =========================================================
class AppleIPhoneLinksParser(html.parser.HTMLParser):
    def __init__(self, path_prefix=""):
        super().__init__()
        self.buy_links = set()
        self.path_prefix = path_prefix

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for key, val in attrs:
                target_str = f"{self.path_prefix}/shop/buy-iphone/"
                if key == "href" and val and target_str in val:
                    clean_path = val.split("?")[0].rstrip("/")
                    if not any(skip in clean_path for skip in ["accessories", "compare", "trade-in"]):
                        self.buy_links.add(clean_path)


# =========================================================
# SKU 单条详情抓取（在子进程中执行，严格对齐 item 字段）
# =========================================================
def fetch_sku_detail(task_data: dict) -> dict:
    sku = task_data["sku"]
    target = task_data["target"]
    region_cfg = task_data["region_cfg"]
    region_code = task_data["region_code"]
    gen = task_data["gen"]

    def req(method, url, **kw):
        return worker_safe_request(region_code, region_cfg, method, url, gen, **kw)

    summary_api = f"{region_cfg['base_host']}{region_cfg['path_prefix']}/shop/updateSummary"
    params = {
        "fae": "true",
        "node": target["node"],
        "step": "select",
        "product": sku,
    }
    time.sleep(random.uniform(0.1, 0.6))   # 启动抖动：错开 10 进程齐射，降低 541

    resp = req(
        "GET", summary_api,
        params=params,
        headers={"referer": target["buy_url"]},
        timeout=7,
    )
    if not resp:
        return None

    try:
        resp_data = resp.json()
    except Exception:
        return None

    summary = (
        resp_data.get("body", {})
        .get("response", {})
        .get("summarySection", {})
        .get("summary", {})
    )
    dimensions = summary.get("productDimensions", {})

    # SKU 商品主图（每个 SKU 一张，来自 updateSummary 自带字段，无需额外请求）
    img_url = None
    image_obj = summary.get("productSummary", {}).get("image") or {}
    for src in image_obj.get("sources", []) or []:
        src_set = (src.get("srcSet") or "").strip()
        if src_set:
            img_url = src_set.split(",")[0].split()[0]
            break

    # 严格对齐 items 中每个对象的 key
    return {
        "series": target["slug"],
        "partNumber": sku,
        "title": summary.get("productTitle"),
        "screen": dimensions.get("dimensionScreensize"),
        "color": dimensions.get("dimensionColor"),
        "storage": dimensions.get("dimensionCapacity"),
        "imgUrl": product_image_hd_url(img_url),   # 高清主图链接（不下载）
        "onSale": summary.get("isBuyable", True),
        "queryAddress": region_cfg["display_location"],
        "stores": [],   # 库存由「商圈批量任务」填充（见 fetch_location_pickup）
    }


# =========================================================
# SKU 发现（带缓存）
# =========================================================
def discover_tasks(region_code: str, region_cfg: dict, force: bool = False) -> list:
    now = time.time()
    cached = _sku_cache.get(region_code)
    if cached and not force and (now - cached["ts"]) < _SKU_CACHE_TTL:
        age_min = (now - cached["ts"]) / 60
        print(f"[{region_code}] SKU 缓存命中（{age_min:.1f} 分钟前），{len(cached['tasks'])} 个任务")
        return cached["tasks"]

    entrance_url = f"{region_cfg['base_host']}{region_cfg['path_prefix']}/shop/buy-iphone"
    resp = safe_request(region_code, "GET", entrance_url, timeout=10)
    if not resp:
        print(f"[{region_code}] 购买入口请求失败")
        return cached["tasks"] if cached else []

    parser = AppleIPhoneLinksParser(path_prefix=region_cfg["path_prefix"])
    parser.feed(resp.text)

    discovered_targets = []
    for link in parser.buy_links:
        full_url = link if link.startswith("http") else f"{region_cfg['base_host']}{link}"
        slug = full_url.rstrip("/").split("/")[-1]
        if slug in ALLOWED_SERIES_SLUGS:
            discovered_targets.append({
                "slug": slug,
                "buy_url": full_url,
                "node": f"home/shop_iphone/family/{slug.replace('-', '_')}",
            })

    unique_targets = list({t["buy_url"]: t for t in discovered_targets}.values())
    print(f"[{region_code}] 过滤后命中目标机型系列: {[t['slug'] for t in unique_targets]}")

    all_tasks = []
    sku_pattern = re.compile(rf'"([A-Z0-9]{{4,5}}{re.escape(region_cfg["sku_suffix"])})"')

    for target in unique_targets:
        try:
            res_page = safe_request(region_code, "GET", target["buy_url"], timeout=10)
            skus = list(set(sku_pattern.findall(res_page.text if res_page else "")))
            if not skus:
                init_res = safe_request(
                    region_code, "GET", f"{target['buy_url']}?step=init", timeout=10
                )
                if init_res:
                    products_map = (
                        init_res.json()
                        .get("body", {})
                        .get("response", {})
                        .get("materials", {})
                        .get("products", {})
                    )
                    skus = [k for k in products_map.keys() if region_cfg["sku_suffix"] in k]

            for sku in skus:
                all_tasks.append({
                    "sku": sku,
                    "target": target,
                    "region_cfg": region_cfg,
                    "region_code": region_code,
                })
            print(f"[{target['slug']}] 发现 {len(skus)} 个 SKU ({region_cfg['sku_suffix']})")
        except Exception as e:
            print(f"解析 {target['slug']} 失败: {e}")

    _sku_cache[region_code] = {"tasks": all_tasks, "ts": now}
    print(f"[{region_code}] SKU 列表已更新，共 {len(all_tasks)} 个任务")
    return all_tasks


# =========================================================
# 地区配置快照（随任务下发到子进程）
# =========================================================
def region_snapshot(region_code: str) -> dict:
    """复制当前地区配置（含最新 headers/cookies），供子进程构建 session"""
    cfg = REGIONS[region_code]
    return {
        "base_host": cfg["base_host"],
        "path_prefix": cfg["path_prefix"],
        "sku_suffix": cfg["sku_suffix"],
        "locations": list(cfg["locations"]),
        "display_location": cfg["display_location"],
        # ★ 必须带上 no_proxy：漏掉会导致 HK 在子进程里走代理（407 风暴根因之一）
        "no_proxy": cfg.get("no_proxy", False),
        "headers": dict(cfg["headers"]),
        "cookies": dict(cfg["cookies"]),
    }


# =========================================================
# 单地区抓取与 JSON 保存（完全对齐样例结构）
# 两阶段流水线（降低 541 的核心架构）：
#   阶段1  SKU 概要  —— updateSummary，每 SKU 1 次请求
#   阶段2  商圈库存  —— fulfillment-messages 批量，每商圈 1~3 次请求查全部 SKU
# 失败任务按「波次」重提：链路交替（代理↔直连）+ 退避恢复，不刷浏览器
# =========================================================
def _run_phase_tasks(pool, tasks: list, fn, region_code: str, label: str, max_waves: int = 2):
    """分波执行任务；失败任务收集后整波重提。
    ★ 不再触发浏览器 session 刷新：无头 warmup 的 _abck 反正无效，刷新 94s 纯浪费时间；
    失败靠链路交替（代理↔直连）+ 退避自然恢复。保活线程每 30 分钟照常刷新。"""
    results = []
    pending = list(tasks)
    for wave in range(max_waves):
        if not pending:
            break
        if wave > 0:
            # ★ 波间隔 20s：IP 被标记时连发重提只会加深标记（日志实证 3 波连发全灭），
            #   给 Akamai 一个冷静期，也给代理池补给线程时间换血
            print(f"[{region_code}] {label}: {len(pending)} 个任务失败，"
                  f"20s 后第 {wave} 轮重提（链路交替+退避恢复，不刷浏览器）...")
            time.sleep(20)
            refreshed = []
            for t in pending:
                t2 = dict(t)
                t2["region_cfg"] = region_snapshot(region_code)
                t2["gen"] = _refresh_generation
                refreshed.append(t2)
            pending = refreshed

        future_map = {pool.submit(fn, t): t for t in pending}
        pending = []
        for future in as_completed(future_map):
            task = future_map[future]
            try:
                result = future.result()
            except RateLimitedError:
                pending.append(task)   # 留到下一波
                continue
            except Exception as exc:
                print(f"    [{label}] 任务错误 ({task.get('sku') or task.get('location')}): {exc}")
                continue
            if result is not None:     # 任务失败会返回 None，跳过
                results.append(result)
    if pending:
        print(f"[{region_code}] {label}: {len(pending)} 个任务经 {max_waves} 波重试仍失败，本轮放弃")
    return results


def crawl_region(region_code: str, region_cfg: dict, round_idx: int, pool, gen: int) -> int:
    print(f"\n==================== [第 {round_idx} 轮] 开始抓取 [{region_code}] 全国直营店 ====================")
    collect_time = get_current_iso_time()

    all_tasks = discover_tasks(region_code, region_cfg)
    total_tasks = len(all_tasks)
    if total_tasks == 0:
        print(f"[{region_code}] 未发现可抓取任务，跳过本轮。")
        return 0

    locations = region_cfg.get("locations", [])
    # ★ 商圈轮转：商圈多的地区分成 3 组，每轮只查 1 组（3 轮覆盖全部商圈）。
    #   CN 单轮库存请求从 123 降到 ~45，把 Akamai 的 IP 信誉压力压到可持续水平——
    #   这是「稳定爬取」的核心手段，比任何重试机制都有效
    all_locs = region_cfg.get("locations", [])
    if len(all_locs) > 12:
        n_groups = 3
        loc_groups = [all_locs[i::n_groups] for i in range(n_groups)]
        g_idx = (round_idx - 1) % n_groups
        locations = loc_groups[g_idx]
        print(f"[{region_code}] 本轮轮转商圈组 {g_idx + 1}/{n_groups}：本轮查询 {len(locations)}/{len(all_locs)} 个商圈")
    snapshot = region_snapshot(region_code)
    skus = [t["sku"] for t in all_tasks]

    # ---- 阶段 1：SKU 概要（每 SKU 1 次 updateSummary 请求）----
    print(f"[{region_code}] [阶段1/2] 分发 {total_tasks} 个 SKU 概要任务到 {NUM_PROCESSES} 个进程...")
    summary_tasks = []
    for t in all_tasks:
        task = dict(t)
        task["region_cfg"] = snapshot
        task["gen"] = gen
        summary_tasks.append(task)

    # ---- 阶段 1 与 阶段 2 并行执行（互不依赖：库存批量查询只需 SKU 列表，无需等概要）----
    # 轮耗时从「阶段1+阶段2」降为「max(阶段1, 阶段2)」，提速约 40~50%
    n_req_per_loc = (total_tasks + PICKUP_BATCH_SIZE - 1) // PICKUP_BATCH_SIZE
    print(f"[{region_code}] [并行] 阶段1 {total_tasks} 个 SKU 概要 + "
          f"阶段2 {len(locations)} 个商圈批量库存（每商圈 {n_req_per_loc} 次请求，"
          f"共 {len(locations) * n_req_per_loc} 次）同时分发...")
    referer_url = all_tasks[0]["target"]["buy_url"]
    loc_tasks = []
    for loc in locations:
        loc_tasks.append({
            "region_code": region_code,
            "region_cfg": snapshot,
            "gen": gen,
            "location": loc,
            "skus": skus,
            "referer_url": referer_url,
        })

    summary_map = {}
    loc_results = {}
    p1_done = [0]

    def _run_phase1():
        for item in _run_phase_tasks(pool, summary_tasks, fetch_sku_detail, region_code, "阶段1"):
            if item is None:   # 兜底：跳过失败任务
                continue
            summary_map[item["partNumber"]] = item
            p1_done[0] += 1
            print(f"[阶段1 {p1_done[0]}] {item['title']} | {item['color']} | {item['storage']}")

    t1 = threading.Thread(target=_run_phase1, daemon=True)
    t1.start()

    done = 0
    for result in _run_phase_tasks(pool, loc_tasks, fetch_location_pickup, region_code, "阶段2"):
        if result is None:   # 兜底：跳过失败任务
            continue
        done += 1
        loc_results[result["location"]] = result["stores_by_sku"]
        n_store = len(next(iter(result["stores_by_sku"].values()), []))
        n_avail = sum(
            1 for stores in result["stores_by_sku"].values()
            for s in stores if s["supplyStatus"] == "available"
        )
        print(f"[阶段2 {done}/{len(locations)}] 商圈 [{result['location']}] 完成：门店 {n_store} 家，有货 {n_avail} 项")

    t1.join()   # 等阶段 1 收尾

    # ★ 写保护熔断：任务失败率过高说明整轮被风控（541/500 风暴），
    #   此时写入的是「商圈覆盖 0/5」或空概要的残缺数据，会把上一轮完整数据覆盖掉（日志实证）。
    #   本轮放弃写入，保留上轮好数据，等下一轮链路恢复。
    n_failed_loc = len(locations) - len(loc_results)
    n_missing_sku = total_tasks - len(summary_map)
    if (locations and n_failed_loc > len(locations) * 0.5) or (
            total_tasks and len(summary_map) < total_tasks * 0.3):
        print(f"[{region_code}] [!] 阶段1 概要缺失 {n_missing_sku}/{total_tasks}，"
              f"阶段2 商圈失败 {n_failed_loc}/{len(locations)} → 疑似整轮被风控，"
              f"本轮数据不写入，保留上轮完整数据")
        return 0

    # 读取旧文件数据（商圈轮转合并用）
    try:
        with open(region_cfg["output_file"], "r", encoding="utf-8") as f:
            old_items = json.load(f).get("items", [])
    except Exception:
        old_items = []

    # ---- 合并：每个 (SKU × 商圈) 输出一条 item，queryAddress=真实商圈名 ----
    items = []
    for t in all_tasks:
        sku = t["sku"]
        item0 = summary_map.get(sku)
        if not item0:
            continue
        covered = 0
        avail_count = 0
        for loc in locations: # 商圈循环提到外层，每个商圈单独生成item
            stores = loc_results.get(loc, {}).get(sku, [])
            if loc_results.get(loc):
                covered += 1
            avail_count += sum(1 for s in stores if s["supplyStatus"] == "available")
            item = dict(item0)
            item["queryAddress"] = loc
            item["stores"] = stores
            items.append(item)
        print(f"    {item0['title']} | 商圈覆盖: {covered}/{len(locations)} | 有货(商圈次): {avail_count}")

    # ★ 轮转合并：商圈轮转模式下，把旧文件里本轮未查询的商圈数据保留下来，
    #   保证输出 JSON 始终覆盖全部商圈（本轮商圈 = 新鲜数据，其余 = 上一轮数据）
    queried_locs = set(loc_results.keys())
    if old_items:
        kept = 0
        for old_item in old_items:
            if old_item.get("queryAddress") not in queried_locs:
                items.append(old_item)
                kept += 1
        if kept:
            print(f"[{region_code}] 轮转合并：保留旧文件 {kept} 个未轮转商圈的数据")

    report_time = get_current_iso_time()

    # ★ 严格对齐指定的顶层 JSON 字段格式
    output_data = {
        "round": round_idx,
        "dataSource": "apple-official",
        "collectTime": collect_time,
        "reportTime": report_time,
        "ttlSeconds": 180,
        "items": items,
    }
    with open(region_cfg["output_file"], "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    # 追加保存历史数据
    append_records_to_jsonl(region_code, items, round_idx, report_time)

    print(f"[{region_code}] 本轮抓取完成，已成功写入: {region_cfg['output_file']}")
    return len(items)


# =========================================================
# 数据持久化
# =========================================================
def append_records_to_jsonl(region_code: str, items: list, round_idx: int, report_time: str):
    history_file = f"iphone_{region_code.lower()}_history.jsonl"
    with open(history_file, "a", encoding="utf-8") as f:
        for item in items:
            record = {
                "round": round_idx,
                "recordTime": report_time,
                **item,
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


# =========================================================
# 后台保活线程
# =========================================================
def _keepalive_worker():
    while True:
        time.sleep(1800)   # 30 分钟：独立 session 组抗风控能力强，无需频繁刷新
        try:
            print("\n[keepalive] 主动刷新 session ...")
            refresh_regions_session(force=True)
        except Exception as e:
            print(f"[keepalive] 刷新失败: {e}")


# =========================================================
# 主程序入口
# =========================================================
def main():
    global _mp_proxy_queue, _session_sets_queue, NUM_PROCESSES, SESSION_SETS
    total_records = 0
    round_idx = 1
    start_time = time.time()
    pool = None

    try:
        _session_sets_queue = MPQueue()   # 必须在首次捕获 session 之前创建

        # ★ 先捕获 session（warmup 填充 REGIONS cookies/headers），
        #   再初始化代理池——深度验证需要真实业务接口的 cookies，顺序不能反
        if AUTO_CAPTURE_ENABLED:
            print("\n[*] 启动：自动捕获最新 session ...")
            refresh_regions_session(force=True)
            threading.Thread(target=_keepalive_worker, daemon=True).start()
            print("[*] 保活线程已启动（每 30 分钟刷新一批独立 session）")

        if USE_PROXY_POOL:
            print("\n[*] 初始化 IP 代理池（真实业务接口深度验证）...")
            init_proxy_pool()
            # ★ 动态进程数：主进程深度验证通过多少个有效代理，就启动多少个进程（全部启用，不遗漏）
            # n_valid = _proxy_queue.qsize()
            # NUM_PROCESSES = max(1, min(n_valid, PROXY_MAX_WORKERS))
            NUM_PROCESSES = 2
            print(f"[*] 深度验证通过 {_proxy_queue.qsize()} 个代理，但进程数固定为 {NUM_PROCESSES}")
            # print(f"[*] 深度验证通过 {n_valid} 个代理 → 动态启动 {NUM_PROCESSES} 个进程"
            #       f"（每进程独占 1 个代理）")
        else:
            detect_network_environment()

        if USE_PROXY_POOL:
            # 初始分发候选代理（主进程统一去重、独占分配），并启动 45s 周期的自动补给线程
            _mp_proxy_queue = MPQueue()
            handed = _resupply_candidates()
            print(f"[*] 已向进程池分发 {handed}/{NUM_PROCESSES * PROXY_CANDIDATES_PER_PROCESS} 个候选代理")
            threading.Thread(target=_proxy_resupply_thread, daemon=True).start()

            # 代理并发许可：全局同时最多 PROXY_GLOBAL_CONCURRENCY 条代理隧道（借还制）
            _proxy_permit_q = MPQueue()
            for _ in range(PROXY_GLOBAL_CONCURRENCY):
                _proxy_permit_q.put_nowait(1)

            # 直连限速令牌桶：feeder 按 DIRECT_RPS 匀速投放（防直连齐射 541）
            _direct_token_q = MPQueue()
            threading.Thread(target=_direct_token_feeder, args=(_direct_token_q,), daemon=True).start()
            NUM_PROCESSES = 2
            pool = ProcessPoolExecutor(
                max_workers=NUM_PROCESSES,
                initializer=worker_init,
                initargs=(
                    _mp_proxy_queue,
                    _session_sets_queue,
                    _proxy_permit_q,
                    _direct_token_q,
                    {code: region_snapshot(code) for code in REGIONS},
                ),
            )
            print(f"[*] 进程池已启动：{NUM_PROCESSES} 个进程 | 阶段1 纯直连 | "
                  f"阶段2 代理优先(全局并发≤{PROXY_GLOBAL_CONCURRENCY}) + 直连兜底({DIRECT_RPS:.0f}/s)")

        print("\n" + "=" * 50)
        print(">>> 启动常驻抓取模式：先全国(CN)后香港(HK)循环抓取（按 Ctrl+C 停止）<<<")
        print("=" * 50)

        while True:
            round_start = time.time()
            round_records = 0
            n_empty_regions = 0          # 本轮「0 输出」的地区数（写保护熔断/全失败）
            print(f"\n>>>>>>> 开始第 {round_idx} 轮抓取 | 当前已累计抓取: {total_records} 条 <<<<<<<")

            # 顺序：先抓完国内全部城市 → 再抓香港 → 下一轮继续国内 → 循环往复
            for r_code in ["CN", "HK"]:
                if r_code in REGIONS:
                    try:
                        count = crawl_region(
                            r_code, REGIONS[r_code], round_idx, pool, _refresh_generation
                        )
                        round_records += count
                        total_records += count
                        if count == 0:
                            n_empty_regions += 1
                        else:
                            n_empty_regions = 0
                    except Exception as err:
                        print(f"[{r_code}] 本轮发生未捕获异常: {err}，继续尝试下一地区...")
                        n_empty_regions += 1

            # ★ 轮间熔断：连续 2 个地区 0 输出 = 本机 IP 被 Akamai 全面标记，
            #   继续高频跑只会加深标记。休眠 4 分钟等 IP 信誉自然衰减 + 代理池换血，
            #   然后自动恢复（Akamai IP 标记一般 10-30 分钟内解除）
            if n_empty_regions >= 2:
                print(f"\n[熔断] 连续 2 个地区 0 输出 → 本机 IP 疑似被 Akamai 全面标记，"
                      f"休眠 240s 等 IP 信誉恢复后自动继续 ...")
                time.sleep(240)

            elapsed_round = time.time() - round_start
            total_elapsed_min = (time.time() - start_time) / 60
            print(f"\n[统计] 第 {round_idx} 轮完成，耗时 {elapsed_round:.1f} 秒，本轮抓取: {round_records} 条。")
            print(f"[统计] 累计已运行 {total_elapsed_min:.1f} 分钟，总计入库: {total_records} 条记录。")

            round_idx += 1
            print(f"[*] 等待 {LOOP_INTERVAL_SECONDS} 秒后进入下一轮抓取...")
            time.sleep(LOOP_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        print("\n\n[!] 收到用户中断信号 (Ctrl+C)，准备退出...")
    finally:
        if pool:
            pool.shutdown(wait=False, cancel_futures=True)
        if _provider:
            _provider.close()
        print(f"[*] 进程池与 Playwright provider 已关闭。总计爬取: {total_records} 条数据。")


if __name__ == "__main__":
    main()







