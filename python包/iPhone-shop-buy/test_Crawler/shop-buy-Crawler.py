# -*- coding: utf-8 -*-
"""
Apple Store 到店取货库存监控（对齐标准 JSON 结构 & 即爬即推 Kafka 版）
========================================================================
- 单城市/商圈抓取即组装标准化数据推 Kafka
- 全局落盘按标准包结构 (round, dataSource, collectTime, items...) 保存
- 补齐 screen / color / imgUrl 字段并格式化时区时间
- 并发抓取 + Cookie 池自动轮换（541/4xx 时切换新鲜 cookie）
"""
from __future__ import annotations

import time
import random
import base64
import re
import json
import os
import threading
import importlib.util
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed

# =============================================================
# 0. HTTP 客户端兼容层
# =============================================================
USE_CURL_CFFI = False
try:
    from curl_cffi import requests as http_lib
    USE_CURL_CFFI = True
except ImportError:
    import requests as http_lib

# =============================================================
# 0.1 Kafka 生产者集成
# =============================================================
try:
    from common.kafaka import get_mq_producer
    from company_mq_sdk import MqError, MqProduceError
except Exception:   
    get_mq_producer = None
    MqError = Exception
    MqProduceError = Exception

KAFKA_TOPIC_IPHONE_PICKUP = "stock-report"

# =============================================================
# 0.5 调试输出开关
# =============================================================
DEBUG_DUMP = False
DEBUG_MAX_CHARS = 1000
DEBUG_PRETTY_JSON = True
OUTPUT_DIR = "./output"
SINGLE_OUTPUT_FILE = os.path.join(OUTPUT_DIR, "inventory_latest.json")

# =============================================================
# 1. 代理 API 与重试配置
# =============================================================
API_URL = (
    'http://v2.api.juliangip.com/company/dynamic/getips'
    '?auto_white=1&num=10&pt=1&result_type=json&split=1'
    '&trade_no=1414309551592750&sign=d962ea68da72d08ba046384fba6e1452'
)

CONNECT_TIMEOUT = 8
READ_TIMEOUT = 15
MAX_PROXY_RETRIES = 3
PROXY_API_TIMEOUT = 10
PROXY_TEST_TIMEOUT = (5, 8)
PROXY_POOL_SIZE = 10

MAX_CONSECUTIVE_541 = 3
COOLDOWN_541_SECONDS = 300
COOLDOWN_PROXY_DOWN_SECONDS = 60
MAX_CONSECUTIVE_PROXY_FAIL = 5

PROXY_TEST_URLS = [
    "https://www.apple.com.cn/robots.txt",
    "https://www.apple.com/robots.txt",
]

# =============================================================
# 1.1 并发与 Cookie 池配置
# =============================================================
CONCURRENCY = 10                 # 并发抓取商圈数
COOKIE_POOL_MIN = 2              # 每个 region 最少保有 cookie 数
COOKIE_POOL_MAX = 4              # 每个 region 最多保有 cookie 数
MAX_COOKIE_SWITCH_PER_REQ = 3    # 单次请求最多切换 cookie 次数
REQUEST_INTERVAL = (0.1, 0.3)    # 单请求间随机间隔（秒）
ROUND_INTERVAL = 3               # 轮次间隔（秒）
COOKIE_REFRESH_COOLDOWN = 3      # 同一 cookie 刷新冷却（秒）

# 代理 API（cookie warmer 用，与主爬取代理同源）
COOKIE_WARMER_PROXY_API = (
    'http://v2.api.juliangip.com/company/dynamic/getips'
    '?auto_white=1&num=2&pt=1&result_type=json&split=1'
    '&trade_no=1414309551592750&sign=d962ea68da72d08ba046384fba6e1452'
)

def _make_timeout(connect, read):
    return max(connect, read) if USE_CURL_CFFI else (connect, read)

# =============================================================
# 2. 地区商品映射
# =============================================================
SHARED_COOKIE = (
    'as_pcts=Wj0UvRnWDtcNN4Hbx08yH9q-sc49BOinFFCkeXFXG8ynJTf:XiWVPd45:Q5fFiI3yg9ZqaGe0TRL2XnVlACFChxfYPaE:KeorHt7FMEajvrWSjN+jgKYA8E9IKLXyOrBGL9Kb02i4dat9HVqqu8ZSu9nVqkBOiFlGrKEy9LjLkf24FxCFjChmVtAQWLaBGM7TLW5Cf8OD-S0lY3VwSqs5; as_loc=fd0f00db9bf0be95b38f89df7e88a1c0488fc4dd229c7a4af8df3553f002381480e018507e28d97e8bb18aae5eaa6b7f7feb5bcd4961b2572e08ede821cedcb3fc246b6f288156af4c745470fddf50ff776eb32d20687e7b873f494988bfe6d456c2bd30e2f405d78650e960b3cb59321922a655ae268bec920edce54ed0e801; shld_bt_m=S20-3lChZpPImb-Wcy-NmQ|1792924282|2kxBuKYqHD6ajR2zrVDGIw|FpCTBHrdR4KdvWKpI7A22nMjWRg; geo=CN; shld_bt_ck=s3itMUt4fEQeEqX18W0U0w|1792927246|yGGMSV7N46j-oZ2uEOeDy3k2677Zhe3oVh79CEO-faHjMSgHPYSYnoTGP65HLDFe09F1GBsIjWqlK5RkgnQpKsnlem7s_sbittiUw2KZKBkRA1Tuamvvk7Fpp60kNKLEDDslSM8CnHYOw6WmDnOkQ-b4UQhK3nEB3-VphgVRfgA6VbRY_s7_S9WzEr8c66z3dsUIhenbH-zRIBReEHgVkAIZART0JRtokuVwvrfnEsKRqCcOqHj4moJwwh1BiAIaEclsoPkpXVJ0Suf1DYmH-xShX0g6P9Tztrxz8HzdnbzMz2ADY5zZOEa3ts6NeNE8-Nega63TA0g6o2m_9Jo1hP2eMo_t7cVwfWqInfILLtIUEJBBbU163VtcY4CUOjBi81eufkYP1tNFaU_iD7Mn54GCtKpua94uf0Ml5wXT_yV1ugnfeBIc01Gwr-KE91c0_GMAMG9H8xLEDvdeuE1Vn3gd3WSkvTDDeEMu8Jz6wGpNR_CbEaT0JIqBvYAPCcZYojWcrjWAidMZyqG5QtKKPM-9mW4GIsFVQac-Rmbr_Wg|aC5Dlhk2yVEt4AulnKLn7dCXc5Q; dssid2=3e4334f8-25c4-325a-e406-4d7dee586b33; dssf=1; as_dc=ucp4; rtsid=%7BHK%3D%7Bt%3Da%3Bi%3DR499%3B%7D%3BCN%3D%7Bt%3Da%3Bi%3DR688%3B%7D%3B%7D'
)

CN_PRODUCT_MAP = {
    # iPhone 18 Pro
    "MJT74CH/A": "iPhone 18 Pro 256GB 黑色",
    "MJT84CH/A": "iPhone 18 Pro 256GB 银色",
    "MJTA4CH/A": "iPhone 18 Pro 256GB 冰川蓝色",
    "MJT94CH/A": "iPhone 18 Pro 256GB 勃艮第酒红色",
    "MJTC4CH/A": "iPhone 18 Pro 512GB 黑色",
    "MJTD4CH/A": "iPhone 18 Pro 512GB 银色",
    "MJTF4CH/A": "iPhone 18 Pro 512GB 冰川蓝色",
    "MJTE4CH/A": "iPhone 18 Pro 512GB 勃艮第酒红色",
    "MJTG4CH/A": "iPhone 18 Pro 1TB 黑色",
    "MJTH4CH/A": "iPhone 18 Pro 1TB 银色",
    "MJTK4CH/A": "iPhone 18 Pro 1TB 冰川蓝色",
    "MJTJ4CH/A": "iPhone 18 Pro 1TB 勃艮第酒红色",
    "MJTL4CH/A": "iPhone 18 Pro 2TB 黑色",
    "MJTM4CH/A": "iPhone 18 Pro 2TB 银色",
    "MJTP4CH/A": "iPhone 18 Pro 2TB 冰川蓝色",
    "MJTN4CH/A": "iPhone 18 Pro 2TB 勃艮第酒红色",

    # iPhone 18 Pro Max
    "MJY64CH/A": "iPhone 18 Pro Max 256GB 黑色",
    "MJY74CH/A": "iPhone 18 Pro Max 256GB 银色",
    "MJY94CH/A": "iPhone 18 Pro Max 256GB 冰川蓝色",
    "MJY84CH/A": "iPhone 18 Pro Max 256GB 勃艮第酒红色",
    "MJYA4CH/A": "iPhone 18 Pro Max 512GB 黑色",
    "MJYC4CH/A": "iPhone 18 Pro Max 512GB 银色",
    "MJYE4CH/A": "iPhone 18 Pro Max 512GB 冰川蓝色",
    "MJYD4CH/A": "iPhone 18 Pro Max 512GB 勃艮第酒红色",
    "MJYF4CH/A": "iPhone 18 Pro Max 1TB 黑色",
    "MJYG4CH/A": "iPhone 18 Pro Max 1TB 银色",
    "MJYJ4CH/A": "iPhone 18 Pro Max 1TB 冰川蓝色",
    "MJYH4CH/A": "iPhone 18 Pro Max 1TB 勃艮第酒红色",
    "MJYK4CH/A": "iPhone 18 Pro Max 2TB 黑色",
    "MJYL4CH/A": "iPhone 18 Pro Max 2TB 银色",
    "MJYN4CH/A": "iPhone 18 Pro Max 2TB 冰川蓝色",
    "MJYM4CH/A": "iPhone 18 Pro Max 2TB 勃艮第酒红色",

    # iPhone Duo
    "MK2M4CH/A": "iPhone Duo 256GB 星光白色",
    "MK2N4CH/A": "iPhone Duo 256GB 夜空色",
    "MK2P4CH/A": "iPhone Duo 512GB 星光白色",
    "MK2Q4CH/A": "iPhone Duo 512GB 夜空色",
    "MK2T4CH/A": "iPhone Duo 1TB 星光白色",
    "MK2U4CH/A": "iPhone Duo 1TB 夜空色",
    "MK2V4CH/A": "iPhone Duo 2TB 星光白色",
    "MK2W4CH/A": "iPhone Duo 2TB 夜空色",
}

HK_PRODUCT_MAP = {
    # iPhone 18 Pro (ZA/A)
    "MJT74ZA/A": "iPhone 18 Pro 256GB 黑色",
    "MJT84ZA/A": "iPhone 18 Pro 256GB 银色",
    "MJTA4ZA/A": "iPhone 18 Pro 256GB 冰川蓝色",
    "MJT94ZA/A": "iPhone 18 Pro 256GB 勃艮第酒红色",
    "MJTC4ZA/A": "iPhone 18 Pro 512GB 黑色",
    "MJTD4ZA/A": "iPhone 18 Pro 512GB 银色",
    "MJTF4ZA/A": "iPhone 18 Pro 512GB 冰川蓝色",
    "MJTE4ZA/A": "iPhone 18 Pro 512GB 勃艮第酒红色",
    "MJTG4ZA/A": "iPhone 18 Pro 1TB 黑色",
    "MJTH4ZA/A": "iPhone 18 Pro 1TB 银色",
    "MJTK4ZA/A": "iPhone 18 Pro 1TB 冰川蓝色",
    "MJTJ4ZA/A": "iPhone 18 Pro 1TB 勃艮第酒红色",
    "MJTL4ZA/A": "iPhone 18 Pro 2TB 黑色",
    "MJTM4ZA/A": "iPhone 18 Pro 2TB 银色",
    "MJTP4ZA/A": "iPhone 18 Pro 2TB 冰川蓝色",
    "MJTN4ZA/A": "iPhone 18 Pro 2TB 勃艮第酒红色",

    # iPhone 18 Pro Max (ZA/A)
    "MJY64ZA/A": "iPhone 18 Pro Max 256GB 黑色",
    "MJY74ZA/A": "iPhone 18 Pro Max 256GB 银色",
    "MJY94ZA/A": "iPhone 18 Pro Max 256GB 冰川蓝色",
    "MJY84ZA/A": "iPhone 18 Pro Max 256GB 勃艮第酒红色",
    "MJYA4ZA/A": "iPhone 18 Pro Max 512GB 黑色",
    "MJYC4ZA/A": "iPhone 18 Pro Max 512GB 银色",
    "MJYE4ZA/A": "iPhone 18 Pro Max 512GB 冰川蓝色",
    "MJYD4ZA/A": "iPhone 18 Pro Max 512GB 勃艮第酒红色",
    "MJYF4ZA/A": "iPhone 18 Pro Max 1TB 黑色",
    "MJYG4ZA/A": "iPhone 18 Pro Max 1TB 银色",
    "MJYJ4ZA/A": "iPhone 18 Pro Max 1TB 冰川蓝色",
    "MJYH4ZA/A": "iPhone 18 Pro Max 1TB 勃艮第酒红色",
    "MJYK4ZA/A": "iPhone 18 Pro Max 2TB 黑色",
    "MJYL4ZA/A": "iPhone 18 Pro Max 2TB 银色",
    "MJYN4ZA/A": "iPhone 18 Pro Max 2TB 冰川蓝色",
    "MJYM4ZA/A": "iPhone 18 Pro Max 2TB 勃艮第酒红色",

    # iPhone Duo (ZA/A)
    "MK2E4ZA/A": "iPhone Duo 256GB 星光白色",
    "MK294ZA/A": "iPhone Duo 256GB 夜空色",
    "MK2F4ZA/A": "iPhone Duo 512GB 星光白色",
    "MK2A4ZA/A": "iPhone Duo 512GB 夜空色",
    "MK2G4ZA/A": "iPhone Duo 1TB 星光白色",
    "MK2C4ZA/A": "iPhone Duo 1TB 夜空色",
    "MK2H4ZA/A": "iPhone Duo 2TB 星光白色",
    "MK2D4ZA/A": "iPhone Duo 2TB 夜空色",
}

CN_LOCATIONS = [
    "广东 深圳 南山区", "广东 深圳 罗湖区", "广东 广州 天河区",
    "上海 上海 浦东新区", "上海 上海 黄浦区", "上海 上海 静安区",
    "北京 北京 朝阳区", "北京 北京 西城区",
    "江苏 苏州 姑苏区", "江苏 无锡 梁溪区", "江苏 南京 玄武区",
    "浙江 杭州 上城区", "浙江 宁波 鄞州区",
    "四川 成都 锦江区", "重庆 重庆 江北区",
    "湖北 武汉 江汉区", "陕西 西安 碑林区", "湖南 长沙 芙蓉区"
]

HK_LOCATIONS = ["中環", "銅鑼灣", "尖沙咀", "九龍塘", "沙田"]

REGIONS = {
    "CN": {
        "name": "中国大陆",
        "fulfillment_url": "https://www.apple.com.cn/shop/fulfillment-messages",
        "origin": "https://www.apple.com.cn",
        "referer": "https://www.apple.com.cn/shop/buy-iphone",
        "cookie": SHARED_COOKIE,
        "locations": CN_LOCATIONS,
        "products": CN_PRODUCT_MAP,
    },
    "HK": {
        "name": "香港",
        "fulfillment_url": "https://www.apple.com/hk/shop/fulfillment-messages",
        "origin": "https://www.apple.com",
        "referer": "https://www.apple.com/hk/shop/buy-iphone",
        "cookie": SHARED_COOKIE,
        "locations": HK_LOCATIONS,
        "products": HK_PRODUCT_MAP,
    },
}

BASE_HEADERS = {
    'User-Agent': (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/140.0.0.0 Safari/537.36"
    ),
    'Accept': "application/json, text/javascript, */*; q=0.01",
    'Accept-Language': "zh-CN,zh;q=0.9,zh-HK;q=0.8,zh-TW;q=0.7",
    'Accept-Encoding': "gzip, deflate",
    'X-Requested-With': "XMLHttpRequest",
    'sec-ch-ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
    'sec-ch-ua-mobile': "?0",
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': "empty",
    'sec-fetch-mode': "cors",
    'sec-fetch-site': "same-origin",
    'Priority': "u=1, i",
    'Connection': "keep-alive",
}

def get_iso_time():
    """生成对齐示例的 ISO 8601 带时区时间戳 (如 2026-10-20T11:30:07+08:00)"""
    tz = timezone(timedelta(hours=8))
    return datetime.now(tz).strftime("%Y-%m-%dT%H:%M:%S+08:00")

def build_headers(region_key, session: CookieSession = None):
    """构建请求头。优先使用预热 session 的 headers+cookie，否则回退 BASE_HEADERS+SHARED_COOKIE"""
    region = REGIONS[region_key]
    if session is not None and session.cookie_str:
        # 以预热 headers 为底（更贴近真实浏览器），key 统一小写避免重复
        h = {}
        for k, v in (session.headers or {}).items():
            h[k.lower()] = v
        h["cookie"] = session.cookie_str
        # 强制覆盖 region 相关头（预热 header 的 referer 可能是 /hk-zh/，需对齐 crawler 的 /hk/）
        h["origin"] = region["origin"]
        h["referer"] = region["referer"]
        return h
    # 回退：硬编码 cookie
    h = BASE_HEADERS.copy()
    h["Cookie"] = region["cookie"]
    h["Origin"] = region["origin"]
    h["Referer"] = region["referer"]
    return h

def build_session():
    if USE_CURL_CFFI:
        for ver in ["chrome131", "chrome124", "chrome120"]:
            try:
                return http_lib.Session(impersonate=ver)
            except Exception:
                continue
        return http_lib.Session()
    else:
        session = http_lib.Session()
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        retry = Retry(total=2, backoff_factor=0.5, status_forcelist=[500, 502, 503, 504])
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

SESSION = build_session()

# =============================================================
# 2.5 Cookie / Session 池化管理（从 iPhone-bay-crawler-cookie.py 预热）
# =============================================================
def _load_cookie_warmer():
    """动态导入 iPhone-bay-crawler-cookie.py（文件名含连字符，需 importlib）"""
    here = os.path.dirname(os.path.abspath(__file__))
    warmer_path = os.path.join(here, "iPhone-bay-crawler-cookie.py")
    if not os.path.exists(warmer_path):
        return None
    try:
        spec = importlib.util.spec_from_file_location("iphone_bay_cookie_warmer", warmer_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception as e:
        print(f"⚠️ 加载 cookie warmer 失败: {e}")
        return None

_cookie_warmer_mod = _load_cookie_warmer()
AppleSessionProvider = getattr(_cookie_warmer_mod, "AppleSessionProvider", None) if _cookie_warmer_mod else None
WARMER_REGION_PROFILES = getattr(_cookie_warmer_mod, "REGION_PROFILES", {}) if _cookie_warmer_mod else {}


class CookieSession:
    """一次预热得到的会话凭证：headers（不含 cookie）+ cookie 字符串"""
    __slots__ = ("headers", "cookie_str", "region", "created_at")

    def __init__(self, headers: dict, cookie_str: str, region: str):
        self.headers = headers or {}
        self.cookie_str = cookie_str or ""
        self.region = region
        self.created_at = time.time()

    def is_fresh(self, ttl: float = 600) -> bool:
        return (time.time() - self.created_at) < ttl

    def cookie_dict(self) -> dict:
        d = {}
        for pair in self.cookie_str.split(";"):
            pair = pair.strip()
            if "=" in pair:
                k, v = pair.split("=", 1)
                d[k.strip()] = v.strip()
        return d


class SessionPool:
    """单 region 的线程安全 cookie 池：可用列表 + 失效冷却"""

    def __init__(self, region: str, min_size: int = COOKIE_POOL_MIN, max_size: int = COOKIE_POOL_MAX):
        self.region = region
        self.min_size = min_size
        self.max_size = max_size
        self._available = []          # list[CookieSession]
        self._lock = threading.Lock()
        self._stop = threading.Event()

    def acquire(self):
        """取一个可用 session；池空返回 None"""
        with self._lock:
            while self._available:
                s = self._available.pop()
                if s.is_fresh():
                    return s
                # 过期的丢弃
            return None

    def release(self, session: CookieSession, is_bad: bool = False):
        """归还 session；is_bad=True 表示该 cookie 已被风控，直接丢弃"""
        if session is None:
            return
        with self._lock:
            if is_bad or self._stop.is_set():
                return
            if len(self._available) < self.max_size and session.is_fresh():
                self._available.append(session)

    def add(self, session: CookieSession):
        with self._lock:
            if len(self._available) < self.max_size:
                self._available.append(session)

    def size(self) -> int:
        with self._lock:
            return len(self._available)

    def needs_refill(self) -> bool:
        with self._lock:
            return len(self._available) < self.min_size

    def clear(self):
        with self._lock:
            self._available.clear()


class SessionRefresher:
    """后台线程：不断调用 Playwright 预热器，为各 region 补充新鲜 cookie"""

    def __init__(self):
        self.pools = {rk: SessionPool(rk) for rk in REGIONS}
        self._provider = None
        self._threads = []
        self._stop = threading.Event()
        self._warm_lock = threading.Lock()   # 串行化 warmup（playwright sync 非线程安全）
        if AppleSessionProvider is not None:
            try:
                self._provider = AppleSessionProvider(
                    headless=True,
                    proxy_api_url=COOKIE_WARMER_PROXY_API,
                    proxy_check_url="https://www.apple.com/hk-zh/",
                )
            except Exception as e:
                print(f"⚠️ Cookie warmer provider 初始化失败: {e}")
                self._provider = None

    @property
    def available(self) -> bool:
        return self._provider is not None

    def start(self):
        if not self.available:
            print("⚠️ 未启用 cookie 自动刷新（将使用硬编码 SHARED_COOKIE）")
            return
        for rk in REGIONS:
            t = threading.Thread(target=self._refill_loop, args=(rk,), daemon=True, name=f"refill-{rk}")
            t.start()
            self._threads.append(t)
        # 不再同步阻塞预热：后台线程立即开始补充 cookie，
        # 首轮请求若池空则自动回退 SHARED_COOKIE，cookie 就绪后自动切换。
        print("🍪 Cookie 预热器已启动（后台运行，首轮可能使用兜底 cookie）")

    def stop(self):
        self._stop.set()
        for p in self.pools.values():
            p._stop.set()

    def _region_profile(self, region: str):
        """从 warmer 的 REGION_PROFILES 取预热参数，缺失则用 REGIONS 兜底"""
        prof = WARMER_REGION_PROFILES.get(region)
        if prof:
            return prof
        # 兜底：用 crawler 自身的 region 信息拼装
        r = REGIONS[region]
        return {
            "homepage": r["referer"],
            "api_url": r["fulfillment_url"],
            "part_no": next(iter(r["products"].keys())),
            "location": r["locations"][0],
        }

    def _warmup_one(self, region: str):
        """调用一次 Playwright 预热，返回 CookieSession 或 None"""
        if self._provider is None:
            return None
        prof = self._region_profile(region)
        try:
            with self._warm_lock:
                headers, cookies = self._provider.warmup(
                    homepage=prof["homepage"],
                    api_url=prof["api_url"],
                    part_no=prof["part_no"],
                    location=prof["location"],
                    wait_api_timeout=5.0,   # 缩短等待：cookie 就绪即退
                    extra_settle=0.3,       # 缩短收尾等待
                )
        except Exception as e:
            print(f"⚠️ [{region}] cookie 预热异常: {e}")
            return None
        if not cookies:
            return None
        cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
        # headers 里去掉 cookie（由我们统一注入），key 统一小写
        clean_headers = {}
        for k, v in (headers or {}).items():
            kl = k.lower()
            if kl == "cookie":
                continue
            clean_headers[kl] = v
        return CookieSession(clean_headers, cookie_str, region)

    def _refill_loop(self, region: str):
        while not self._stop.is_set():
            pool = self.pools[region]
            if pool.needs_refill():
                s = self._warmup_one(region)
                if s:
                    pool.add(s)
                    print(f"🍪 [{region}] 预热 cookie 成功 (pool={pool.size()})")
                else:
                    time.sleep(2)
            else:
                time.sleep(1)

    def get_session(self, region: str):
        """对外接口：取一个 session；池空返回 None"""
        return self.pools[region].acquire()

    def release_session(self, session: CookieSession, is_bad: bool = False):
        if session is None:
            return
        self.pools[session.region].release(session, is_bad=is_bad)


# 全局 refresher 单例（懒加载，避免 import 时启动 playwright）
_session_refresher: SessionRefresher = None


def get_session_refresher() -> SessionRefresher:
    global _session_refresher
    if _session_refresher is None:
        _session_refresher = SessionRefresher()
    return _session_refresher

# =============================================================
# 3. 字段规则映射（完全对齐标准 JSON）
# =============================================================
def _infer_series(title):
    t = title.lower()
    if "duo" in t:
        return "iphone-duo"
    if "18 pro max" in t:
        return "iphone-18-pro-max"
    if "18 pro" in t:
        return "iphone-18-pro"
    if "18" in t:
        return "iphone-18"
    return "iphone"

def _infer_screen(title):
    t = title.lower()
    if "pro max" in t:
        return "6_9inch"
    if "pro" in t:
        return "6_3inch"
    return None

def _infer_color(title):
    t = title.lower()
    if "星光" in t or "star" in t:
        return "starwhite"
    if "夜空" in t or "night" in t:
        return "nightsky"
    if "黑色" in t or "深空黑" in t:
        return "black"
    if "银色" in t or "silver" in t:
        return "silver"
    if "冰川" in t or "glacier" in t:
        return "glacier"
    if "酒红" in t or "勃艮第" in t or "burgundy" in t:
        return "burgundy"
    return ""

def _infer_storage(title):
    m = re.search(r'(\d+(?:GB|TB))', title, re.IGNORECASE)
    return m.group(1).lower() if m else ""

def _infer_img_url(series, color):
    """根据系列与颜色映射官方规格图 URL 规范"""
    color_map = {
        "starwhite": "star-white",
        "nightsky": "night-sky",
        "black": "black",
        "silver": "silver",
        "glacier": "glacier",
        "burgundy": "burgundy"
    }
    c_part = color_map.get(color, color)
    return (
        f"https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/"
        f"{series}-finish-select-{c_part}-202609?wid=2048&hei=2048&fmt=jpeg&qlt=90"
    )

def _clean_address(store_item):
    addr = store_item.get("address") or {}
    retail_addr = (store_item.get("retailStore") or {}).get("address") or {}

    hk_parts = [addr.get("address2", ""), addr.get("address3", "")]
    if not any(hk_parts):
        hk_parts = [retail_addr.get("street", ""), retail_addr.get("street2", "")]

    if any(hk_parts):
        combined = " ".join([p.strip() for p in hk_parts if p and p.strip()])
        return re.sub(r'\s+', ' ', combined).strip()

    cn_parts = [
        addr.get("state", ""),
        addr.get("city", ""),
        addr.get("district", ""),
        addr.get("street", ""),
        addr.get("street2", "")
    ]
    raw = " ".join([p.strip() for p in cn_parts if p and p.strip()])
    cleaned = re.sub(r'\b\d{6}\b', '', raw)
    return re.sub(r'\s+', ' ', cleaned).strip()

def _clean_business_hours(store_item):
    sh = store_item.get("storeHours")
    if isinstance(sh, dict):
        hours_list = sh.get("hours") or []
        if hours_list and isinstance(hours_list, list):
            h_obj = hours_list[0]
            days = h_obj.get("storeDays", "").rstrip(":")
            timing = h_obj.get("storeTimings", "")
            if days or timing:
                return f"{days}: {timing}".strip()
        return sh.get("storeHoursText", "")
    return ""

# =============================================================
# 4. 数据解析与处理
# =============================================================
def parse_city_response(resp_data, region_key, location):
    content = (resp_data.get("body") or {}).get("content") or {}
    pickup = content.get("pickupMessage") or {}
    stores_list = pickup.get("stores") or []
    if not stores_list:
        return []

    user_loc = pickup.get("userLocation") or {}
    location_name = pickup.get("location") or ""
    dynamic_address = user_loc.get("address") or location_name or location

    city_items = []
    region_products = REGIONS[region_key]["products"]

    for part_no, title in region_products.items():
        series = _infer_series(title)
        color = _infer_color(title)
        sku_entry = {
            "series": series,
            "partNumber": part_no,
            "title": title,
            "screen": _infer_screen(title),
            "color": color,
            "storage": _infer_storage(title),
            "imgUrl": _infer_img_url(series, color),
            "onSale": True,
            "queryAddress": dynamic_address,
            "stores": []
        }

        for store_data in stores_list:
            store_no = store_data.get("storeNumber", "")
            store_name = store_data.get("storeName", "")
            address_str = _clean_address(store_data)
            phone = store_data.get("phoneNumber") or (store_data.get("address") or {}).get("daytimePhone") or ""
            business_hours = _clean_business_hours(store_data)

            parts_availability = store_data.get("partsAvailability") or {}
            part_info = parts_availability.get(part_no)
            if not part_info:
                continue

            supply_status = part_info.get("pickupDisplay", "unavailable")

            # 严格匹配目标格式：unavailable 时 pickupTip 留空
            if supply_status == "available":
                msg_types = part_info.get("messageTypes") or {}
                regular = msg_types.get("regular") or {}
                compact = msg_types.get("compact") or {}
                quote = regular.get("storePickupQuote") or compact.get("storePickupQuote")
                if isinstance(quote, dict):
                    pickup_tip = quote.get("quote") or quote.get("displayName") or ""
                elif isinstance(quote, str) and quote.strip():
                    pickup_tip = quote.strip()
                else:
                    pickup_tip = part_info.get("pickupSearchQuote") or f"今天；Apple {store_name}"
            else:
                pickup_tip = ""

            sku_entry["stores"].append({
                "storeNo": store_no,
                "storeName": store_name,
                "address": address_str,
                "supplyStatus": supply_status,
                "pickupTip": pickup_tip,
                "businessHours": business_hours,
                "phone": phone
            })

        city_items.append(sku_entry)

    return city_items

# =============================================================
# 5. Kafka 推送与标准文件落盘
# =============================================================
def push_city_data_to_kafka(city_items, round_num, start_time_iso):
    """单城市抓完立即打包推送，符合目标 Payload 结构"""
    if not city_items:
        return

    if get_mq_producer is None:
        return

    payload = {
        "round": round_num,
        "dataSource": "apple-official",
        "collectTime": start_time_iso,
        "reportTime": get_iso_time(),
        "ttlSeconds": 180,
        "items": city_items,
    }

    try:
        pass  # Kafka 推送已禁用
        # mq = get_mq_producer()
        # mq.reset_stats()
        # mq.send(KAFKA_TOPIC_IPHONE_PICKUP, payload)
        # mq.flush()
        # print(f"  🚀 [Kafka已推送] 推送 {len(city_items)} 个 SKU 数据包")
    except Exception as e:
        print(f"  ❌ Kafka 推送异常: {e}")

def save_all_to_single_json(all_items, round_num, start_time_iso):
    """将本轮全量数据按标准 JSON 包装格式落盘"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    full_payload = {
        "round": round_num,
        "dataSource": "apple-official",
        "collectTime": start_time_iso,
        "reportTime": get_iso_time(),
        "ttlSeconds": 180,
        "items": all_items
    }

    with open(SINGLE_OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(full_payload, f, ensure_ascii=False, indent=2)

    print(f"\n💾 第 {round_num} 轮数据已全部聚合完毕并落盘：{SINGLE_OUTPUT_FILE}")

# =============================================================
# 6. 网络请求与代理
# =============================================================
_proxy_pool = []
_proxy_lock = threading.Lock()
_proxy_refresh_lock = threading.Lock()
_stats = {k: {"541": 0, "proxy_fail": 0} for k in REGIONS}

def _refresh_proxy_pool():
    global _proxy_pool
    with _proxy_refresh_lock:
        # double-check：可能别的线程刚刷新过
        with _proxy_lock:
            if _proxy_pool:
                return True
        try:
            resp = SESSION.get(API_URL, timeout=PROXY_API_TIMEOUT)
            data = resp.json()
            if data.get("code") != 200 or not data.get("data", {}).get("proxy_list"):
                return False
            ip_list = list(data["data"]["proxy_list"])
            random.shuffle(ip_list)
            with _proxy_lock:
                _proxy_pool = [f"http://{ip}" for ip in ip_list]
            return True
        except Exception:
            return False

def _test_proxy(proxy_url):
    proxies = {"http": proxy_url, "https": proxy_url}
    for url in PROXY_TEST_URLS:
        try:
            r = SESSION.get(url, proxies=proxies, timeout=_make_timeout(*PROXY_TEST_TIMEOUT), headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code < 500:
                return True
        except Exception:
            continue
    return False

def get_proxy():
    attempts = 0
    while attempts < PROXY_POOL_SIZE * 2:
        attempts += 1
        with _proxy_lock:
            if not _proxy_pool:
                need_refresh = True
            else:
                proxy_url = _proxy_pool.pop()
                need_refresh = False
        if need_refresh:
            if not _refresh_proxy_pool():
                time.sleep(1)
                continue
            continue
        if not proxy_url:
            return None
        if _test_proxy(proxy_url):
            return {"http": proxy_url, "https": proxy_url}
    return None

def fetch_city_inventory_raw(region_key, location):
    """
    抓取单商圈库存。
    - 从 SessionPool 获取预热 cookie；541/4xx 时标记该 cookie 失效并切换下一个
    - 切换次数用尽后回退到硬编码 SHARED_COOKIE
    - 代理每次请求独立获取（IP 维度分散）
    """
    region = REGIONS[region_key]
    st = _stats[region_key]
    url = region["fulfillment_url"]
    parts_params = {f'parts.{i}': p for i, p in enumerate(region["products"].keys())}
    params = {
        'pl': "true",
        'src': "apd",
        'mts.0': "regular",
        'mts.1': "compact",
        'location': location,
        **parts_params,
    }

    refresher = get_session_refresher()
    session = None          # 当前使用的 CookieSession
    cookie_switches = 0     # 已切换 cookie 次数
    use_fallback = False    # 是否已回退到 SHARED_COOKIE

    for attempt in range(1, MAX_PROXY_RETRIES + MAX_COOKIE_SWITCH_PER_REQ + 1):
        # ---------- 获取 / 切换 cookie ----------
        if session is None and not use_fallback:
            session = refresher.get_session(region_key)
            if session is None:
                use_fallback = True

        headers = build_headers(region_key, session if not use_fallback else None)

        # ---------- 获取代理 ----------
        proxies = get_proxy()
        if not proxies:
            st["proxy_fail"] += 1
            time.sleep(random.uniform(*REQUEST_INTERVAL))
            continue

        try:
            resp = SESSION.get(
                url,
                params=params,
                headers=headers,
                proxies=proxies,
                timeout=_make_timeout(CONNECT_TIMEOUT, READ_TIMEOUT),
            )

            # 541 = Apple 风控，判定为 cookie 失效，切换
            if resp.status_code == 541:
                st["541"] += 1
                if not use_fallback and session is not None:
                    refresher.release_session(session, is_bad=True)
                    session = None
                cookie_switches += 1
                if cookie_switches >= MAX_COOKIE_SWITCH_PER_REQ:
                    use_fallback = True
                time.sleep(random.uniform(*REQUEST_INTERVAL))
                continue

            # 其它 4xx/5xx：可能是代理问题，也可能 cookie 问题；先切 cookie 再试
            if resp.status_code >= 400:
                if not use_fallback and session is not None:
                    refresher.release_session(session, is_bad=True)
                    session = None
                cookie_switches += 1
                if cookie_switches >= MAX_COOKIE_SWITCH_PER_REQ:
                    use_fallback = True
                time.sleep(random.uniform(*REQUEST_INTERVAL))
                continue

            # 成功
            st["541"] = 0
            st["proxy_fail"] = 0
            if not use_fallback and session is not None:
                refresher.release_session(session, is_bad=False)
            return resp.json()

        except Exception:
            # 网络异常不归因于 cookie，归还 session
            if not use_fallback and session is not None:
                refresher.release_session(session, is_bad=False)
                session = None
            time.sleep(random.uniform(*REQUEST_INTERVAL))
            continue

    # 全部尝试失败
    if not use_fallback and session is not None:
        refresher.release_session(session, is_bad=False)
    st["proxy_fail"] += 1
    return None

# =============================================================
# 7. 主监控循环（并发 + Cookie 自动轮换）
# =============================================================
def _fetch_one(region_key, location, round_count, round_start_iso):
    """单商圈抓取+解析+Kafka 推送，供线程池调用；返回 city_items 或 None"""
    raw_data = fetch_city_inventory_raw(region_key, location)
    if not raw_data:
        return None
    city_items = parse_city_response(raw_data, region_key, location)
    if city_items:
        pass  # Kafka 推送已禁用
        # push_city_data_to_kafka(city_items, round_count, round_start_iso)
    return city_items


def main():
    print("🚀 开始监控 Apple Store 到店取货库存（并发 + Cookie 自动轮换版）")

    # 启动 cookie 预热器（后台线程持续补充新鲜 cookie）
    refresher = get_session_refresher()
    refresher.start()

    round_count = 1
    try:
        with ThreadPoolExecutor(max_workers=CONCURRENCY) as executor:
            while True:
                round_start_iso = get_iso_time()
                print(f"\n🔄 第 {round_count} 轮开始 (时间：{round_start_iso})")
                round_all_items = []

                # 收集本轮所有 (region, location) 任务
                tasks = []
                for region_key, region in REGIONS.items():
                    for location in region["locations"]:
                        tasks.append((region_key, location))

                # 提交并发任务
                future_map = {}
                for region_key, location in tasks:
                    f = executor.submit(
                        _fetch_one, region_key, location, round_count, round_start_iso
                    )
                    future_map[f] = (region_key, location)

                # 收集结果
                success_cnt = 0
                fail_cnt = 0
                for f in as_completed(future_map):
                    region_key, location = future_map[f]
                    try:
                        city_items = f.result()
                        if city_items:
                            round_all_items.extend(city_items)
                            success_cnt += 1
                            print(f"  ✅ [{region_key}] {location}: {len(city_items)} SKU")
                        else:
                            fail_cnt += 1
                            print(f"  ❌ [{region_key}] {location}: 无数据")
                    except Exception as e:
                        fail_cnt += 1
                        print(f"  ❌ [{region_key}] {location}: 异常 {e}")

                print(f"  📊 本轮完成：成功 {success_cnt} / 失败 {fail_cnt}")

                # 541 风控冷却（region 级别，单 region 累计 541 超阈值则冷却）
                for region_key in REGIONS:
                    st = _stats[region_key]
                    if st["541"] >= MAX_CONSECUTIVE_541:
                        print(
                            f"🛑 [{region_key}] 累计 541={st['541']}，"
                            f"冷却 {COOLDOWN_541_SECONDS} 秒..."
                        )
                        time.sleep(COOLDOWN_541_SECONDS)
                        st["541"] = 0

                # 全量商圈爬取完毕，按标准格式落盘
                if round_all_items:
                    save_all_to_single_json(round_all_items, round_count, round_start_iso)

                round_count += 1
                time.sleep(ROUND_INTERVAL)

    except KeyboardInterrupt:
        print("\n⏹ 监控已终止。")
    finally:
        refresher.stop()


if __name__ == "__main__":
    main()




