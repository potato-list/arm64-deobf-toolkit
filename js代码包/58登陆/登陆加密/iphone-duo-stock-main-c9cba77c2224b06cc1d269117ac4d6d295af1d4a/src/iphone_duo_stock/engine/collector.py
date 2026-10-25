"""反封控采集引擎：安全请求通道 + 两阶段流水线（阶段1 概要 / 阶段2 库存）。

本模块是 ``apple-go-buy-crawler/list_正式.py`` 反封控内核的移植：

* :class:`CollectorEngine` —— Cookie 票池 / 出口 IP 代理池 / session 缓存 / 541 归因对账 /
  铸票进程（minter）拉起 / 黄金请求形态 / 统一请求入口 :meth:`CollectorEngine.safe_request`；
* :class:`RegionCollector` —— 单地区一整轮采集（SKU 发现 → 阶段1 概要 → 阶段2 库存 →
  合成 items → 写保护判定），产出 :class:`~iphone_duo_stock.models.RegionCollection`。

★ 移植时逐条保留的关键结论（全部有实测依据，详见参考实现注释）：

1. **541 不能一遇到就 evict 票**。本机直连出口 IP 有约 180 请求的 Shield 频次配额，
   超了之后 11 张不同票**同时**全 541、跨域（apple.com.cn 与 apple.com/hk-zh 一起死）
   且不自愈；代理侧同样存在「8 张票 × 52 个出口同时 541，下一轮即 0」的瞬时风暴。
   判据一律是**多票对账**：60s 窗口内 ≥3 张**不同**票达标 → 判 IP 级封控 / 系统性风暴，
   票全部保留，只冷却出口。不足 3 张才判「票不合格」→ evict 换票（零退避）。
2. **该走代理却拿不到出口 IP 时绝不退回直连**。直连会烧掉本机出口配额，而且
   「541 + 没有出口 IP」在归因上无法与「票不合格」区分，旧逻辑因此连锁淘汰 134 张好票。
   正确做法：催一次补拉 + 短睡空等，最多 ``proxy_wait_max`` 次，仍无 IP 才抛
   :class:`RateLimitedError`（且**不计入** attempt）。
3. **session 缓存键必须含 base_url**。cookie 域按 ``path_prefix`` 判定
   （``.apple.com`` vs ``.apple.com.cn``），同一张票跨地区复用旧 session 会让 cookie
   一个都发不出去 → 恒 541。
4. **HK 只接受 ``ua_class="s"``（Safari 系）票**：桌面 Chrome 票在 apple.com 国际站恒 541
   （实测 HK×ua=c 直连 0/7、代理 0/14；HK×ua=s 直连 7/7）。
5. **``PICKUP_BATCH_SIZE=20`` 是「正确性硬上限」而非风控上限**：Apple 只回答
   ``parts.0..parts.19``，超出的 SKU 不报错、不 541，直接静默丢弃。
6. **fulfillment-messages 拿不到响应必须抛 :class:`RateLimitedError`**，绝不能返回
   「结构完整的空字典」—— 那会让批次缺失永远不可见（静默丢批盲区，实测一轮丢 20 批）。
"""

from __future__ import annotations

import collections
import html.parser
import logging
import os
import re
import signal
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urlsplit

from curl_cffi import requests as cr
from curl_cffi.requests.exceptions import RequestException

from ..config import REGIONS, Region, Settings, page_slug
from ..models import PairFetch, RegionCollection
from . import cookie_pool as cp
from . import proxy_pool as pp
from .cookie_pool import CookiePool, Ticket


LOGGER = logging.getLogger(__name__)


# =========================================================
# 常量（与参考实现逐一对齐）
# =========================================================
DEFAULT_IMPERSONATE = "chrome131"  # 票面 impersonate 缺失时的兜底 TLS 指纹

STAT_KEYS = (
    "requests", "ok200", "s541", "s541_proxy", "s500", "other",
    "ticket_swaps", "evicted", "no_ticket", "no_proxy",
)

# ---- 黄金请求形态（逐字节对齐 iOS 真机 Reqable 抓包）----
GOLDEN_ACCEPT = "*/*"
GOLDEN_ACCEPT_LANGUAGE = "zh-CN,zh-Hans;q=0.9"
GOLDEN_PICKUP_PARAMS_BASE = (
    ("fae", "true"), ("pl", "true"), ("mts.0", "regular"), ("mts.1", "compact"),
)
GOLDEN_SEC_FETCH = {
    "sec-fetch-site": "same-origin",
    "sec-fetch-mode": "cors",
    "sec-fetch-dest": "empty",
    "priority": "u=3, i",
}
# 深验证探针（单 SKU 小响应，与 shield_mint.STOREFRONTS 各地区一致）
GOLDEN_CN_PROBE_PART = "MJTA4CH/A"
GOLDEN_CN_PROBE_REFERER = "https://www.apple.com.cn/shop/buy-iphone/iphone-18-pro/mjta4ch/a"
GOLDEN_CN_PROBE_LOCATION = "广东 深圳 南山区"
# ★ 2026-10-24 新增 HK 探针：旧实现只有 CN 口径常量，于是 TARGET_REGIONS=HK 时
#   install_proxy_validator() 直接把深校验关掉 → 补池只剩 favicon 浅校验。
#   而 exp4/exp5 实测：favicon(.com) 通过的 IP 里，只有约一半能真正跑完 8-part
#   fulfillment（80,699B / 国际链路 14~40KB/s）；proxy_pool 文件头的历史曲线也写着
#   「**通过深校验**的 IP 在 ≤45s 龄时 344KB 响应 10/10 全 200」。
#   → HK-only 场景必须有自己的探针，否则池子里一半是废 IP，热路径白烧 30s×4 次重试。
GOLDEN_HK_PROBE_PART = "MK2D4ZA/A"
GOLDEN_HK_PROBE_REFERER = "https://www.apple.com/hk-zh/shop/buy-iphone/iphone-duo"
GOLDEN_HK_PROBE_LOCATION = "中環"
# 地区码 -> (探针料号, 探针 referer, 探针商圈)
GOLDEN_PROBES: dict[str, tuple[str, str, str]] = {
    "CN": (GOLDEN_CN_PROBE_PART, GOLDEN_CN_PROBE_REFERER, GOLDEN_CN_PROBE_LOCATION),
    "HK": (GOLDEN_HK_PROBE_PART, GOLDEN_HK_PROBE_REFERER, GOLDEN_HK_PROBE_LOCATION),
}

# ---- 图片链接（不下载，只输出 2048px 高清主图 URL）----
IMG_CDN_BASE = "https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/"
IMG_DL_PARAMS = {"wid": "2048", "hei": "2048", "fmt": "jpeg", "qlt": "90"}

# ---- 541 多票对账（直连侧 / 代理侧同一套判据）----
DIRECT_541_WINDOW = 60.0     # 滑动窗口（秒）
DIRECT_541_IP_LEVEL = 3      # 窗口内不同票数 ≥ 此值 → 判本机出口 IP 级封控
PROXY_541_WINDOW = 60.0
PROXY_541_STORM_LEVEL = 3    # 窗口内「≥2 出口 541」的不同票数 ≥ 此值 → 判系统性风暴

def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


SESSION_CACHE_MAX = 512      # session 缓存上限（超限直接清空重建）
# ★ 2026-10-24 情况演变（iphone-duo 单机型 / 白天秒拨 IP 高时延）：全部超时改为 env 可调。
#   白天巨量秒拨 IP 实测黄金请求时延 3~43s（新鲜 IP 9/14 通过），旧的 7~15s 硬编码会大面积
#   误杀「慢但能成」的请求 → 概要/发现/深校验超时统一放宽，并在 .env 里按白天实况调大。
PHASE1_JOIN_TIMEOUT = _env_float("CRAWLER_PHASE1_JOIN_TIMEOUT", 60.0)  # 冷启动等阶段1 概要上限（秒）
SUMMARY_TIMEOUT = _env_float("CRAWLER_SUMMARY_TIMEOUT", 7.0)          # updateSummary 单 SKU 小响应
DISCOVERY_TIMEOUT = _env_float("CRAWLER_DISCOVERY_TIMEOUT", 10.0)     # 入口页 / 机型页发现
PICKUP_TIMEOUT = _env_float("CRAWLER_PICKUP_TIMEOUT", 15.0)           # fulfillment-messages 大响应
DEEP_VALIDATE_TIMEOUT = _env_float("CRAWLER_DEEP_VALIDATE_TIMEOUT", 12.0)  # 代理深校验（黄金探针单 SKU）
_DIAG_541_MAX = 6            # 541 现场诊断每地区最多打几次，避免刷屏

# ★ 代理深校验开关：白天秒拨 IP 时延高，深校验（黄金探针 parts=1）既吃 IP 寿命又常超时，
#   反而拖垮补池；单机型 workload 极小（~13 个请求），关掉深校验、只用 favicon 浅校验入池，
#   坏 IP 交给热路径的「换票/换 IP + 波次重提」兜底即可（完整性优先）。夜间可置 1 恢复。
PROXY_DEEP_VALIDATE = _env_bool("CRAWLER_PROXY_DEEP_VALIDATE", True)

DIRECT_BLOCK_COOLDOWN = _env_float("CRAWLER_DIRECT_BLOCK_COOLDOWN", 300.0)
PROXY_STORM_COOLDOWN = _env_float("CRAWLER_PROXY_STORM_COOLDOWN", 60.0)


class RateLimitedError(Exception):
    """票池取不到票 / 换票重试耗尽仍 541 / 代理池耗尽 —— 由波次调度收集后整波重提。"""


# =========================================================
# 任务与结果的数据结构
# =========================================================
@dataclass(frozen=True)
class SeriesTarget:
    """一个机型系列的购买页（阶段1 的 node / referer 都来自这里）。"""

    slug: str
    buy_url: str
    node: str


@dataclass(frozen=True)
class SkuTask:
    """阶段1 的最小任务单元 = 一个 SKU。"""

    sku: str
    target: SeriesTarget


@dataclass
class BatchResult:
    """阶段2 的最小任务单元 = (商圈, 批) 的一次抓取结果。"""

    location: str
    batch_index: int
    status: int
    elapsed_ms: float
    stores_by_sku: dict[str, dict[str, dict[str, Any]]] = field(default_factory=dict)
    store_count: int = 0
    proxy: str = ""
    attempt: int = 0
    error: str = ""

    def to_pair_fetch(self, region_code: str) -> PairFetch:
        return PairFetch(
            region=region_code,
            location=self.location,
            batch_index=self.batch_index,
            status=self.status,
            elapsed_ms=self.elapsed_ms,
            store_count=self.store_count,
            error=self.error,
            proxy=self.proxy,
            attempt=self.attempt,
        )


# =========================================================
# 纯函数工具（无状态，便于单测）
# =========================================================
def appcare_part_numbers(html: str, sku_suffix: str) -> set[str]:
    """挑出页面里属于 **AppleCare+ 服务计划**（非机型）的 part number。

    机型 SKU 与服务计划 SKU 的 part number 形态完全一样（``[A-Z0-9]{4,5}`` + 后缀），
    所以不能靠前缀/正则区分，只能用 Apple 自己的语义标记。购买页里 AppleCare 的
    选择器把服务计划挂在 ``"additionalParams":{"acpart":"SHHY3CH/A"}`` 上。

    2026-10-24 CN 实测（``/tmp/diag_acpart.py``）：
      · iphone-18-pro 页 device_regex=34、acpart={SHHY3CH/A, SHJL3CH/A}
      · iphone-duo    页 device_regex=9、 acpart={SHK93CH/A}
      · 43 - 3 = 40，与参考实现 ``list_正式.py`` 线上产出的 40 个 partNumber **完全一致**
      · 反向校验：参考实现那 40 个真机型 SKU 与 acpart 集合交集为空（零误杀）

    不过滤的后果不是「多抓 3 个」而是「白抓」：服务计划在 updateSummary /
    fulfillment-messages 里永远拿不到机型概要，会让每轮多打 3 次请求，
    并且把 ``skus`` 撑到 43 → 商圈永远凑不满 43 条 items → 完整度判定恒失败。
    """
    pattern = re.compile(
        rf'"acpart"\s*:\s*"([A-Z0-9]{{4,5}}{re.escape(sku_suffix)})"'
    )
    return set(pattern.findall(html))


def chunked(values: list[str], size: int) -> list[list[str]]:
    """按 ``size`` 切批；``size`` 恒为 20（正确性硬上限，见模块 docstring 第 5 条）。"""
    step = max(1, size)
    return [values[i:i + step] for i in range(0, len(values), step)]


def _dig(data: Any, *path: str) -> Any:
    """沿 ``path`` 逐层 ``.get``，任一层缺失 / 非 dict 都返回 ``{}``（falsy）。

    复刻参考实现 ``resp_data.get("body", {}).get("response", {})...`` 的链式取值语义：
    中间层出现 ``None`` 或标量时安全短路，绝不抛 ``AttributeError``。
    """
    node = data
    for key in path:
        if not isinstance(node, dict):
            return {}
        node = node.get(key)
    return node if node is not None else {}


def golden_pickup_params(location: str, skus: list[str]) -> dict[str, str]:
    """fulfillment-messages 的 params（键序与真机一致：fae/pl/mts.0/mts.1/location/parts.N）。"""
    params = dict(GOLDEN_PICKUP_PARAMS_BASE)
    params["location"] = location
    for index, sku in enumerate(skus):
        params[f"parts.{index}"] = sku
    return params


def golden_pickup_headers(referer_url: str) -> dict[str, str]:
    """fulfillment-messages 的 headers（不含 user-agent，由 session 注入票面 UA）。"""
    headers = {
        "accept": GOLDEN_ACCEPT,
        "accept-language": GOLDEN_ACCEPT_LANGUAGE,
        "referer": referer_url,
    }
    headers.update(GOLDEN_SEC_FETCH)
    return headers


def extract_pickup_message(data: Any) -> dict[str, Any]:
    """取响应里的 ``body.content.pickupMessage``，并保证 ``stores`` 一定是 list。"""
    if not isinstance(data, dict):
        return {}
    content = ((data.get("body") or {}).get("content") or {})
    message = content.get("pickupMessage")
    if not isinstance(message, dict):
        message = {}
    if not isinstance(message.get("stores"), list):
        message = dict(message)
        message["stores"] = []
    return message


def parse_pickup_store(store: dict[str, Any], sku: str) -> dict[str, Any]:
    """解析单个门店在指定 SKU 上的库存信息（键序与消息契约逐字节一致）。"""
    addr_obj = store.get("address", {}) or {}
    address = " ".join(
        filter(None, [addr_obj.get("address2", ""), addr_obj.get("address3", "")])
    ).strip()

    parts_dict = store.get("partsAvailability", {}) or {}
    part_info = parts_dict.get(sku)
    if not part_info:
        # 料号大小写 / 后缀差异的兜底匹配（同前缀即同一 SKU）
        for key, value in parts_dict.items():
            if key.upper() == sku.upper() or key.split("/")[0] == sku.split("/")[0]:
                part_info = value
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

    # 契约格式：`{storeDays}: {storeTimings}`，多段用 " | " 连接。
    # 例：「周五-周六: 10:00 - 22:30 | 周一-周四, 周日: 10:00 - 22:00」
    timings: list[str] = []
    for hour in (store.get("storeHours", {}) or {}).get("hours", []) or []:
        days = str(hour.get("storeDays") or "").strip()
        hours = str(hour.get("storeTimings") or "").strip()
        timings.append(f"{days}: {hours}" if days and hours else (days or hours))

    return {
        "storeNo": store.get("storeNumber"),
        "storeName": store.get("storeName"),
        "address": address,
        "supplyStatus": status,
        "pickupTip": quote,
        "businessHours": " | ".join(filter(None, timings)),
        "phone": store.get("phoneNumber"),
    }


def product_image_hd_url(img_url: str | None) -> str | None:
    """由 updateSummary 的图 URL 推导高清主图地址（2048px jpeg，不下载）。"""
    if not img_url:
        return None
    try:
        name = urlsplit(img_url).path.rsplit("/", 1)[-1]
        base = re.sub(r"_AV\d+$", "", name)
        return f"{IMG_CDN_BASE}{base}?{urlencode(IMG_DL_PARAMS)}"
    except Exception:  # pragma: no cover - 兜底不抛
        return img_url


def ua_class_matches(ua_class: str | None, user_agent: str) -> bool:
    """票面 ``ua_class`` 与 user-agent 字符串是否自洽；未知 ua_class 不拦。

    ``"c"`` = Chrome 桌面（UA 含 ``Chrome/`` 或 ``CriOS/``，且不含 iPhone/iPad）；
    ``"s"`` = Safari 系（UA 含 ``Safari/`` 且不含 ``Chrome/``，iOS 与 macOS Safari 都满足）。
    """
    ua = user_agent or ""
    if not ua:
        return False
    if ua_class == "c":
        return ("Chrome/" in ua or "CriOS/" in ua) and "iPhone" not in ua and "iPad" not in ua
    if ua_class == "s":
        return "Safari/" in ua and "Chrome/" not in ua and "CriOS/" not in ua
    return True


class AppleIPhoneLinksParser(html.parser.HTMLParser):
    """从购买入口页收集 ``{prefix}/shop/buy-iphone/...`` 链接。"""

    def __init__(self, path_prefix: str = ""):
        super().__init__()
        self.buy_links: set[str] = set()
        self.path_prefix = path_prefix

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        target_str = f"{self.path_prefix}/shop/buy-iphone/"
        for key, val in attrs:
            if key == "href" and val and target_str in val:
                clean_path = val.split("?")[0].rstrip("/")
                if not any(
                    skip in clean_path for skip in ("accessories", "compare", "trade-in")
                ):
                    self.buy_links.add(clean_path)


# =========================================================
# 采集引擎（票池 + 代理池 + session 缓存 + 安全请求 + 抓取原语）
# =========================================================
class CollectorEngine:
    """线程安全的共享引擎：CN / HK 两个地区的采集器共用同一份票池、代理池与打点。"""

    # 本项目 minter 子进程的 argv 唯一标记（``python -m iphone_duo_stock.engine.cookie_minter``）。
    # ★ 清理遗留进程时**只**认这个标记，且要求它是完整的 argv 元素、argv[0] 是 python
    #   解释器（见 _is_minter_argv）：隔壁参考项目 ``apple-go-buy-crawler/cookie_minter.py``
    #   也在铸票，宽泛的 pkill 模式（如 "cookie_minter"）会误杀它；而子串匹配则会误杀
    #   任何 cmdline 里提到本模块名的进程（实测杀过 grep / shell）。
    MINTER_CMDLINE_MARK = "iphone_duo_stock.engine.cookie_minter"
    # SIGTERM 后等优雅退出的上限：minter 的 _sleep 按 5s 分片可被打断，
    # 加上自身 GRACEFUL_SHUTDOWN_TIMEOUT(10s) → 12s 足够，超了就 SIGKILL。
    MINTER_TERM_TIMEOUT = 12.0

    def __init__(self, settings: Settings, *, probe_region: Region | None = None):
        self.settings = settings
        # 深度代理校验固定打 CN 的黄金探针（单 SKU 小响应）
        self.probe_region = probe_region
        self._cookie_pool: CookiePool | None = None
        self._pool_lock = threading.Lock()
        self._session_lock = threading.Lock()
        self._session_cache: dict[tuple[str, str, str], cr.Session] = {}
        self._stats_lock = threading.Lock()
        self._stats: dict[str, int] = {key: 0 for key in STAT_KEYS}
        # 直连 541 多票对账
        self._direct_lock = threading.Lock()
        self._direct_seen: collections.OrderedDict[str, float] = collections.OrderedDict()
        self._direct_blocked_until = 0.0
        # 代理侧 541 风暴多票对账
        self._storm_lock = threading.Lock()
        self._storm_seen: collections.OrderedDict[str, float] = collections.OrderedDict()
        self._storm_until = 0.0
        # 缓存：region_code -> {"tasks"/"map": ..., "ts": float}
        self._sku_cache: dict[str, dict[str, Any]] = {}
        self._summary_cache: dict[str, dict[str, Any]] = {}
        self._ua_mismatch_seen: set[tuple[str, str]] = set()
        self._ua_lock = threading.Lock()
        # 541 现场诊断节流：每地区最多打 _DIAG_541_MAX 次
        self._diag_lock = threading.Lock()
        self._diag_541_seen: dict[str, int] = {}
        self._minter_proc: subprocess.Popen | None = None
        self._started = False

    # ---------------- 票池 ----------------
    @property
    def cookie_pool(self) -> CookiePool:
        """惰性获取全局 CookiePool 单例（``start()`` 时也会显式初始化一次）。"""
        with self._pool_lock:
            if self._cookie_pool is None:
                self._cookie_pool = CookiePool(auto_start=True)
            return self._cookie_pool

    @property
    def allowed_series_slugs(self) -> set[str]:
        """机型白名单：目标系列折叠到购买页 slug（pro-max 的 SKU 挂在 pro 页面上）。"""
        return {page_slug(series) for series in self.settings.target_series}

    def _purge_offscope_tickets(self, pool: CookiePool) -> None:
        """清掉「本轮不采的地区」的存量票（``TARGET_REGIONS`` 收窄时必做）。

        ★ 为什么必须清：票池是**跨 run 复用**的磁盘目录，上一轮 CN+HK 跑完会留下几十张
          CN 票。若本轮只采 HK，这些 CN 票会：
            1) 把 ``pool.size()`` 撑到水位以上 → minter 认为「池子满了」不补 HK 票；
            2) 撑过预热门槛（``minter_warmup_min_tickets``）→ 阻塞预热被跳过，
               而热路径 ``acquire(storefront="HK")`` 一张 HK 票都拿不到 → HK 全程 541/无票。
          清票后 ``pool.size()`` 才是「HK 真实存量」，minter 会立刻按新配比补票。
        票不要钱（本爬取无需登录），宁可全清重铸，也不留错地区的票。
        """
        wanted = {code.upper() for code in self.settings.target_regions}
        if not wanted:
            return
        dropped: dict[str, int] = {}
        kept = 0
        # 用**这个 pool 实例**的目录（而非模块级 POOL_DIR_ABS）：既保证 evict/refresh
        # 与扫描口径一致，也让单测能注入 tmp 目录。
        pool_dir = pool.pool_dir
        for tid in cp.list_ticket_ids(pool_dir):
            ticket = cp.load_ticket(tid, pool_dir)
            if ticket is None:  # 坏文件/半截 JSON：交给 refresh 的常规剔除，这里不动
                continue
            if (ticket.storefront or "").upper() in wanted:
                kept += 1
                continue
            pool.evict(tid)
            key = ticket.storefront or "?"
            dropped[key] = dropped.get(key, 0) + 1
        pool.refresh(force=True)
        if dropped:
            LOGGER.info(
                "[票池] TARGET_REGIONS=%s → 清掉范围外存量票 %s（%s），保留 %s 张，"
                "清后可用票=%s（minter 将按新配比补票）",
                ",".join(sorted(wanted)), sum(dropped.values()), dropped, kept, pool.size(),
            )
        else:
            LOGGER.info("[票池] 范围外存量票=0，保留 %s 张（可用票=%s）", kept, pool.size())

    def start(self) -> None:
        """启动顺序严格对齐参考实现 ``main()``：票池 → 铸票进程 → 等首票 → 代理池。

        ★ 代理池**必须**在票池就绪之后初始化：预热阶段用「黄金请求形态 + 真票」深度验证
        每个秒拨 IP（favicon 能通 ≠ 业务接口能通），验不过的不入池。
        """
        if self._started:
            return
        self._started = True
        pool = self.cookie_pool
        LOGGER.info(
            "Cookie 票池已启动 dir=%s target=%s min=%s 当前有效票=%s",
            cp.POOL_DIR_ABS, cp.POOL_TARGET, cp.POOL_MIN, pool.size(),
        )
        if self.settings.auto_start_minter:
            # ★ minter 生命周期跟随本次 run：**先清干净再拉起**，不复用遗留进程。
            #   原因：minter 是 start_new_session=True 的脱离进程，上一轮 run 退出后仍活着，
            #   若「检测到在跑就复用」，本次 run 会沿用旧进程启动时读到的 env ——
            #   .env 里调大的 COOKIE_MINT_CONCURRENCY / COOKIE_POOL_TARGET 全部不生效。
            self._kill_stale_minters()
            # ★ 顺序要点：**杀完旧 minter 再清票**。反过来的话，上一轮那个还在按旧配比
            #   （CN=0.85）铸票的 minter 会在「清票 → 杀进程」的窗口里把 CN 票写回来，
            #   池子里又混进范围外的票（撑水位 → 新 minter 少补 HK 票）。
            self._purge_offscope_tickets(pool)
            LOGGER.info(
                "拉起本次 run 专属铸票进程（concurrency=%s target=%s mix=%s）...",
                self.settings.minter_concurrency, self.settings.minter_target,
                self.settings.minter_storefront_mix,
            )
            self.ensure_minter()
        else:
            self._purge_offscope_tickets(pool)
            LOGGER.info("auto_start_minter=False，跳过铸票进程拉起（需自行保证票池有票）")

        first = pool.wait_for_ticket(timeout=cp.POOL_WAIT_TIMEOUT)
        if first is None:
            LOGGER.warning(
                "等待 %.0fs 仍无可用票 reason=%s stats=%s",
                cp.POOL_WAIT_TIMEOUT, pool.pool_status_reason(), pool.stats(),
            )
        else:
            LOGGER.info(
                "票池就绪：%s 张有效票（示例 %s storefront=%s impersonate=%s risk=%s）",
                pool.size(), first.id[:8], first.storefront, first.impersonate,
                first.risk_score,
            )

        if self.settings.use_proxy_pool:
            LOGGER.info("初始化 IP 代理池（真实业务接口深度验证）...")
            self.install_proxy_validator()
            self.init_proxy_pool()
        else:
            LOGGER.warning("代理池已关闭（CRAWLER_USE_PROXY_POOL=0）→ 全程直连（预期 541）")

    def stop(self) -> None:
        """收尾：停代理池与票池扫描线程，并**终止本次 run 拉起的 minter**。

        ★ minter 生命周期跟随 ``uv run iphone-duo-stock``：run 结束就收掉。
          早先这里是「常驻保活，下轮复用」，后果是 run 退出后留下脱离进程，
          下一轮 run 复用它 → .env 的并发/水位调整永不生效（且难排查）。
        """
        if not self._started:
            return
        self._started = False
        try:
            pp.get_pool().stop()
        except Exception as exc:  # pragma: no cover - 收尾不抛
            LOGGER.warning("代理池停止失败: %s: %s", type(exc).__name__, exc)
        pool = self._cookie_pool
        if pool is not None:
            try:
                pool.stop()
            except Exception as exc:  # pragma: no cover
                LOGGER.warning("票池停止失败: %s: %s", type(exc).__name__, exc)
        with self._session_lock:
            self._session_cache.clear()
        self._shutdown_minter()

    # ---------------- 打点 ----------------
    def bump(self, key: str, count: int = 1) -> None:
        with self._stats_lock:
            self._stats[key] = self._stats.get(key, 0) + count

    def stats_snapshot(self, reset: bool = False) -> dict[str, int]:
        with self._stats_lock:
            snapshot = dict(self._stats)
            if reset:
                self._stats = {key: 0 for key in STAT_KEYS}
            return snapshot

    # ---------------- 541 归因：多票对账 ----------------
    def direct_ip_blocked(self) -> bool:
        """本机直连出口 IP 当前是否处于 Shield 封控静默期。"""
        return time.time() < self._direct_blocked_until

    def note_direct_541(self, ticket_id: str) -> bool:
        """记录一次「直连 541」；返回 True = 已判为本机出口 IP 级封控（票无罪）。

        ★ 静默期内的直连 541 一律直接判 IP 级（不再计数、不 evict）：判定发生的那一刻，
        已经有几十个请求在 64 并发里**在途**、出口早已定为直连，它们必然接着 541。
        若不短路，计数器刚被 clear 又要从 1 数起，前几张在途票会被当成「票不合格」误杀。
        """
        now = time.time()
        with self._direct_lock:
            if now < self._direct_blocked_until:
                return True
            for key in [
                key for key, ts in self._direct_seen.items()
                if now - ts > DIRECT_541_WINDOW
            ]:
                del self._direct_seen[key]
            self._direct_seen[ticket_id] = now
            count = len(self._direct_seen)
            if count < DIRECT_541_IP_LEVEL:
                return False
            already = self._direct_blocked_until > now
            self._direct_blocked_until = now + DIRECT_BLOCK_COOLDOWN
            self._direct_seen.clear()
        if not already:
            LOGGER.warning(
                "[直连封控] %.0fs 内已有 %s 张不同票直连 541 → 判定本机出口 IP 被 Apple "
                "Shield 封控（票无罪，全部保留），直连静默 %.0fs 并改走代理池",
                DIRECT_541_WINDOW, count, DIRECT_BLOCK_COOLDOWN,
            )
        return True

    def proxy_541_storm(self) -> bool:
        """代理侧当前是否处于 541 风暴静默期。"""
        return time.time() < self._storm_until

    def note_proxy_541_ticket(self, ticket_id: str) -> bool:
        """记录「这张票已在 ≥2 个不同出口上 541」；返回 True = 判为系统性风暴（票无罪）。"""
        now = time.time()
        with self._storm_lock:
            if now < self._storm_until:
                return True
            for key in [
                key for key, ts in self._storm_seen.items()
                if now - ts > PROXY_541_WINDOW
            ]:
                del self._storm_seen[key]
            self._storm_seen[ticket_id] = now
            count = len(self._storm_seen)
            if count < PROXY_541_STORM_LEVEL:
                return False
            already = self._storm_until > now
            self._storm_until = now + PROXY_STORM_COOLDOWN
            self._storm_seen.clear()
        if not already:
            LOGGER.warning(
                "[541风暴] %.0fs 内已有 %s 张不同票都在 ≥2 个出口上 541 → 判定系统性风暴"
                "（票无罪，全部保留），只冷却出口，静默 %.0fs",
                PROXY_541_WINDOW, count, PROXY_STORM_COOLDOWN,
            )
        return True

    def region_uses_proxy(self, region: Region) -> bool:
        """该地区此刻的请求是否应走代理池（CN / HK 都走；``no_proxy`` 只留给未来地区）。"""
        if not self.settings.use_proxy_pool:
            return False
        return not region.no_proxy or self.direct_ip_blocked()

    # ---------------- 代理取还 ----------------
    def acquire_request_proxy(
        self, region: Region, exclude: set[str] | None = None
    ) -> tuple[str | None, dict[str, str] | None]:
        """为一次请求取出口 IP，返回 ``(raw, proxies_dict)``；取不到则 ``(None, None)``。"""
        if not self.region_uses_proxy(region):
            return None, None
        raw = pp.acquire(exclude=exclude, timeout=self.settings.proxy_acquire_timeout)
        if raw is None:
            self.bump("no_proxy")
            return None, None
        return raw, pp.make_proxy(raw)

    def release_request_proxy(
        self, raw: str | None, ok: bool = True, status: int = 0, elapsed: float = -1.0
    ) -> None:
        """归还在途槽位；``elapsed`` 必须传（区分「秒拨 IP 已到期」与「真·传输抖动」）。"""
        if raw:
            pp.release(raw, ok=ok, status=status, elapsed=elapsed)

    # ---------------- 票获取 / session ----------------
    def acquire_ticket(
        self, region: Region | None = None, exclude: set[str] | None = None
    ) -> Ticket | None:
        """取一张票：优先按 storefront，其次任意票（跨区通用），最后阻塞等待。

        ★ 地区级 ``ua_class`` 硬约束对**兜底取任意票**同样生效，否则 HK 会退回去拿
        CN 的 ``"c"`` 票照样恒 541。``wait_for_ticket`` 不支持 exclude，命中的废票要丢掉。
        """
        pool = self.cookie_pool
        code = region.code if region is not None else None
        ua_class = region.ua_class if region is not None else None
        ticket = (
            pool.acquire(storefront=code, ua_class=ua_class, exclude=exclude)
            if code else None
        )
        if ticket is None:
            ticket = pool.acquire(ua_class=ua_class, exclude=exclude)
        if ticket is None:
            ticket = pool.wait_for_ticket(
                timeout=cp.POOL_WAIT_TIMEOUT, storefront=code, ua_class=ua_class
            )
            if ticket is not None and exclude and ticket.id in exclude:
                ticket = None
        return ticket

    def check_ticket_ua(self, ticket: Ticket, session: cr.Session) -> bool:
        """校验 session 实发 user-agent 与票面 ``ua_class`` / 票面 UA 是否一致。"""
        sess_ua = session.headers.get("user-agent") or ""
        ok_class = ua_class_matches(ticket.ua_class, sess_ua)
        ok_same = bool(sess_ua) and sess_ua == ticket.user_agent
        if ok_class and ok_same:
            return True
        reasons = []
        if not ok_class:
            reasons.append(f"ua_class={ticket.ua_class!r} 与 UA 不自洽")
        if not ok_same:
            reasons.append(
                f"session UA != 票面 UA（票={ticket.user_agent[:40]}... 实发={sess_ua[:40]}...）"
            )
        message = (
            f"[UA 校验] 票 {ticket.id[:8]} storefront={ticket.storefront} "
            f"impersonate={ticket.impersonate} {'；'.join(reasons)} —— 疑似本地编码错误"
        )
        with self._ua_lock:
            key = (str(ticket.ua_class), ticket.id)
            first = key not in self._ua_mismatch_seen
            if first and len(self._ua_mismatch_seen) < 500:
                self._ua_mismatch_seen.add(key)
        if first:
            LOGGER.warning(message)
        return False

    def build_session(
        self, ticket: Ticket, region: Region, proxy: dict[str, str] | None = None
    ) -> cr.Session:
        """按票构造 session：impersonate / user-agent 全取票面值，cookie 按 COOKIE_MODE 注入。"""
        session = cr.Session(impersonate=ticket.impersonate or DEFAULT_IMPERSONATE)
        # ★ 恒 False：出口只由 proxy_pool 决定，绝不继承环境变量 http(s)_proxy
        session.trust_env = False
        if proxy:
            session.proxies = proxy
        session.headers.update(region.header_items())
        session.headers["user-agent"] = ticket.user_agent
        self.check_ticket_ua(ticket, session)
        for key, value in self.cookie_pool.cookies_to_send(ticket).items():
            session.cookies.set(key, value, domain=region.cookie_domain, path="/")
        return session

    def get_ticket_session(
        self, ticket: Ticket, region: Region, proxy: dict[str, str] | None = None
    ) -> cr.Session:
        """按 ``(票 id, base_url, 代理)`` 全局缓存 session；票被 evict 后自动剪枝。"""
        proxy_key = (proxy or {}).get("https") or "direct"
        key = (ticket.id, region.base_url, proxy_key)
        with self._session_lock:
            cached = self._session_cache.get(key)
            if cached is not None:
                return cached
            evicted = self.cookie_pool.evicted_ids()
            if evicted:
                for cached_key in [
                    cached_key for cached_key in self._session_cache
                    if cached_key[0] in evicted
                ]:
                    del self._session_cache[cached_key]
            if len(self._session_cache) >= SESSION_CACHE_MAX:
                self._session_cache.clear()
            session = self.build_session(ticket, region, proxy)
            self._session_cache[key] = session
            return session

    def drop_ticket_sessions(self, ticket_id: str) -> None:
        """票作废后清掉它名下的所有 session 缓存。"""
        with self._session_lock:
            for key in [key for key in self._session_cache if key[0] == ticket_id]:
                del self._session_cache[key]

    # ---------------- 541 现场诊断 ----------------
    def diag_541(
        self,
        region: Region,
        url: str,
        ticket: Ticket,
        proxy_raw: str | None,
        session: cr.Session,
        resp: cr.Response,
    ) -> None:
        """把一次 541 的现场证据全打出来：实发头 / session cookie 域 / 票面 cookie。

        排查目标：隔离复现（同票、同 SKU、同商圈、同 ``build_session`` 路径）恒 200，
        而爬虫进程内恒 541 —— 差异只可能在「实发出去的字节」上，故直接取
        ``resp.request.headers``（curl_cffi 保留的最终请求头）做对账。
        诊断本身绝不能影响主流程：所有读取都包 try/except。
        """
        with self._diag_lock:
            seen = self._diag_541_seen.get(region.code, 0)
            if seen >= _DIAG_541_MAX:
                return
            self._diag_541_seen[region.code] = seen + 1
            index = seen + 1
        try:
            real_headers = dict(getattr(resp.request, "headers", None) or {})
        except Exception as exc:  # pragma: no cover - 诊断不抛
            real_headers = {"<读取实发头失败>": repr(exc)}
        try:
            jar = [(c.name, c.domain) for c in session.cookies.jar]
        except Exception as exc:  # pragma: no cover
            jar = [("<读取 jar 失败>", repr(exc))]
        sent_cookie = real_headers.get("cookie") or real_headers.get("Cookie")
        cookie_names = (
            sorted(part.split("=", 1)[0].strip() for part in sent_cookie.split(";"))
            if sent_cookie else []
        )
        LOGGER.warning(
            "[541诊断/%s] %s %s 票=%s sf=%s ua=%s imp=%s risk=%s 出口=%s",
            index, region.code, url.rsplit("/", 1)[-1], ticket.id[:8], ticket.storefront,
            ticket.ua_class, ticket.impersonate,
            getattr(ticket, "risk_score", "?"), proxy_raw or "直连",
        )
        LOGGER.warning(
            "[541诊断] 实发头 %s 个: %s",
            len(real_headers), sorted(k.lower() for k in real_headers),
        )
        LOGGER.warning("[541诊断] 实发 cookie 名 %s: %s", len(cookie_names), cookie_names)
        LOGGER.warning(
            "[541诊断] 票面 cookie 名 %s: %s",
            len(ticket.cookies or {}), sorted((ticket.cookies or {}).keys()),
        )
        LOGGER.warning("[541诊断] session jar(name,domain): %s", jar)
        LOGGER.warning(
            "[541诊断] 实发 UA=%s",
            str(real_headers.get("user-agent") or real_headers.get("User-Agent"))[:90],
        )
        LOGGER.warning(
            "[541诊断] 实发 referer=%s",
            str(real_headers.get("referer") or real_headers.get("Referer"))[:90],
        )
        LOGGER.warning(
            "[541诊断] 实发 accept-encoding=%s priority=%s",
            real_headers.get("accept-encoding"), real_headers.get("priority"),
        )
        LOGGER.warning("[541诊断] 请求 URL=%s", str(getattr(resp.request, "url", url))[:200])

    # ---------------- 统一请求入口 ----------------
    def safe_request(
        self,
        region: Region,
        method: str,
        url: str,
        *,
        risky: bool = True,
        trace: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> cr.Response | None:
        """统一请求入口（线程安全）：每次请求都从票池取一张票构造 session。

        - **541** → 归因二分：同一张票只在 1 个出口上 541 判为「出口侧被 Shield 拒」，
          冷却该 IP 并**保留票**换出口重试；在 ≥2 个不同出口上都 541 才判「票的 Shield
          风险分不合格」→ ``pool.evict(票)`` + 零延迟换票。最多 ``MAX_COOKIE_RETRY`` 次，
          全程不退避。直连没有「多出口」可对账，改用**多票对账**（:meth:`note_direct_541`）；
          「≥2 出口 541」同样要过多票对账（:meth:`note_proxy_541_ticket`）判系统性风暴。
        - **500** → 只换票重试（票可能已损坏），不冷却出口（Apple 侧问题）。
        - **407/460/连不通(curl 7/35)** → 冷却该出口 IP 并在本次重试中避开它（``exclude``）。
        - **传输中断(curl 56 reset / curl 28 已收到部分字节)** → 只短避让，**不摘除 IP**。
        - 票池彻底取不到票 / 尝试用尽仍 541 → :class:`RateLimitedError`（由波次调度整波重提）。

        ★ 该走代理却拿不到出口 IP 时**绝不退回直连**，且**不计入** ``attempt``：
          主动催一次补拉 + 短睡空等，最多 ``proxy_wait_max`` 次。
        ★ ``trace`` 由调用方传入空 dict，回填 ``proxy`` / ``attempt`` / ``status``，
          供 :class:`BatchResult` 落库打点（阶段2 的 PairFetch 需要出口与尝试次数）。
        """
        pool = self.cookie_pool
        settings = self.settings
        used: set[str] = set()             # 本次请求已作废的票 id，换票时排除
        bad_proxies: set[str] = set()      # 本次请求已判死的出口 IP，重试时避开
        saw_541 = False
        ticket: Ticket | None = None       # 跨 attempt 保留：只有「票被判死」才置回 None
        ticket_541_proxies: set[str] = set()
        attempt = 0                        # 真正发出过请求的次数（空等代理不计入）
        proxy_wait = 0                     # 因代理池耗尽而空等的次数

        while attempt < cp.MAX_COOKIE_RETRY:
            if ticket is None:
                if attempt > 0:
                    self.bump("ticket_swaps")   # 零延迟换票次数
                ticket = self.acquire_ticket(region, exclude=used)
                if ticket is None:
                    self.bump("no_ticket")
                    LOGGER.warning(
                        "[票池] %s 取不到可用票 reason=%s stats=%s",
                        region.code, pool.pool_status_reason(), pool.stats(),
                    )
                    raise RateLimitedError(f"票池无可用票: region={region.code} url={url}")
                used.add(ticket.id)
                ticket_541_proxies = set()

            use_proxy = risky and self.region_uses_proxy(region)
            proxy_raw, proxy = (
                self.acquire_request_proxy(region, exclude=bad_proxies)
                if use_proxy else (None, None)
            )
            if use_proxy and proxy_raw is None:
                # ★★ 绝不退回直连：本机出口 IP 有 ~180 请求的 Shield 频次配额，超了就
                #   跨票跨域全 541 且不自愈；而「541 + 没有出口 IP」在归因上无法与
                #   「票不合格」区分，旧逻辑因此连锁淘汰 134 张好票（票池 24 → 1 → 熔断）。
                proxy_wait += 1
                if proxy_wait > settings.proxy_wait_max:
                    raise RateLimitedError(
                        f"代理池耗尽，空等 {proxy_wait} 次仍无出口 IP: "
                        f"region={region.code} url={url}"
                    )
                try:
                    pp.get_pool().refill()
                except Exception as exc:  # pragma: no cover - 补拉失败只记日志
                    LOGGER.warning("代理池补拉失败: %s: %s", type(exc).__name__, exc)
                time.sleep(settings.proxy_wait_interval)
                continue

            attempt += 1
            if trace is not None:
                trace["proxy"] = proxy_raw or ""
                trace["attempt"] = attempt
            # session 缓存键含 proxy，换出口自动拿到新 session，无需手动 drop
            session = self.get_ticket_session(ticket, region, proxy)

            self.bump("requests")
            status = 0   # 0=未拿到响应；-1=连不通；-2=传输中断；>0=HTTP 状态码
            t0_req = time.perf_counter()  # ★ 供 proxy_pool 判「瞬时零字节失败 = IP 已到期」
            try:
                try:
                    resp = session.request(method, url, **kwargs)
                except RequestException as exc:
                    err_msg = str(exc)
                    elapsed = time.perf_counter() - t0_req
                    # ★ 区分「连不通/握手就断」与「已收到部分字节后断」，但两者都不再归因带宽：
                    #   真因是**秒拨 IP 到期回收**（66~69s 死亡悬崖，失败耗时全是 0.02~0.11s
                    #   的零字节 reset）。这里只如实上报 (status, elapsed)，判死/冷却策略
                    #   全交给 proxy_pool。
                    transient = "(56)" in err_msg or ("(28)" in err_msg and "out of" in err_msg)
                    status = -2 if transient else -1
                    self.bump("other")
                    if proxy_raw:
                        bad_proxies.add(proxy_raw)
                    LOGGER.warning(
                        "[请求错误/%s %.2fs] %s 票=%s 出口=%s (%s/%s) %s",
                        "中途断" if transient else "连不通", elapsed, region.code,
                        ticket.id[:8], proxy_raw or "直连", attempt, cp.MAX_COOKIE_RETRY,
                        err_msg[:110],
                    )
                    continue
                except Exception as exc:
                    # 非 RequestException（例如 curl_cffi 内部异常）同样计入打点，
                    # 绝不静默丢弃 —— 静默丢弃正是「批次不全恒 0」盲区的成因。
                    status = -1
                    self.bump("other")
                    if proxy_raw:
                        bad_proxies.add(proxy_raw)
                    LOGGER.warning(
                        "[请求异常 %.2fs] %s 票=%s 出口=%s (%s/%s) %s: %s",
                        time.perf_counter() - t0_req, region.code, ticket.id[:8],
                        proxy_raw or "直连", attempt, cp.MAX_COOKIE_RETRY,
                        type(exc).__name__, str(exc)[:110],
                    )
                    continue

                status = resp.status_code

                if status == 200:
                    self.bump("ok200")
                    if trace is not None:
                        trace["status"] = 200
                    return resp

                if status == 541:
                    # ★ 541 两种成因必须分清，否则要么误杀好票、要么永远杀不掉坏票：
                    #   (a) 票不合格（shld_bt_ck 不是在 jsa.s==30 时签的，或 HK 用了 ua=c）
                    #       → evict 票换票重试；
                    #   (b) 出口 IP 被 Apple Shield 封控 → 冷却/静默出口、**保留票**换出口。
                    #   判据一律是「对账」，绝不用「只有一个出口所以必是票的锅」这种推断。
                    saw_541 = True
                    self.diag_541(region, url, ticket, proxy_raw, session, resp)
                    storm = False
                    if proxy_raw:
                        bad_proxies.add(proxy_raw)
                        ticket_541_proxies.add(proxy_raw)
                        ticket_bad = len(ticket_541_proxies) >= 2
                        if ticket_bad:
                            storm = self.note_proxy_541_ticket(ticket.id)
                            ticket_bad = not storm
                    else:
                        ticket_bad = not self.note_direct_541(ticket.id)
                    if ticket_bad:
                        self.bump("s541")
                        self.bump("evicted")
                        why = (
                            f"已在 {len(ticket_541_proxies)} 个出口上 541，判定 Shield 风险分不合格"
                            if proxy_raw else
                            f"直连 541 且未达多票对账阈值，判定票不合格 ua={ticket.ua_class}"
                        )
                        LOGGER.warning(
                            "[541] %s %s 票=%s 出口=%s %s，作废换票 (%s/%s)",
                            region.code, url.rsplit("/", 1)[-1], ticket.id[:8],
                            proxy_raw or "直连", why, attempt, cp.MAX_COOKIE_RETRY,
                        )
                        pool.evict(ticket.id)
                        self.drop_ticket_sessions(ticket.id)
                        ticket = None
                    else:
                        self.bump("s541_proxy")
                        if storm:
                            blame = "系统性 541 风暴（多票同时发作）"
                        elif proxy_raw:
                            blame = "该出口被 Apple 拉黑"
                        else:
                            blame = "本机直连 IP 被封控"
                        LOGGER.info(
                            "[541/IP] %s %s 票=%s 出口=%s %s，保留票换出口重试 (%s/%s)",
                            region.code, url.rsplit("/", 1)[-1], ticket.id[:8],
                            proxy_raw or "直连(本机IP被封)", blame, attempt, cp.MAX_COOKIE_RETRY,
                        )
                    continue

                if status == 500:
                    self.bump("s500")
                    LOGGER.warning(
                        "[HTTP 500] %s %s 票=%s，换票重试 (%s/%s)",
                        region.code, url.rsplit("/", 1)[-1], ticket.id[:8],
                        attempt, cp.MAX_COOKIE_RETRY,
                    )
                    self.drop_ticket_sessions(ticket.id)
                    ticket = None
                    continue

                if status in (407, 460) and proxy_raw:
                    self.bump("other")
                    LOGGER.warning(
                        "[HTTP %s] %s 出口=%s 代理侧拒绝，换出口重试 (%s/%s)",
                        status, region.code, proxy_raw, attempt, cp.MAX_COOKIE_RETRY,
                    )
                    bad_proxies.add(proxy_raw)
                    continue

                self.bump("other")
                LOGGER.warning(
                    "[HTTP %s] %s %s 票=%s (%s/%s)",
                    status, region.code, url.rsplit("/", 1)[-1], ticket.id[:8],
                    attempt, cp.MAX_COOKIE_RETRY,
                )
                continue
            finally:
                # 归还在途槽位（漏归还会把该 IP 的槽位永久占死）；非 200 时由 proxy_pool
                # 按 (status, elapsed) 处置：541→摘除；瞬时零字节失败→按供应商分流；
                # 慢失败→短避让；407/460→冷却；500 不冷却（Apple 侧问题，与出口无关）。
                self.release_request_proxy(
                    proxy_raw, ok=(status == 200), status=status,
                    elapsed=time.perf_counter() - t0_req,
                )

        if saw_541:
            raise RateLimitedError(
                f"{cp.MAX_COOKIE_RETRY} 次尝试均 541（票风险分或出口被封）: {url}"
            )
        return None

    # ---------------- 阶段1：单 SKU 概要 ----------------
    def fetch_sku_detail(self, region: Region, task: SkuTask) -> dict[str, Any] | None:
        """查一个 SKU 的概要（标题/颜色/容量/屏幕/主图/是否在售），返回契约 item 骨架。

        ``stores`` 恒为空 —— 库存由阶段2 的「(商圈, 批)」任务填充。
        ``queryAddress`` 这里先填地区级占位（``display_location``），合成 items 时
        会被 :meth:`RegionCollector.collect` 覆写成真实商圈。
        """
        target = task.target
        params = {
            "fae": "true",
            "node": target.node,
            "step": "select",
            "product": task.sku,
        }
        resp = self.safe_request(
            region, "GET", region.summary_url,
            params=params,
            headers={"referer": target.buy_url},
            timeout=SUMMARY_TIMEOUT,
        )
        if resp is None:
            # ★ 与阶段2 同理：拿不到响应必须抛，让波次调度重提；
            #   返回 None 会让这个 SKU 在**所有商圈**静默缺失（整轮少一个机型）。
            raise RateLimitedError(
                f"{cp.MAX_COOKIE_RETRY} 次尝试均未取到 updateSummary 响应: "
                f"region={region.code} sku={task.sku}"
            )
        try:
            data = resp.json()
        except Exception as exc:
            raise RateLimitedError(
                f"updateSummary 响应非 JSON: region={region.code} sku={task.sku} err={exc}"
            ) from exc

        summary = _dig(data, "body", "response", "summarySection", "summary")
        if not summary:
            raise RateLimitedError(
                f"updateSummary 响应缺少 summarySection.summary: "
                f"region={region.code} sku={task.sku}"
            )
        dimensions = summary.get("productDimensions") or {}

        # SKU 商品主图（每个 SKU 一张，来自 updateSummary 自带字段，无需额外请求）
        img_url: str | None = None
        image_obj = (summary.get("productSummary") or {}).get("image") or {}
        for source in image_obj.get("sources") or []:
            src_set = str(source.get("srcSet") or "").strip()
            if src_set:
                img_url = src_set.split(",")[0].split()[0]
                break

        # ★ 严格对齐 items 中每个对象的 key（键序即消息契约，逐字节一致）
        return {
            "series": target.slug,
            "partNumber": task.sku,
            "title": summary.get("productTitle"),
            "screen": dimensions.get("dimensionScreensize"),
            "color": dimensions.get("dimensionColor"),
            "storage": dimensions.get("dimensionCapacity"),
            "imgUrl": product_image_hd_url(img_url),  # 高清主图链接（不下载）
            "onSale": summary.get("isBuyable", True),
            "queryAddress": region.display_location,
            "stores": [],
        }

    # ---------------- 阶段2：单商圈单批库存 ----------------
    def fetch_pickup_batch(
        self,
        region: Region,
        location: str,
        chunk: list[str],
        referer_url: str,
        batch_index: int,
    ) -> BatchResult:
        """查询「单商圈 × 单批 SKU」的库存，返回 :class:`BatchResult`。

        请求形态 = 黄金形态（:func:`golden_pickup_params` / :func:`golden_pickup_headers`）：
        已删除 ``src=apd``、``x-requested-with``、旧 ``accept`` 等本地多余指纹。

        ★ **拿不到响应必须抛 :class:`RateLimitedError`**，绝不能返回「结构完整的空字典」：
          那会让批次缺失永远不可见（静默丢批盲区，实测一轮丢 20 批，且「批次不全」计数恒 0，
          只能靠 ``200 < 应满数`` 反推）。抛出去才能复用波次重提 → 计入批次不全 → 写保护。
        """
        trace: dict[str, Any] = {}
        started = time.perf_counter()
        resp = self.safe_request(
            region, "GET", region.fulfillment_url,
            risky=True,   # fulfillment-messages 是唯一会被 541 的接口，命中 541 时换票重试
            trace=trace,
            params=golden_pickup_params(location, chunk),
            headers=golden_pickup_headers(referer_url),
            # ★ timeout 9 → 15s：单响应 150~330KB 且 Apple 不压缩，秒拨 IP ~30KB/s 时
            #   9s 只能下到一半（curl 28 with N out of M bytes）。
            timeout=max(PICKUP_TIMEOUT, self.settings.request_timeout),
        )
        elapsed_ms = (time.perf_counter() - started) * 1000
        proxy = str(trace.get("proxy") or "")
        attempt = int(trace.get("attempt") or 0)
        if resp is None:
            raise RateLimitedError(
                f"{cp.MAX_COOKIE_RETRY} 次尝试均为网络错误，未取到 fulfillment-messages 响应: "
                f"region={region.code} location={location} 批内 {len(chunk)} SKU"
            )

        stores_by_sku: dict[str, dict[str, dict[str, Any]]] = {sku: {} for sku in chunk}
        try:
            data = resp.json()
        except Exception as exc:
            LOGGER.warning("[%s] 商圈 [%s] 批%s 响应非 JSON，跳过该批: %s",
                           region.code, location, batch_index, exc)
            return BatchResult(
                location=location, batch_index=batch_index, status=resp.status_code,
                elapsed_ms=elapsed_ms, stores_by_sku={}, store_count=0,
                proxy=proxy, attempt=attempt, error=f"响应非 JSON: {exc}"[:300],
            )

        message = extract_pickup_message(data)
        stores = message.get("stores") or []
        if not stores:
            # 真机形态里 pickupMessage 可能只带 pickupEligibility（无 stores）；
            # 也可能是这个商圈确实 0 家门店（CN 的碑林区/青秀区/南明区）。
            # 两者都按「该批无门店数据」正常回报，不报错、不算失败。
            if message.get("pickupEligibility") is not None:
                LOGGER.info("[%s] 商圈 [%s] pickupEligibility 形态（无 stores）",
                            region.code, location)
            return BatchResult(
                location=location, batch_index=batch_index, status=200,
                elapsed_ms=elapsed_ms, stores_by_sku=stores_by_sku, store_count=0,
                proxy=proxy, attempt=attempt,
            )

        for store in stores:
            store_no = store.get("storeNumber")
            if not store_no:
                continue
            for sku in chunk:
                if sku not in stores_by_sku or store_no in stores_by_sku[sku]:
                    continue
                stores_by_sku[sku][store_no] = parse_pickup_store(store, sku)

        store_count = len({
            store_no for per_sku in stores_by_sku.values() for store_no in per_sku
        })
        return BatchResult(
            location=location, batch_index=batch_index, status=200,
            elapsed_ms=elapsed_ms, stores_by_sku=stores_by_sku, store_count=store_count,
            proxy=proxy, attempt=attempt,
        )

    # ---------------- SKU 发现（带缓存） ----------------
    def discover_tasks(self, region: Region, *, force: bool = False) -> list[SkuTask]:
        """从购买入口页发现目标系列的购买页，再逐页抽出全部 SKU。

        ★ 参考实现在这里用 ``except Exception`` 吞掉了 :class:`RateLimitedError`
          （表现为「解析 xx 失败」然后带着**残缺 SKU 列表**继续跑 → 整轮少机型、
          且因为缓存了残缺列表 30 分钟内不再修复）。本移植**让它冒泡**，
          由 :meth:`RegionCollector.collect` 整轮重试发现流程；且**只缓存非空结果**。
        """
        settings = self.settings
        now = time.time()
        cached = self._sku_cache.get(region.code)
        if cached and not force and (now - cached["ts"]) < settings.sku_cache_ttl:
            LOGGER.info(
                "[%s] SKU 缓存命中（%.1f 分钟前），%s 个任务",
                region.code, (now - cached["ts"]) / 60, len(cached["tasks"]),
            )
            return list(cached["tasks"])

        resp = self.safe_request(
            region, "GET", region.entrance_url, timeout=DISCOVERY_TIMEOUT
        )
        if resp is None:
            LOGGER.warning("[%s] 购买入口请求失败", region.code)
            return list(cached["tasks"]) if cached else []

        parser = AppleIPhoneLinksParser(path_prefix=region.path_prefix)
        parser.feed(resp.text)

        allowed = self.allowed_series_slugs
        targets: dict[str, SeriesTarget] = {}
        for link in sorted(parser.buy_links):
            full_url = link if link.startswith("http") else f"{region.base_url}{link}"
            slug = full_url.rstrip("/").split("/")[-1]
            if slug not in allowed or full_url in targets:
                continue
            targets[full_url] = SeriesTarget(
                slug=slug,
                buy_url=full_url,
                node=f"home/shop_iphone/family/{slug.replace('-', '_')}",
            )
        LOGGER.info(
            "[%s] 过滤后命中目标机型系列: %s", region.code, [t.slug for t in targets.values()]
        )

        pattern = re.compile(rf'"([A-Z0-9]{{4,5}}{re.escape(region.sku_suffix)})"')
        tasks: list[SkuTask] = []
        # 目标系列页抓到 0 个 SKU = 软封控（页面 200 但内容是风控占位页 / step=init 非 JSON）。
        # ★ 绝不能「发现 3 个系列里的 2 个就写缓存」：缓存 30 分钟内不再重发现 →
        #   整轮少一个机型系列（实测 CN 缓存 32 个 SKU 而非 40 个，iphone-duo 整个丢失）。
        empty_targets: list[str] = []
        for target in targets.values():
            page = self.safe_request(
                region, "GET", target.buy_url, timeout=DISCOVERY_TIMEOUT
            )
            html = page.text if page is not None else ""
            raw_skus = set(pattern.findall(html))
            # 剔除 AppleCare+ 服务计划（非机型）：见 appcare_part_numbers 实测说明
            service_plans = raw_skus & appcare_part_numbers(html, region.sku_suffix)
            skus = sorted(raw_skus - service_plans)
            if service_plans:
                LOGGER.info(
                    "[%s] %s 剔除 %s 个 AppleCare 服务计划 SKU: %s",
                    region.code, target.slug, len(service_plans), sorted(service_plans),
                )
            if not skus:
                init = self.safe_request(
                    region, "GET", f"{target.buy_url}?step=init", timeout=DISCOVERY_TIMEOUT
                )
                products: dict[str, Any] = {}
                if init is not None:
                    try:
                        products = (
                            _dig(init.json(), "body", "response", "materials", "products") or {}
                        )
                    except Exception as exc:
                        LOGGER.warning(
                            "[%s] %s step=init 响应非 JSON: %s", region.code, target.slug, exc
                        )
                init_plans = appcare_part_numbers(
                    init.text if init is not None else "", region.sku_suffix
                )
                skus = sorted(
                    key for key in products
                    if region.sku_suffix in key and key not in init_plans
                )
            if not skus:
                empty_targets.append(target.slug)
            tasks.extend(SkuTask(sku=sku, target=target) for sku in skus)
            LOGGER.info(
                "[%s] %s 发现 %s 个 SKU (%s)",
                region.code, target.slug, len(skus), region.sku_suffix,
            )

        if empty_targets:
            msg = (
                f"[{region.code}] 目标系列发现不完整：{empty_targets} 抓到 0 个 SKU"
                f"（本轮已发现 {len(tasks)} 个，目标系列 {sorted(t.slug for t in targets.values())}）"
                " → 不写缓存，整轮重试发现流程"
            )
            LOGGER.warning(msg)
            exc = RateLimitedError(msg)
            # 把「已发现的部分」挂到异常上：调用方在所有重试都失败时可退化为发这份
            # 部分结果（发部分 > 发空），但**绝不写缓存**，下一轮仍会重新完整发现。
            exc.partial = list(tasks)  # type: ignore[attr-defined]
            raise exc

        if tasks:
            self._sku_cache[region.code] = {"tasks": list(tasks), "ts": time.time()}
            LOGGER.info("[%s] SKU 列表已更新，共 %s 个任务", region.code, len(tasks))
        else:
            LOGGER.warning("[%s] 本轮未发现任何 SKU，不写缓存（下轮重试）", region.code)
        return tasks

    # ---------------- 代理池：深度校验 / 预热 ----------------
    def deep_validate_proxy(self, raw: str) -> bool:
        """黄金形态 + 真票的深度代理校验：200 才算通。

        为什么不只用 proxy_pool 的 favicon 浅校验：实测约 1/4 的秒拨 IP「favicon 能通、
        业务接口半途 reset」，浅校验放行的坏 IP 会在热路径上换来一次超时 + 一次重试。
        票池空时**判无效**（不伪造成功）—— 验证不了的 IP 不该被当成好 IP 发给 worker。
        """
        proxy = pp.make_proxy(raw)
        # ★ 黄金探针按地区取（GOLDEN_PROBES）：HK 用 MK2D4ZA/A + 中環 + hk-zh referer，
        #   CN 沿用旧常量。probe_region 缺失时按 TARGET_REGIONS 里第一个有探针的地区兜底。
        region = self.probe_region or next(
            (REGIONS[c] for c in self.settings.target_regions if c in GOLDEN_PROBES),
            REGIONS["CN"],
        )
        probe = GOLDEN_PROBES.get(region.code)
        if probe is None:
            LOGGER.warning("[代理池] %s 深验证跳过：地区 %s 没有黄金探针常量", raw, region.code)
            return False
        probe_part, probe_referer, probe_location = probe
        params = golden_pickup_params(probe_location, [probe_part])
        headers = golden_pickup_headers(probe_referer)
        url = region.fulfillment_url
        pool = self.cookie_pool
        used: set[str] = set()
        for _ in range(2):
            ticket = (
                pool.acquire(storefront=region.code, exclude=used)
                or pool.acquire(exclude=used)
            )
            if ticket is None:
                LOGGER.info(
                    "[代理池] %s 深验证跳过：票池无可用票 reason=%s",
                    raw, pool.pool_status_reason(),
                )
                return False
            used.add(ticket.id)
            session = self.build_session(ticket, region, proxy)
            try:
                resp = session.get(
                    url, params=params, headers=headers, timeout=DEEP_VALIDATE_TIMEOUT
                )
            except Exception:
                return False
            if resp.status_code == 200:
                return True
            if resp.status_code == 541:
                # 深校验只在**单个出口**上跑，目的不是判 IP、而是筛掉不可用的票：
                # 一张 ua_class/风险分不对的票会让所有出口都 541，留着它只会在正式请求里
                # 白耗 MAX_COOKIE_RETRY。故 evict 票换下一张再试，
                # 顺便避免一张坏票把一个好代理拖死。
                pool.evict(ticket.id)
                self.drop_ticket_sessions(ticket.id)
                continue
            return False
        return False

    def install_proxy_validator(self) -> None:
        """把深度校验注入共享代理池：票池非空时深校验，票池空时退回 favicon 浅校验。

        ★ ``CRAWLER_PROXY_DEEP_VALIDATE=0`` 时**不注入**深校验器（并显式清空），代理池
          补拉退回「favicon 浅校验入池」。白天秒拨 IP 时延高（实测 3~43s），深校验
          （黄金探针 parts=1，超时 ``DEEP_VALIDATE_TIMEOUT``）既吃 IP 寿命又常超时，
          反而让补池追不上消耗；单机型 workload 极小，坏 IP 交给热路径换 IP + 波次重提兜底。
        """
        if not self.settings.use_proxy_pool:
            return
        if not PROXY_DEEP_VALIDATE:
            pp.set_validator(None)
            LOGGER.info(
                "[代理池] 深校验已关闭（CRAWLER_PROXY_DEEP_VALIDATE=0）→ 补拉只用 favicon "
                "浅校验（timeout=%.1fs）入池，坏 IP 由热路径换 IP/波次重提兜底",
                pp.SHALLOW_TIMEOUT,
            )
            return

        if self.probe_region is None and not any(
            code in GOLDEN_PROBES for code in self.settings.target_regions
        ):
            pp.set_validator(None)
            LOGGER.info(
                "[代理池] 深校验已跳过：本轮 TARGET_REGIONS=%s 没有任何地区配了黄金探针 "
                "（已知探针地区=%s）→ 退回 favicon 浅校验入池",
                ",".join(self.settings.target_regions), ",".join(sorted(GOLDEN_PROBES)),
            )
            return

        probe_code = (self.probe_region or next(
            (REGIONS[c] for c in self.settings.target_regions if c in GOLDEN_PROBES),
            REGIONS["CN"],
        )).code
        LOGGER.info(
            "[代理池] 深校验已启用：探针地区=%s 料号=%s 商圈=%s 浅校验域=%s "
            "浅超时=%.1fs 深超时=%.1fs",
            probe_code, GOLDEN_PROBES[probe_code][0], GOLDEN_PROBES[probe_code][2],
            pp.VALIDATE_URL, pp.SHALLOW_TIMEOUT, DEEP_VALIDATE_TIMEOUT,
        )

        def _validator(raw: str) -> bool:
            if self.cookie_pool.size() <= 0:
                return pp.validate_raw(raw)
            return self.deep_validate_proxy(raw)

        pp.set_validator(_validator)

    def init_proxy_pool(self) -> None:
        """预热代理池并启动后台补拉线程（``start()`` 里调用一次）。"""
        pool = pp.get_pool(enabled=self.settings.use_proxy_pool)
        if not pool.enabled:
            LOGGER.warning(
                "[代理池] 已关闭（CRAWLER_USE_PROXY_POOL=0）→ 全程直连（预期 541）"
            )
            return
        started = time.perf_counter()
        pool.start()
        snap = pp.snapshot()
        LOGGER.info(
            "[代理池] 就绪 provider=%s avail=%s IP_TTL=%.0fs(仅%s) max_inflight/IP=%s "
            "预热 %.2fs stats=%s",
            snap.get("provider"), snap.get("available"), float(snap.get("ip_ttl") or 0),
            "/".join(snap.get("ip_ttl_providers") or []),
            snap.get("max_inflight_per_ip"), time.perf_counter() - started, snap.get("stats"),
        )
        if not snap.get("available"):
            LOGGER.warning(
                "[代理池] 预热后无可用 IP → 请求会空等并重试，请检查主供应商余额/白名单"
                "（PROXY_PROVIDER 可切 juliang|ippool|both）"
            )

    # ---------------- 铸票进程（minter） ----------------
    def minter_is_running(self) -> bool:
        """三重判定：① 心跳 stopping 标记 ② 心跳新鲜度 ③ 进程存活。"""
        heartbeat = cp.read_heartbeat() or {}
        if heartbeat.get("stopping"):
            return False
        age = cp.heartbeat_age()
        if age is None or age > cp.MINTER_HEARTBEAT_TTL:
            return False
        pid = heartbeat.get("pid")
        if not pid:
            return False
        try:
            os.kill(int(pid), 0)
        except (OSError, ValueError, TypeError):
            return False
        return True

    @staticmethod
    def _read_proc_argv(pid: int) -> list[str]:
        """读 ``/proc/<pid>/cmdline`` 并还原成 argv 列表（进程已死 / 读不到 → 空列表）。

        cmdline 里各 argv 元素以 ``\\x00`` 分隔，**必须还原成列表再比对**，
        否则就会退化成子串匹配（见 :meth:`_is_minter_argv`）。
        """
        try:
            raw = Path(f"/proc/{pid}/cmdline").read_bytes()
        except OSError:
            return []
        # 末尾通常还有一个 \x00，split 后会多出空串，一并滤掉。
        return [tok for tok in raw.decode("utf-8", "replace").split("\x00") if tok]

    @classmethod
    def _is_minter_argv(cls, argv: list[str]) -> bool:
        """argv 是否就是本项目 minter 的启动命令行。

        minter 固定以 ``python -m iphone_duo_stock.engine.cookie_minter ...`` 拉起
        （见 :meth:`ensure_minter`），据此设两条判据，**缺一不可**：

        1. ``argv[0]`` 的文件名里含 ``python``（解释器本体，兼容 ``python3.14``、
           venv 绝对路径、``uv run`` 派生出的真 python 进程）；
        2. :data:`MINTER_CMDLINE_MARK` 是某个 argv 元素的**完整值**，而非子串。

        ★ 为什么绝不能用「子串 in cmdline」：那样任何 cmdline 里*提到*这个模块名的
          进程都会被当成 minter 收 SIGTERM，超时后还要补 SIGKILL。实测踩过雷 ——
          一个正在跑 ``grep -F "iphone_duo_stock.engine.cookie_minter"`` 的 shell
          被 ``_kill_stale_minters`` 杀掉了（日志留下「清理遗留铸票进程 pid=[...]」）。
          同理还有：编辑器打开该源文件、``ps | grep`` 管道、pytest 采集到含该字符串的
          参数。上述进程要么 argv[0] 不是 python，要么标记只是长字符串的一部分，
          两条判据都能挡下来。
        """
        if not argv:
            return False
        if "python" not in Path(argv[0]).name.lower():
            return False
        return cls.MINTER_CMDLINE_MARK in argv[1:]

    def _pid_is_our_minter(self, pid: int) -> bool:
        """该 pid 是否本项目的 minter 进程（已死 / 无关进程 → False）。

        ★ 心跳文件里的 pid 也必须过这道校验：pid 会被内核复用，
          不加校验就可能把无关进程（甚至参考项目的 minter）当成本项目的杀掉。

        ★ 「cmdline 读不到 / 读出来是空」一律判为**已消失**，这正是我们要的语义：
          进程收到 SIGTERM 后，内核在 ``do_exit → exit_mm`` 阶段就释放了地址空间，
          此时 ``/proc/<pid>/cmdline`` 已经是空的，但任务仍是 ``R`` 状态、还没变僵尸
          （实测 40 次里 28 次命中这个窗口）。所以 :meth:`_kill_pids` 会「提前」返回，
          而调用方若用 ``Popen.poll()`` 立刻断言退出会拿到 ``None`` —— 要 ``wait()``。
          对非子进程的遗留 minter 而言这不是问题：它已 reparent 给 init，由 init 收尸。
        """
        if pid <= 0:
            return False
        return self._is_minter_argv(self._read_proc_argv(pid))

    def _iter_minter_pids(self) -> list[int]:
        """扫 ``/proc`` 找出所有本项目 minter 进程 pid（含上一轮 run 遗留的孤儿）。"""
        pids: list[int] = []
        proc_root = Path("/proc")
        if not proc_root.is_dir():  # pragma: no cover - 非 Linux
            return pids
        me = os.getpid()
        try:
            entries = list(proc_root.iterdir())
        except OSError:  # pragma: no cover
            return pids
        for entry in entries:
            if not entry.name.isdigit():
                continue
            pid = int(entry.name)
            if pid == me:
                continue
            # ★ 只按 argv 精确判定，不做子串匹配（理由见 _is_minter_argv）
            if self._is_minter_argv(self._read_proc_argv(pid)):
                pids.append(pid)
        return sorted(pids)

    def _kill_pids(self, pids: list[int]) -> None:
        """SIGTERM → 等优雅退出 → 仍活着则 SIGKILL。"""
        for pid in pids:
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
        deadline = time.monotonic() + self.MINTER_TERM_TIMEOUT
        while time.monotonic() < deadline:
            if not [p for p in pids if self._pid_is_our_minter(p)]:
                return
            time.sleep(0.2)
        for pid in [p for p in pids if self._pid_is_our_minter(p)]:
            LOGGER.warning("[minter] pid=%s 未在 %.0fs 内优雅退出，升级 SIGKILL",
                           pid, self.MINTER_TERM_TIMEOUT)
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass

    def _kill_stale_minters(self) -> None:
        """清理遗留的 minter 进程 + 心跳里的 pid，保证本次 run 用新 env 起一个干净的。

        判定走 :meth:`_is_minter_argv`（python 解释器 + 标记为完整 argv 元素），
        因此既不会误杀参考项目 ``apple-go-buy-crawler`` 的 minter，也不会误杀
        cmdline 里*提到*本模块名的无关进程（shell / 编辑器 / grep 管道）。
        """
        targets: set[int] = set(self._iter_minter_pids())
        heartbeat = cp.read_heartbeat() or {}
        hb_pid = heartbeat.get("pid")
        try:
            hb_pid_int = int(hb_pid) if hb_pid else 0
        except (TypeError, ValueError):
            hb_pid_int = 0
        if hb_pid_int and hb_pid_int not in targets and self._pid_is_our_minter(hb_pid_int):
            targets.add(hb_pid_int)
        if not targets:
            LOGGER.debug("[minter] 无遗留铸票进程")
            return
        LOGGER.info("[minter] 清理遗留铸票进程 pid=%s（生命周期跟随本次 run）", sorted(targets))
        self._kill_pids(sorted(targets))

    def _shutdown_minter(self) -> None:
        """run 收尾：终止本次 run 拉起的 minter，并兜底清扫任何遗留进程。"""
        proc = self._minter_proc
        self._minter_proc = None
        if proc is not None and proc.poll() is None:
            LOGGER.info("[minter] run 结束，终止铸票进程 pid=%s", proc.pid)
            try:
                proc.terminate()
                proc.wait(timeout=self.MINTER_TERM_TIMEOUT)
            except subprocess.TimeoutExpired:
                LOGGER.warning("[minter] pid=%s 未响应 SIGTERM，升级 SIGKILL", proc.pid)
                try:
                    proc.kill()
                    proc.wait(timeout=5)
                except Exception as exc:  # pragma: no cover - 收尾不抛
                    LOGGER.warning("[minter] SIGKILL 失败: %s", exc)
            except Exception as exc:  # pragma: no cover - 收尾不抛
                LOGGER.warning("[minter] 终止失败: %s: %s", type(exc).__name__, exc)
        try:
            self._kill_stale_minters()
        except Exception as exc:  # pragma: no cover - 收尾不抛
            LOGGER.warning("[minter] 兜底清扫失败: %s: %s", type(exc).__name__, exc)
        # 心跳补一个 stopping 标记，让任何并发的 crawler 实例立刻判定「没有活着的 minter」。
        # ★ 必须**合并**而不是覆盖：minter 自己退出时写的最后一份心跳带着
        #   valid_tickets / minted / 门店分布等诊断字段，``--stats`` 要靠它，
        #   直接 write_heartbeat(stopping=True) 会把这份现场清空。
        try:
            heartbeat = cp.read_heartbeat() or {}
            if isinstance(heartbeat, dict):
                # write_heartbeat 的首参就叫 pool_dir，万一心跳里带同名字段会 TypeError
                heartbeat.pop("pool_dir", None)
                heartbeat["stopping"] = True
                heartbeat["state"] = "stopping"
                cp.write_heartbeat(**heartbeat)
        except Exception:  # pragma: no cover - 心跳只是提示，失败无所谓
            pass

    def ensure_minter(self) -> None:
        """拉起常驻 minter：票池低于水位时先阻塞跑一次 ``--once`` 预热，再起常驻补票进程。

        ★ 子进程必须能 ``import iphone_duo_stock.engine.cookie_minter``，因此显式把
          ``src`` 前插到子进程 ``PYTHONPATH``；票池目录/心跳文件也用绝对路径显式传递，
          避免子进程 cwd 不同导致读写到另一份票池。
        """
        settings = self.settings
        src_dir = str(Path(__file__).resolve().parents[2])
        env = dict(os.environ)
        env["COOKIE_POOL_DIR"] = cp.POOL_DIR_ABS
        env["COOKIE_POOL_HEARTBEAT"] = cp.HEARTBEAT_FILE_ABS
        existing = env.get("PYTHONPATH") or ""
        env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{existing}" if existing else src_dir
        argv = [
            sys.executable or "python3", "-m", "iphone_duo_stock.engine.cookie_minter",
            "--concurrency", str(settings.minter_concurrency),
            "--target", str(settings.minter_target),
            "--storefront-mix", settings.minter_storefront_mix,
        ]

        pool = self.cookie_pool
        if pool.size() < settings.minter_warmup_min_tickets:
            LOGGER.info(
                "[minter] 有效票 %s < %s，预热铸票中（--once --target %s，最长 %.0fs）...",
                pool.size(), settings.minter_warmup_min_tickets, settings.minter_target,
                settings.minter_warmup_timeout,
            )
            try:
                subprocess.run(
                    argv + ["--once"], cwd=str(cp.PROJECT_ROOT), env=env,
                    timeout=settings.minter_warmup_timeout,
                    stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                )
            except Exception as exc:
                LOGGER.warning("[minter] 预热失败（继续拉起常驻进程）: %s", exc)
            LOGGER.info("[minter] 预热结束，当前有效票 %s", pool.size())
        else:
            LOGGER.info(
                "[minter] 有效票 %s ≥ %s，跳过阻塞预热，直接拉起常驻补票进程",
                pool.size(), settings.minter_warmup_min_tickets,
            )

        log_path = Path(cp.POOL_DIR_ABS).parent / "minter.log"
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_file = open(log_path, "a", encoding="utf-8")
        except OSError as exc:
            LOGGER.warning("[minter] 日志文件不可写 %s: %s（改用 DEVNULL）", log_path, exc)
            log_file = subprocess.DEVNULL
        self._minter_proc = subprocess.Popen(
            argv, cwd=str(cp.PROJECT_ROOT), env=env,
            stdout=log_file, stderr=subprocess.STDOUT, start_new_session=True,
        )
        LOGGER.info("[minter] 常驻进程已拉起 pid=%s，日志 -> %s", self._minter_proc.pid, log_path)

    # ---------------- 阶段1 概要缓存 ----------------
    def summary_cache_get(self, region_code: str) -> dict[str, dict[str, Any]] | None:
        """命中且未过期 → 返回概要 map；否则 None。"""
        cached = self._summary_cache.get(region_code)
        if (
            cached and cached.get("map")
            and (time.time() - cached["ts"]) < self.settings.summary_cache_ttl
        ):
            return dict(cached["map"])
        return None

    def summary_cache_set(self, region_code: str, summary_map: dict[str, dict[str, Any]]) -> None:
        if summary_map:
            self._summary_cache[region_code] = {"map": dict(summary_map), "ts": time.time()}


# =========================================================
# 单地区采集编排器（对齐参考实现 crawl_region）
# =========================================================
class RegionCollector:
    """把一个地区一整轮的采集编排成 :class:`RegionCollection`。

    严格复刻参考实现 ``crawl_region`` 的两阶段结构，但**运行在共享线程池上、由
    runner 顺序调用（CN 然后 HK）**：

    - **阶段1（概要）**：``updateSummary`` 拿每个 SKU 的标题/颜色/容量/屏幕/主图/在售。
      变化以「周」为单位，走 ``summary_cache_ttl``（30 分钟）缓存；未命中时在**后台守护
      线程**里刷新，不阻塞阶段2（阶段2 结果先进缓冲区，概要就绪后统一合成）。
    - **阶段2（库存）**：``fulfillment-messages`` 查「单商圈 × 单批(≤20 SKU)」的到店库存，
      是每轮必查的热路径。任务粒度 = (商圈, 批)，分波执行、失败整波重提。

    合成 items 时按 ``batch_index`` 升序归并门店，键序 = SKU 原序，与参考实现逐字节一致。
    写保护：商圈失败 >50% / 概要覆盖 <30% / 合成 0 items → ``write_protected``，本轮不落库。
    """

    def __init__(self, engine: CollectorEngine, region: Region, locations: list[str]):
        self.engine = engine
        self.region = region
        self.locations = list(locations)

    # ---------------- 阶段任务包装（供 _run_wave_tasks 调用） ----------------
    def _run_summary_task(self, task: SkuTask) -> dict[str, Any] | None:
        return self.engine.fetch_sku_detail(self.region, task)

    def _run_batch_task(self, task: dict[str, Any]) -> BatchResult:
        return self.engine.fetch_pickup_batch(
            self.region,
            task["location"],
            task["chunk"],
            task["referer_url"],
            task["batch_index"],
        )

    @staticmethod
    def _task_label(task: Any) -> str:
        if isinstance(task, SkuTask):
            return task.sku
        if isinstance(task, dict):
            return task.get("label") or f"{task.get('location')} 批{task.get('batch_index')}"
        return str(task)

    # ---------------- 分波执行 ----------------
    def _run_wave_tasks(
        self,
        executor: ThreadPoolExecutor,
        tasks: list[Any],
        fn: Callable[[Any], Any],
        *,
        label: str,
        max_waves: int,
        on_result: Callable[[Any], None] | None = None,
        deadline: float | None = None,
    ) -> tuple[list[Any], list[Any], int, int]:
        """分波执行任务；``RateLimitedError`` 的任务整波收集后立即重提。

        返回 ``(成功结果, 最终仍失败的 pending, 实际跑的波数, 累计重提任务数)``。
        ``on_result`` 在**主线程**的 ``as_completed`` 循环里被调用（非 worker 线程），
        因此回调内对闭包状态的读写无需加锁（与参考实现一致）。
        """
        code = self.region.code
        results: list[Any] = []
        pending = list(tasks)
        waves_run = 0
        retried = 0
        for wave in range(max(1, max_waves)):
            if not pending:
                break
            if deadline is not None and time.monotonic() > deadline:
                LOGGER.warning(
                    "[%s] %s: 到达硬截止时间，%s 个任务不再重提", code, label, len(pending)
                )
                break
            waves_run += 1
            if wave > 0:
                retried += len(pending)
                LOGGER.info(
                    "[%s] %s: %s 个任务失败，立即第 %s 波重提 ...",
                    code, label, len(pending), wave + 1,
                )
            future_map = {executor.submit(fn, task): task for task in pending}
            pending = []
            for future in as_completed(future_map):
                task = future_map[future]
                try:
                    result = future.result()
                except RateLimitedError:
                    pending.append(task)
                    continue
                except Exception as exc:  # noqa: BLE001 - 单任务异常只记录，不拖垮整波
                    LOGGER.warning(
                        "[%s] %s 任务错误 (%s): %s: %s",
                        code, label, self._task_label(task), type(exc).__name__, exc,
                    )
                    continue
                if result is not None:
                    results.append(result)
                    if on_result is not None:
                        on_result(result)
        if pending:
            LOGGER.warning(
                "[%s] %s: %s 个任务经 %s 波重试仍失败，本轮放弃",
                code, label, len(pending), waves_run,
            )
        return results, pending, waves_run, retried

    # ---------------- 阶段1：概要（后台刷新 + 缓存） ----------------
    def _start_summary_phase(
        self, all_tasks: list[SkuTask], executor: ThreadPoolExecutor
    ) -> tuple[dict[str, dict[str, Any]], dict[str, Any] | None]:
        """返回 ``(summary_map, job)``。

        ``job is None`` → 缓存命中，``summary_map`` 已就绪；
        ``job`` 非 None → 后台刷新中，``summary_map`` 是会被 watcher 就地填充的 dict，
        调用方须 ``job["event"].wait(...)`` 后才认为它完整。
        """
        code = self.region.code
        settings = self.engine.settings
        cached = self.engine.summary_cache_get(code)
        if cached is not None:
            LOGGER.info(
                "[%s] [阶段1] 概要缓存命中，%s 个 SKU —— 本轮 0 次 updateSummary 请求",
                code, len(cached),
            )
            return cached, None

        job: dict[str, Any] = {"map": {}, "event": threading.Event(), "ts": time.time()}

        def watcher() -> None:
            started = time.time()
            summary_map = job["map"]

            def _collect(item: dict[str, Any]) -> None:
                if item and item.get("partNumber"):
                    summary_map[item["partNumber"]] = item

            try:
                self._run_wave_tasks(
                    executor, list(all_tasks), self._run_summary_task,
                    label="阶段1", max_waves=settings.phase1_max_rounds,
                    on_result=_collect,
                )
            except Exception as exc:  # noqa: BLE001 - 后台线程异常绝不冒泡
                LOGGER.warning(
                    "[%s] [阶段1] 后台刷新异常（不影响主循环）: %s: %s",
                    code, type(exc).__name__, exc,
                )
            finally:
                if summary_map:
                    self.engine.summary_cache_set(code, summary_map)
                    LOGGER.info(
                        "[%s] [阶段1] 概要缓存已刷新：%s/%s 个 SKU，耗时 %.1fs（后台线程）",
                        code, len(summary_map), len(all_tasks), time.time() - started,
                    )
                else:
                    LOGGER.warning(
                        "[%s] [阶段1] 后台刷新 0 成功（%.1fs），本轮不写缓存，下轮重试",
                        code, time.time() - started,
                    )
                job["event"].set()

        threading.Thread(
            target=watcher, name=f"phase1-{code}", daemon=True
        ).start()
        LOGGER.info(
            "[%s] [阶段1] 概要缓存未命中 → 后台刷新 %s 个 SKU（不阻塞阶段2）",
            code, len(all_tasks),
        )
        return job["map"], job

    # ---------------- 主入口 ----------------
    def collect(
        self,
        executor: ThreadPoolExecutor,
        *,
        deadline: float,
        round_index: int = 0,
    ) -> RegionCollection:
        """采集本地区一整轮，返回 :class:`RegionCollection`（同步、跑在 to_thread 里）。"""
        region = self.region
        code = region.code
        settings = self.engine.settings
        t0 = time.perf_counter()
        collection = RegionCollection(region=code)
        LOGGER.info(
            "\n==================== [第 %s 轮] 开始抓取 [%s] ====================",
            round_index, code,
        )

        # ---------- SKU 发现（RateLimitedError 冒泡 → 重试 discovery_retries 次） ----------
        all_tasks: list[SkuTask] = []
        best_partial: list[SkuTask] = []
        partial_reason = ""
        for attempt in range(max(1, settings.discovery_retries)):
            try:
                all_tasks = self.engine.discover_tasks(region, force=attempt > 0)
            except RateLimitedError as exc:
                partial = list(getattr(exc, "partial", None) or [])
                if len(partial) > len(best_partial):
                    best_partial = partial
                    partial_reason = str(exc)
                LOGGER.warning(
                    "[%s] SKU 发现第 %s/%s 次被限流: %s（该次已发现 %s 个候选 SKU）",
                    code, attempt + 1, settings.discovery_retries, exc, len(partial),
                )
                all_tasks = []
            if all_tasks:
                break
        if not all_tasks and best_partial:
            # 所有重试都没能完整发现 → 发「最完整的一次部分结果」而不是发空。
            # 完整性优先级最高，但这份结果不进缓存，下一轮/下一次 run 仍会重新完整发现。
            LOGGER.warning(
                "[%s] %s 次发现均不完整 → 退化使用最完整的部分结果：%s 个 SKU（不写缓存）",
                code, settings.discovery_retries, len(best_partial),
            )
            all_tasks = best_partial
            self.engine.bump("discovery_partial_fallback")
            collection.errors.append(
                f"{code}: SKU 发现不完整，退化使用部分结果 "
                f"{len(best_partial)} 个 SKU（{partial_reason}）"
            )
        if not all_tasks:
            collection.write_protected = True
            collection.write_protect_reason = "未发现任何可抓取 SKU（入口/机型页被限流或解析失败）"
            collection.errors.append(f"{code}: {collection.write_protect_reason}")
            collection.elapsed_ms = (time.perf_counter() - t0) * 1000
            return collection

        skus = [task.sku for task in all_tasks]
        collection.skus = tuple(skus)
        total_tasks = len(all_tasks)
        locations = self.locations
        if not locations:
            collection.write_protected = True
            collection.write_protect_reason = "未配置商圈"
            collection.elapsed_ms = (time.perf_counter() - t0) * 1000
            return collection

        # ---------- 批切分（调度层，任务粒度 = (商圈, 批)） ----------
        sku_batches = chunked(skus, settings.pickup_batch_size)
        n_batches = len(sku_batches)
        referer_url = all_tasks[0].target.buy_url

        # ---------- 阶段1：概要（缓存命中即就绪，否则后台刷新） ----------
        summary_map, phase1_job = self._start_summary_phase(all_tasks, executor)

        # ---------- 阶段2：全商圈 × 全批次并发（唯一热路径） ----------
        loc_batch_tasks = [
            {
                "location": loc,
                "batch_index": bi,
                "chunk": sku_batches[bi],
                "referer_url": referer_url,
                "label": f"{loc} 批{bi}",
            }
            for loc in locations
            for bi in range(n_batches)
        ]
        collection.total_pairs = len(loc_batch_tasks)

        loc_batch_parts: dict[str, dict[int, dict[str, dict[str, Any]]]] = {}
        loc_done_batches: dict[str, int] = {}
        pair_fetches: list[PairFetch] = []
        finalized: set[str] = set()

        def finalize_loc(loc: str) -> None:
            """把某商圈已回报的所有批按 batch_index 升序归并 → 合成 items（幂等）。"""
            if loc in finalized:
                return
            finalized.add(loc)
            parts = loc_batch_parts.get(loc) or {}
            merged: dict[str, dict[str, Any]] = {}
            for bi in sorted(parts):
                for sku, stores in parts[bi].items():
                    for store_no, info in stores.items():
                        merged.setdefault(sku, {})[store_no] = info
            query_address = region.query_address(loc)
            loc_items: list[dict[str, Any]] = []
            for sku in skus:
                base = summary_map.get(sku)
                if not base:
                    continue
                item = dict(base)
                item["queryAddress"] = query_address
                item["stores"] = list(merged.get(sku, {}).values())
                loc_items.append(item)
            if loc_items:
                collection.items_by_location[loc] = loc_items

        def on_batch_result(result: BatchResult) -> None:
            loc_batch_parts.setdefault(result.location, {})[result.batch_index] = (
                result.stores_by_sku
            )
            loc_done_batches[result.location] = loc_done_batches.get(result.location, 0) + 1
            pair_fetches.append(result.to_pair_fetch(code))
            # 阶段1 还在后台刷新（冷启动）→ 只累积不合成，等概要就绪后统一 finalize。
            if phase1_job is not None and not phase1_job["event"].is_set():
                return
            if loc_done_batches[result.location] >= n_batches:
                finalize_loc(result.location)

        LOGGER.info(
            "[%s] [阶段2] 全量 %s 个商圈 × %s 批（%s SKU ÷ %s）= %s 个并行任务，"
            "粒度 (商圈,批) / 并发 %s",
            code, len(locations), n_batches, len(skus), settings.pickup_batch_size,
            len(loc_batch_tasks), settings.max_workers,
        )
        hard_deadline = deadline + settings.hard_deadline_grace
        stats_before = self.engine.stats_snapshot()
        results, pending, waves, retried = self._run_wave_tasks(
            executor, loc_batch_tasks, self._run_batch_task,
            label="阶段2", max_waves=settings.phase2_max_rounds,
            on_result=on_batch_result, deadline=hard_deadline,
        )
        collection.rounds = waves
        collection.retried_pairs = retried
        collection.done_pairs = len(results)
        # 最终仍失败的 (商圈,批) → 合成一条 status=0 的 PairFetch，供落库/指标可见。
        for task in pending:
            pair_fetches.append(
                PairFetch(
                    region=code, location=task["location"], batch_index=task["batch_index"],
                    status=0, elapsed_ms=0.0, store_count=0,
                    error=f"{waves} 波重试后仍失败（限流/网络）",
                )
            )
        collection.fetches = pair_fetches

        # ---------- 阶段1 未就绪：等它（仅冷启动） ----------
        phase1_join_wall = 0.0
        if phase1_job is not None and not phase1_job["event"].is_set():
            join_timeout = max(
                PHASE1_JOIN_TIMEOUT, min(300.0, hard_deadline - time.monotonic())
            )
            LOGGER.info(
                "[%s] [阶段1] 等待概要就绪以合成 %s 个已缓冲商圈（上限 %.0fs）...",
                code, len(loc_done_batches), join_timeout,
            )
            t_join = time.perf_counter()
            ready = phase1_job["event"].wait(join_timeout)
            phase1_join_wall = time.perf_counter() - t_join
            if not ready:
                LOGGER.warning(
                    "[%s] [阶段1] 等待超时（%.0fs），用已就绪的 %s 个 SKU 概要合成",
                    code, join_timeout, len(summary_map),
                )

        # ---------- 收尾合成（阶段1 刚就绪 / 有批在重提后仍失败的部分商圈） ----------
        n_partial = 0
        partial_locs: list[str] = []
        for loc in locations:
            done = loc_done_batches.get(loc, 0)
            if done >= 1 and done < n_batches:
                # 批次不全：该商圈仍有 stores 缺口，标记后从 complete_locations 剔除
                partial_locs.append(loc)
            if done >= 1 and loc not in collection.items_by_location:
                finalize_loc(loc)
        collection.partial_locations = tuple(partial_locs)
        n_partial = len(partial_locs)
        if n_partial:
            LOGGER.warning(
                "[%s] %s 个商圈批次不全（<%s 批，重提后仍失败），已按现有批合成",
                code, n_partial, n_batches,
            )

        collection.summary_map = dict(summary_map)
        # 概要缺失必须显式可见：这些 SKU 会从**该地区所有商圈**的 items 里消失，
        # 与「Apple 恒返回 0 家门店」的合法空结果不同，属于真丢数据。
        missing_summary = [sku for sku in skus if sku not in summary_map]
        collection.missing_summary_skus = tuple(missing_summary)
        if missing_summary:
            LOGGER.warning(
                "[%s] [阶段1] %s/%s 个 SKU 未取到概要（已从全部商圈 items 中缺失）: %s",
                code, len(missing_summary), len(skus), missing_summary,
            )

        # ---------- 打点差分（地区级；CN/HK 顺序执行故差分干净） ----------
        stats_after = self.engine.stats_snapshot()
        region_stats = {
            key: stats_after.get(key, 0) - stats_before.get(key, 0) for key in stats_after
        }
        region_stats["requests"] = max(
            region_stats.get("requests", 0),
            sum(region_stats.get(k, 0) for k in ("ok200", "s541", "s541_proxy", "s500", "other")),
        )
        collection.stats = region_stats

        # ---------- 写保护 ----------
        n_failed_loc = len(locations) - len(collection.items_by_location)
        total_items = sum(len(items) for items in collection.items_by_location.values())
        n_missing_sku = total_tasks - len(summary_map)
        if (locations and n_failed_loc > len(locations) * 0.5) or (
            total_tasks and len(summary_map) < total_tasks * 0.3
        ):
            collection.write_protected = True
            collection.write_protect_reason = (
                f"阶段1 概要缺失 {n_missing_sku}/{total_tasks}，"
                f"阶段2 商圈失败 {n_failed_loc}/{len(locations)} → 疑似票池故障或出口被 Shield 拒"
            )
        elif total_items == 0:
            collection.write_protected = True
            collection.write_protect_reason = (
                f"本轮合成 0 条 items（阶段1 概要 {len(summary_map)}/{total_tasks}）"
            )
        if collection.write_protected:
            LOGGER.warning(
                "[%s] [写保护] %s → 本轮数据不写入，保留上轮完整数据",
                code, collection.write_protect_reason,
            )
            collection.errors.append(f"{code}: {collection.write_protect_reason}")

        collection.elapsed_ms = (time.perf_counter() - t0) * 1000
        n_avail = sum(
            1
            for items in collection.items_by_location.values()
            for item in items
            for store in (item.get("stores") or [])
            if store.get("supplyStatus") == "available"
        )
        LOGGER.info(
            "[%s] 本轮完成：商圈 %s/%s，items %s 条，有货 %s 项，完整商圈 %s，"
            "阶段2 wall=%.2fs 请求=%s 200=%s 541=%s 541(IP)=%s 500=%s 其它=%s 换票=%s "
            "阶段1等待=%.2fs 分区总耗时=%.2fs",
            code, len(collection.items_by_location), len(locations), total_items, n_avail,
            len(collection.complete_locations), collection.elapsed_ms / 1000,
            region_stats.get("requests", 0), region_stats.get("ok200", 0),
            region_stats.get("s541", 0), region_stats.get("s541_proxy", 0),
            region_stats.get("s500", 0), region_stats.get("other", 0),
            region_stats.get("ticket_swaps", 0), phase1_join_wall,
            collection.elapsed_ms / 1000,
        )
        return collection
