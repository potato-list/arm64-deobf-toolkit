#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cookie_minter.py —— 常驻铸票进程（编排层）
================================================================
「1 个进程源源不断制造 cookie 写入文件内」的那个进程。对应
spec `### Requirement: 常驻铸票进程` 与 tasks.md Task 4.1~4.7、checklist C1~C6。

职责边界（**只做编排，不重复实现**）
----------------------------------------------------------------
· 铸票（PoW 握手 / 画像 / storefront 差异）→ :mod:`shield_mint`
· 票池（原子落盘 / 临期判定 / 心跳文件 / 目录扫描）→ :mod:`cookie_pool`
· 本模块只负责：巡检水位 → 并发补铸 → 风险分闸门 → 真实重放校验 → 落盘
  → 写心跳 → 按状态选巡检间隔 → 优雅退出。

已采信的上游实测结论（Task 1 四关卡，不再复验）
----------------------------------------------------------------
· B0 纯 HTTP 铸票成立：服务端接受自报 ``jsa.s=30``，CN 8/8、HK 5/5，TTL 恒 7198~7200s。
· 单票耗时：HK 平均 1.206s（0.933~1.415s，更稳）；CN 平均 2.206s（1.023~4.804s）。
  瓶颈是 3 次 RTT，PoW 只占 0.03s。
· 并发铸票可行：5 workers 各自独立 session → 5/5 成功，吞吐 0.88 票/s；
  代价是 warm 阶段带宽竞争把单次 warm 从 0.5s 膨胀到 2.3~4.2s（所以并发度不宜过高）。
· 票寿命 7200s → 维持 ``POOL_TARGET=24`` 理论只需每 300s 铸一张，铸票压力极低。
  因此**池满必须进入 IDLE 低频巡检，严禁空转铸票**（浪费带宽 + 徒增风控暴露）。
· **每张票必须独立 session / 独立 ``dssid2``**：同一 session 连铸会得到 ck 的 id 段
  完全相同的票。``shield_mint.mint_one()`` 每次新建 Session，天然满足 —— 本模块
  **不做任何 session 复用「优化」**。
· 票不与 SKU / location / referer 绑定，是纯会话级通行证。
· ``curl_cffi 0.16.3``：``safari18_4`` / ``safari18_4_ios`` 底层不支持，
  ``ImpersonateError`` 只在首次发请求时抛，``shield_mint`` 已转成 ``RuntimeError``
  —— 本模块**必须捕获并记录**，不能让它静默变成「铸票失败」。

三道闸门（只有全部通过才落盘，checklist A5）
----------------------------------------------------------------
1. ``mint_one()`` 返回非 None（拿到 ``shld_bt_ck`` + HttpOnly ``dssid2``）
2. ``risk_score == 30``（否则计入 ``high_risk``，日志打出 ``s`` / ``f`` / ``d.u``）
3. ``verify_ticket()`` 真实重放 ``GET /shop/fulfillment-messages`` 返回 200 + JSON
   （否则计入 ``rejected_by_verify``，票直接丢弃）

命令行::

    python cookie_minter.py                          # 常驻运行（默认 target=24 concurrency=6）
    python cookie_minter.py --once --target 3 -v     # 冒烟：巡检补铸一轮就退出
    python cookie_minter.py --stats                  # 打印统计与池状态后退出
    python cookie_minter.py --storefront HK          # 只铸 HK 票
    python cookie_minter.py --storefront-mix "CN=0.7,HK=0.3"

被 ``list_正式.py`` 拉起时用同一套命令行（subprocess），SIGINT/SIGTERM 均优雅退出（返回 0）。
只使用标准库 + 已有的 shield_mint / cookie_pool，无任何新增依赖。
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import threading
import time
import traceback
from collections import Counter
from concurrent.futures import CancelledError, ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Set

# ---- 兼容三种运行方式（修复「直接脚本运行」时的相对导入报错）----
# 直接脚本运行（python cookie_minter.py）时 Python 不会设置 __package__，
# 相对导入（from . import ...）会报 "attempted relative import with no known parent package"。
# 这里做双模式兼容：脚本直跑时把项目 src 加入 sys.path、用绝对包路径加载兄弟模块；
# 以模块方式运行（python -m iphone_duo_stock.engine.cookie_minter）时走原生相对导入。
# 依赖模块（cookie_pool / proxy_pool / shield_mint）内部均无顶层相对导入，
# 绝对加载后其内部的相对引用也能正常解析。
if __package__ in (None, ""):
    _engine_dir = os.path.dirname(os.path.abspath(__file__))   # .../engine
    _pkg_dir = os.path.dirname(_engine_dir)                    # .../iphone_duo_stock
    _src_dir = os.path.dirname(_pkg_dir)                       # .../src
    if _src_dir not in sys.path:
        sys.path.insert(0, _src_dir)
    from iphone_duo_stock.engine import cookie_pool as cp
    from iphone_duo_stock.engine import proxy_pool as pp
    from iphone_duo_stock.engine import shield_mint as sm
else:
    from . import cookie_pool as cp
    from . import proxy_pool as pp
    from . import shield_mint as sm

VERSION = "1.0.0"


# =========================================================
# 环境变量小工具（与 cookie_pool.py 同语义，避免跨模块引用私有函数）
# =========================================================
def _env_str(name: str, default: str) -> str:
    v = os.getenv(name)
    return default if v is None or v == "" else v


def _env_float(name: str, default: float) -> float:
    v = os.getenv(name)
    if v is None or v == "":
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _env_bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    if v is None or v == "":
        return default
    return str(v).strip().lower() not in ("0", "false", "no", "off", "")


def _abspath(p: str) -> str:
    """相对路径按「项目根」解析（与 cookie_pool 同语义，不引用其私有函数）。"""
    p = os.fspath(p)
    if not os.path.isabs(p):
        p = os.path.join(cp.PROJECT_ROOT, p)
    return os.path.normpath(p)


# =========================================================
# 日志（风格对齐 cookie_pool.py：中文 + [模块] 前缀 + 时间戳）
# =========================================================
def _log(msg: str) -> None:
    print("[%s][minter] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


def _warn(msg: str) -> None:
    print("[%s][minter][!] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


# =========================================================
# 配置（模块级，全部支持环境变量覆盖）
# =========================================================
POOL_DIR = cp.POOL_DIR_ABS                    # 票目录（绝对路径）
HEARTBEAT_FILE = cp.HEARTBEAT_FILE_ABS        # 心跳文件（绝对路径）
POOL_TARGET = cp.POOL_TARGET                  # 目标水位，默认 24（复用 cookie_pool）
MINT_CONCURRENCY = cp.MINT_CONCURRENCY        # 铸票并发，默认 6（复用 cookie_pool）
CK_SAFETY_MARGIN = cp.CK_SAFETY_MARGIN        # 临期阈值，默认 300s（复用 cookie_pool）
MINTER_HEARTBEAT_TTL = cp.MINTER_HEARTBEAT_TTL  # 心跳失联阈值，默认 60s（复用 cookie_pool）

INSPECT_INTERVAL = _env_float("COOKIE_MINTER_INSPECT_INTERVAL", 5.0)    # 水位正常时的巡检周期
BUSY_INTERVAL = _env_float("COOKIE_MINTER_BUSY_INTERVAL", 0.5)          # 补铸进行中时的巡检周期
IDLE_INTERVAL = _env_float("COOKIE_MINTER_IDLE_INTERVAL", 30.0)         # 池已满时的低频巡检周期
HEARTBEAT_INTERVAL = _env_float("COOKIE_MINTER_HEARTBEAT_INTERVAL", 5.0)  # 心跳写入周期
MINT_TIMEOUT = _env_float("COOKIE_MINTER_MINT_TIMEOUT", 25.0)           # 单票 HTTP 超时
VERIFY_ENABLED = _env_bool("COOKIE_MINTER_VERIFY", True)                # 落盘前真实重放校验
GRACEFUL_SHUTDOWN_TIMEOUT = _env_float("COOKIE_MINTER_SHUTDOWN_TIMEOUT", 10.0)
STATUS_LOG_INTERVAL = _env_float("COOKIE_MINTER_STATUS_LOG_INTERVAL", 15.0)  # 紧凑状态日志周期

# 巡检连续失败 / 补铸全失败时的退避（**唯一允许的退避**：这是铸票侧，不是抓取侧）
BACKOFF_BASE = _env_float("COOKIE_MINTER_BACKOFF_BASE", 5.0)
BACKOFF_MAX = _env_float("COOKIE_MINTER_BACKOFF_MAX", 60.0)

DEFAULT_STOREFRONT_MIX = _env_str("COOKIE_MINTER_STOREFRONT_MIX", "CN=0.7,HK=0.3")

# 落盘闸门：jsa.s 必须等于 30（shield_mint 的自报值），否则视为高风险废票
RISK_SCORE_OK = sm.DEFAULT_RISK_SCORE

# ---- 出口代理（★ 铸票必须走代理，封控归因实测见 proxy_pool.py 文件头）----
# 本机直连 IP 有 Apple Shield 的**频次配额**（实测约 180 请求）：配额内直连铸票可用
# （PoW 链路正常 jsa.s=30 / number / took / ck ttl=7198s，重放 200），超配额后
# 跨票跨域全 541 且不自愈。铸票是持续高频进程，必然打穿配额 → **铸票自己就会把本机
# 出口打死**，所以一律走代理（这一条与爬虫无关，是铸票进程自身的存活条件）。
# ★ 原先的第二条理由「把本机配额留给爬虫的 HK 直连」**已失效**：2026-10-23 方案二让
#   HK 也走代理池出口（list_正式.REGIONS["HK"] 的 no_proxy 已撤），爬虫 CN / HK 两侧
#   都不再使用本机直连，本机配额已无人需要预留。
# 且 shld_bt_ck **不与出口 IP 绑定**（A 代理铸的票用 B 代理重放同样 200），
# 所以铸票代理「用完即弃」，不必写进票面 —— 爬虫只要另有一个干净 IP 就能重放。
USE_PROXY = _env_bool("COOKIE_MINTER_USE_PROXY", True)
PROXY_ACQUIRE_TIMEOUT = _env_float("COOKIE_MINTER_PROXY_TIMEOUT", 8.0)


def _parse_storefront_mix(text: str) -> Dict[str, float]:
    """解析 ``"CN=0.7,HK=0.3"`` → ``{"CN":0.7,"HK":0.3}``（权重归一化到 1.0）。"""
    out: Dict[str, float] = {}
    for chunk in str(text or "").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "=" not in chunk:
            raise ValueError("门店配比片段缺少 '='：%r（形如 CN=0.7,HK=0.3）" % chunk)
        key, _, val = chunk.partition("=")
        key = key.strip().upper()
        if key not in sm.STOREFRONTS:
            raise ValueError("未知 storefront %r，可选 %s" % (key, sorted(sm.STOREFRONTS)))
        try:
            weight = float(val)
        except ValueError:
            raise ValueError("门店配比权重不是数字：%r" % chunk) from None
        if weight < 0:
            raise ValueError("门店配比权重不能为负：%r" % chunk)
        out[key] = out.get(key, 0.0) + weight
    total = sum(out.values())
    if not out or total <= 0:
        raise ValueError("门店配比全为 0：%r" % text)
    return {k: v / total for k, v in out.items()}


try:
    STOREFRONT_MIX: Dict[str, float] = _parse_storefront_mix(DEFAULT_STOREFRONT_MIX)
except ValueError:
    STOREFRONT_MIX = {"CN": 1.0}

# 心跳周期必须显著小于失联阈值，否则爬虫会误判「铸票进程失联」
if HEARTBEAT_INTERVAL >= MINTER_HEARTBEAT_TTL:
    HEARTBEAT_INTERVAL = max(1.0, MINTER_HEARTBEAT_TTL / 4.0)


# =========================================================
# 门店配比分配器（平滑加权轮转，避免 CN/HK 成块扎堆）
# =========================================================
class StorefrontPicker:
    """线程安全的平滑加权轮转（nginx SWRR）：``{"CN":0.7,"HK":0.3}`` → CN,CN,HK,CN,CN,HK,..."""

    def __init__(self, mix: Dict[str, float]) -> None:
        self.mix = dict(mix)
        self._names = sorted(self.mix)
        self._current = {k: 0.0 for k in self._names}
        self._lock = threading.Lock()

    def next(self) -> str:
        with self._lock:
            best = self._names[0]
            for name in self._names:
                self._current[name] += self.mix[name]
                if self._current[name] > self._current[best]:
                    best = name
            self._current[best] -= 1.0
            return best


# =========================================================
# 累计计数器
# =========================================================
class MinterStats:
    """进程生命周期内的累计指标（线程安全），字段名即心跳字段名（checklist C4）。"""

    _COUNTERS = ("minted", "failed", "rejected_by_verify", "high_risk",
                 "purged", "evicted_by_crawler", "no_proxy")

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.minted = 0
        self.failed = 0
        self.rejected_by_verify = 0
        self.high_risk = 0
        self.purged = 0
        self.evicted_by_crawler = 0
        self.no_proxy = 0            # 取不到出口 IP 而跳过的铸票次数（代理池枯竭信号）
        self.total_mint_seconds = 0.0
        self._samples = 0

    def bump(self, name: str, n: int = 1) -> None:
        if name not in self._COUNTERS:
            raise KeyError("未知计数器 %r" % name)
        with self._lock:
            setattr(self, name, getattr(self, name) + int(n))

    def add_mint_seconds(self, seconds: float) -> None:
        with self._lock:
            self.total_mint_seconds += max(0.0, float(seconds))
            self._samples += 1

    def avg_mint_seconds(self) -> float:
        with self._lock:
            if not self._samples:
                return 0.0
            return round(self.total_mint_seconds / self._samples, 3)

    def as_dict(self) -> dict:
        with self._lock:
            out = {k: int(getattr(self, k)) for k in self._COUNTERS}
            out["total_mint_seconds"] = round(self.total_mint_seconds, 3)
            out["mint_samples"] = self._samples
            avg = round(self.total_mint_seconds / self._samples, 3) if self._samples else 0.0
        out["avg_mint_seconds"] = avg
        return out


# =========================================================
# 常驻铸票进程
# =========================================================
class CookieMinter:
    """维持 ``.cookie_pool`` 水位的常驻铸票进程。

    - :meth:`inspect` 一次巡检：临期清理 → 统计有效票 → 算出缺口（并归因爬虫淘汰）
    - :meth:`top_up` 用 ``ThreadPoolExecutor`` 并发补铸，每张票独立画像 + 独立 session
    - :meth:`write_heartbeat` 每 ``HEARTBEAT_INTERVAL`` 秒原子写一次心跳
    - :meth:`run` 主循环：池满 → ``IDLE_INTERVAL`` 低频巡检（**不空转铸票**）
    - :meth:`stop` 幂等停止：置停止标志 + 等待在途铸票收尾（带超时）+ 写最后一次心跳
    """

    def __init__(
        self,
        concurrency: int = MINT_CONCURRENCY,
        target: int = POOL_TARGET,
        verify: bool = VERIFY_ENABLED,
        storefront_mix: Optional[Dict[str, float]] = None,
        pool_dir: Optional[str] = None,
        inspect_interval: float = INSPECT_INTERVAL,
        mint_timeout: float = MINT_TIMEOUT,
        shutdown_timeout: float = GRACEFUL_SHUTDOWN_TIMEOUT,
        verbose: bool = False,
    ) -> None:
        self.concurrency = max(1, int(concurrency))
        self.target = max(1, int(target))
        self.verify = bool(verify)
        self.storefront_mix = dict(storefront_mix or STOREFRONT_MIX)
        self.pool_dir = _abspath(pool_dir) if pool_dir else cp.POOL_DIR_ABS
        self.inspect_interval = max(0.2, float(inspect_interval))
        self.mint_timeout = float(mint_timeout)
        self.shutdown_timeout = float(shutdown_timeout)
        self.verbose = bool(verbose)

        self.stats = MinterStats()
        self._picker = StorefrontPicker(self.storefront_mix)

        self._stop = threading.Event()
        self._stopped = False
        self._stop_reason = ""
        self._stop_lock = threading.Lock()

        self._executor: Optional[ThreadPoolExecutor] = None
        self._executor_lock = threading.Lock()
        self._inflight = 0
        self._inflight_lock = threading.Lock()

        self._known_ids: Optional[Set[str]] = None   # 上一轮巡检看到的票 id 集合
        self._last_valid = 0
        self._last_hb_ts = 0.0
        self._last_status_log = 0.0
        self._last_top_up_seconds = 0.0
        self._started_at = time.time()
        self._state = "init"
        self._inspect_fails = 0        # 连续巡检异常次数
        self._empty_topups = 0         # 连续「补铸 0 成功」次数

        self._sf_minted: Counter = Counter()   # 铸成功票的门店分布
        self._dev_used: Counter = Counter()    # 铸成功票的画像分布
        self._dist_lock = threading.Lock()

    # ---------------------------------------------------------------- 观测辅助
    @property
    def stopping(self) -> bool:
        return self._stop.is_set()

    def heartbeat_age(self) -> Optional[float]:
        """自己写的心跳距今多久（秒）；还没写过 → ``None``。"""
        if not self._last_hb_ts:
            return None
        return time.time() - self._last_hb_ts

    def _note_minted(self, device: dict, storefront: str, ticket_id: str = "") -> None:
        with self._dist_lock:
            self._sf_minted[storefront] += 1
            self._dev_used[str((device or {}).get("name") or "?")] += 1
            # 新票立刻纳入「已知集合」，否则它在下一轮巡检前被爬虫淘汰就会漏计
            if ticket_id and self._known_ids is not None:
                self._known_ids.add(ticket_id)

    # ---------------------------------------------------------------- 巡检（4.1 / 4.3）
    def inspect(self) -> dict:
        """一次巡检：``purge_expired()`` → 统计有效票数 → 返回缺口。

        同时做两件事：
        · 归因「爬虫淘汰了多少票」：上一轮认识、本轮消失、且**不是**自己 purge 掉的
          （临期/过期/坏文件都算自己删的），累加 ``evicted_by_crawler``。
        · 首轮不做归因（没有「上一轮」可比）。
        """
        now = time.time()
        ids_before = set(cp.list_ticket_ids(self.pool_dir))

        # purge_expired() 只返回删除数，所以先自己算出「哪些是临期/过期/坏文件」，
        # 才能把消失的票正确归因给爬虫（而不是算成自己删的）。
        stale_ids: Set[str] = set()
        for tid in ids_before:
            t = cp.load_ticket(tid, self.pool_dir)
            if t is None or not t.is_fresh(now):
                stale_ids.add(tid)

        purged = cp.purge_expired(now=now, pool_dir=self.pool_dir)
        if purged:
            self.stats.bump("purged", purged)

        ids_after = set(cp.list_ticket_ids(self.pool_dir))
        with self._dist_lock:
            known = set(self._known_ids) if self._known_ids is not None else None
            self._known_ids = ids_after
        if known is not None:
            # 上一轮认识、本轮不在池里，且**不是**自己 purge 掉的（临期/过期/坏文件）
            # → 只可能是爬虫用完票后 evict() 掉了（541 换票）
            gone = (known - ids_after) - stale_ids
            if gone:
                self.stats.bump("evicted_by_crawler", len(gone))
                _log("[巡检] 检测到爬虫淘汰 %d 张票（541 换票）：%s"
                     % (len(gone), ",".join(sorted(gone)[:6]) + ("..." if len(gone) > 6 else "")))

        valid = cp.count_valid_tickets(now=now, pool_dir=self.pool_dir)
        self._last_valid = valid
        need = max(0, self.target - valid)
        self._inspect_fails = 0
        return {"valid": valid, "need": need, "purged": purged}

    # ---------------------------------------------------------------- 补铸（4.2 / 4.5）
    def top_up(self, need: int) -> dict:
        """并发补铸 ``need`` 张票，返回 ``{'ok','fail','rejected','high_risk','seconds',...}``。

        每张票：``next_device()`` 轮转画像 → 按 ``STOREFRONT_MIX`` 分配门店 →
        ``mint_one()``（内部每次新建 Session，保证独立 ``dssid2``）→
        风险分闸门（``risk_score == 30``）→ ``verify_ticket()`` 真实重放 → ``save_ticket()``。
        """
        need = max(0, int(need))
        result = {"need": need, "ok": 0, "fail": 0, "rejected": 0,
                  "high_risk": 0, "cancelled": 0, "seconds": 0.0}
        if need <= 0:
            return result

        t0 = time.perf_counter()
        executor = ThreadPoolExecutor(
            max_workers=self.concurrency, thread_name_prefix="minter-mint"
        )
        with self._executor_lock:
            self._executor = executor
        try:
            futures = [executor.submit(self._mint_task) for _ in range(need)]
            for fut in futures:
                try:
                    outcome = fut.result()
                except CancelledError:
                    outcome = "cancelled"      # 优雅退出时未启动的任务被取消
                except Exception as e:         # 兜底：任何异常都不能掀翻主循环
                    outcome = "fail"
                    self.stats.bump("failed")
                    _warn("[补铸] 任务异常：%r" % (e,))
                if outcome in result:
                    result[outcome] += 1
        finally:
            executor.shutdown(wait=True)
            with self._executor_lock:
                if self._executor is executor:
                    self._executor = None

        result["seconds"] = round(time.perf_counter() - t0, 3)
        thr = (result["ok"] / result["seconds"]) if result["seconds"] > 0 else 0.0
        line = ("[补铸] need=%d → ok=%d fail=%d rej=%d high_risk=%d cancel=%d "
                "用时 %.2fs 吞吐 %.2f票/s"
                % (need, result["ok"], result["fail"], result["rejected"],
                   result["high_risk"], result["cancelled"], result["seconds"], thr))
        if result["ok"] == 0 and need > 0:
            _warn(line)
        else:
            _log(line)
        return result

    def _mint_task(self) -> str:
        """单张票的完整流水线，返回 ``ok|fail|rejected|high_risk|cancelled``。"""
        if self._stop.is_set():
            return "cancelled"
        storefront = self._picker.next()       # 4.5：按 STOREFRONT_MIX 分配门店
        # ★ 先定门店再定画像：STOREFRONTS 可声明该门店只接受某一类 ua_class
        #   （HK 只接受 "s"，实测桌面 Chrome 票在 apple.com 国际站恒 541）。
        #   不限制时仍用 next_device() 轮转全部 8 组画像。
        want_ua = sm.STOREFRONTS[storefront].get("ua_class")
        device = sm.device_for(want_ua) if want_ua else sm.next_device()
        with self._inflight_lock:
            self._inflight += 1
        try:
            return self._mint_and_store(device, storefront)
        finally:
            with self._inflight_lock:
                self._inflight -= 1

    def _mint_and_store(self, device: dict, storefront: str) -> str:
        """铸一张票并落盘。返回 ``ok|fail|rejected|high_risk|no_proxy``。

        ★ 全程走代理出口：本机直连有 Shield 频次配额（~180 请求），铸票这种持续高频
          进程必然打穿，且封控跨域会连带打死爬虫的 HK 直连路径。
          详见 ``proxy_pool.py`` 文件头的封控归因实测。
        """
        dev_name = (device or {}).get("name") or "?"
        t0 = time.perf_counter()

        # ---- 取一个出口 IP（用完即弃，不写进票面：ck 不与 IP 绑定）----
        proxy_raw = pp.acquire(timeout=PROXY_ACQUIRE_TIMEOUT) if USE_PROXY else None
        if USE_PROXY and proxy_raw is None:
            self.stats.bump("no_proxy")
            _warn("[代理] 取不到出口 IP（池空且补拉失败）→ 跳过本次铸票 dev=%s sf=%s snapshot=%s"
                  % (dev_name, storefront, pp.snapshot()))
            return "no_proxy"
        # ★ 用 pp.proxy_url 而不是自己拼 "http://%s"：巨量新接口 auth_info=1 的出口需要
        #   账号密码认证（账密记在 proxy_pool._PROXY_AUTH，不落日志/心跳/产物）。
        proxy = pp.proxy_url(proxy_raw) if proxy_raw else None
        # ★ 计时从**拿到出口之后**起算（不含 acquire 的等待），否则空池时等满 6s 会把
        #   「秒拨 IP 已到期」的 0.01~0.11s 秒失败伪装成慢失败，proxy_pool 就判不了死。
        #   实测这正是 minter 长驻后铸票失败率飙升的根因：过期 IP 只被短冷却又立刻派回来。
        t_net = time.perf_counter()

        # 代理健康判定：0=没发过请求/未知，200=干净，其余（541/407/460/-1）→ release 时冷却该 IP
        proxy_status = 0
        try:
            try:
                ticket = sm.mint_one(device=device, storefront=storefront,
                                     proxy=proxy, timeout=self.mint_timeout)
            except RuntimeError as e:
                # shield_mint 把 curl_cffi 的 ImpersonateError 转成 RuntimeError：
                # 这是「画像/impersonate 目标不可用」的配置错误，必须记录，不能静默
                self.stats.bump("failed")
                _warn("[铸票] 画像不可用（不静默）dev=%s sf=%s: %s" % (dev_name, storefront, e))
                return "fail"
            except Exception as e:
                self.stats.bump("failed")
                proxy_status = -1          # 连接层异常：大概率是代理本身不通
                _warn("[铸票] 异常 dev=%s sf=%s proxy=%s: %r"
                      % (dev_name, storefront, proxy_raw, e))
                return "fail"

            wall = time.perf_counter() - t0
            if not ticket:
                self.stats.bump("failed")
                proxy_status = -1          # 预热拿不到 dssid2 / challenge 401：也可能是代理问题
                _warn("[铸票] 未拿到 shld_bt_ck dev=%s sf=%s proxy=%s 用时=%.2fs"
                      "（预热无 dssid2 / challenge 401 / POST 非 200）"
                      % (dev_name, storefront, proxy_raw, wall))
                return "fail"

            self.stats.add_mint_seconds(ticket.get("mint_seconds") or wall)

            # ---- 闸门 2：风险分（4.2 / checklist A5）----
            risk = ticket.get("risk_score")
            if risk != RISK_SCORE_OK:
                self.stats.bump("high_risk")
                _warn("[风控] 丢弃高风险票 s=%s f=%s d.u=%s dev=%s sf=%s ck=%s flagskv=%s"
                      % (risk, ticket.get("flags"), ticket.get("jsa_d_u"), dev_name,
                         storefront, ticket.get("id"), ticket.get("flagskv")))
                return "high_risk"

            # ---- 闸门 3：真实重放校验（4.2 / checklist A5）----
            if self.verify:
                ok, status, snippet = sm.verify_ticket(ticket, proxy=proxy)
                proxy_status = status
                if not ok:
                    self.stats.bump("rejected_by_verify")
                    _warn("[校验] 重放未通过 → 丢弃 s=%s f=%s d.u=%s status=%s dev=%s sf=%s "
                          "ck=%s proxy=%s body=%s"
                          % (risk, ticket.get("flags"), ticket.get("jsa_d_u"), status, dev_name,
                             storefront, ticket.get("id"), proxy_raw,
                             (snippet or "")[:120].replace("\n", " ")))
                    return "rejected"
                ticket["verify_ok"] = True
                ticket["verify_status"] = status

            try:
                cp.save_ticket(ticket, pool_dir=self.pool_dir)
            except Exception as e:
                self.stats.bump("failed")
                _warn("[落盘] save_ticket 失败 dev=%s sf=%s ck=%s: %r"
                      % (dev_name, storefront, ticket.get("id"), e))
                return "fail"

            self.stats.bump("minted")
            self._note_minted(device, storefront, str(ticket.get("id") or ""))
            if self.verbose:
                _log("[铸票] ✓ %s sf=%s/%s dev=%-22s s=%s f=%s d.u=%s ttl=%ds mint=%.2fs "
                     "verify=%s proxy=%s"
                     % (ticket.get("id"), storefront, ticket.get("ua_class"), dev_name,
                        ticket.get("risk_score"), ticket.get("flags"), ticket.get("jsa_d_u"),
                        int(ticket.get("expires_at", 0) - ticket.get("minted_at", 0)),
                        ticket.get("mint_seconds") or wall,
                        ticket.get("verify_status") if self.verify else "skip", proxy_raw))
            return "ok"
        finally:
            # 归还槽位；status 异常时由 proxy_pool 按 (status, elapsed) 冷却/摘除该 IP：
            # 541→120s，瞬时(<1s)失败→juliangip 一次判死（IP 已到期，永不恢复），慢失败→短避让。
            pp.release(proxy_raw, ok=(proxy_status in (0, 200)), status=proxy_status,
                       elapsed=time.perf_counter() - t_net)

    # ---------------------------------------------------------------- 心跳（4.4）
    def write_heartbeat(self, stopping: bool = False, **extra: Any) -> None:
        """原子写 ``.cookie_pool/minter.heartbeat``（复用 ``cookie_pool.write_heartbeat``）。"""
        st = self.stats.as_dict()
        try:
            valid = cp.count_valid_tickets(pool_dir=self.pool_dir)
        except Exception:
            valid = self._last_valid
        self._last_valid = valid
        with self._dist_lock:
            by_sf = dict(self._sf_minted)
            by_dev = dict(self._dev_used)
        fields: Dict[str, Any] = {
            "pid": os.getpid(),
            "version": VERSION,
            "state": "stopping" if stopping else self._state,
            "stopping": bool(stopping),
            "valid_tickets": valid,
            "pool_target": self.target,
            "pool_min": cp.POOL_MIN,
            "concurrency": self.concurrency,
            "verify": self.verify,
            "storefront_mix": dict(self.storefront_mix),
            "minted": st["minted"],
            "failed": st["failed"],
            "rejected_by_verify": st["rejected_by_verify"],
            "high_risk": st["high_risk"],
            "purged": st["purged"],
            "evicted_by_crawler": st["evicted_by_crawler"],
            "no_proxy": st["no_proxy"],
            "avg_mint_seconds": st["avg_mint_seconds"],
            "total_mint_seconds": st["total_mint_seconds"],
            "last_top_up_seconds": self._last_top_up_seconds,
            "uptime_seconds": round(time.time() - self._started_at, 1),
            "started_at": round(self._started_at, 3),
            "ticket_dir": self.pool_dir,
            "heartbeat_file": cp.HEARTBEAT_FILE_ABS,
            "minted_by_storefront": by_sf,
            "minted_by_device": by_dev,
        }
        # 出口代理快照：爬虫/运维据此判断「铸票停摆」是 IP 枯竭还是画像问题
        try:
            fields["proxy"] = pp.snapshot() if USE_PROXY else {"enabled": False}
        except Exception:
            pass
        fields.update(extra)
        try:
            cp.write_heartbeat(**fields)
            self._last_hb_ts = time.time()
        except Exception as e:
            _warn("[心跳] 写入失败：%r" % (e,))

    # ---------------------------------------------------------------- 状态日志
    def _refresh_valid(self, info: dict) -> dict:
        """补铸之后重新数一遍有效票，让状态行/心跳里的水位是「补铸后」的真值。"""
        valid = cp.count_valid_tickets(now=time.time(), pool_dir=self.pool_dir)
        self._last_valid = valid
        info["valid"] = valid
        info["need"] = max(0, self.target - valid)
        return info

    def _maybe_status_line(self, info: Optional[dict] = None, force: bool = False) -> None:
        """一行紧凑状态日志（不每张票刷屏）：
        ``[minter] valid=18/24 ok=6 fail=0 rej=0 avg=1.31s hb=2s purged=1``
        """
        now = time.time()
        if not force and (now - self._last_status_log) < STATUS_LOG_INTERVAL:
            return
        self._last_status_log = now
        st = self.stats.as_dict()
        valid = info["valid"] if info else self._last_valid
        age = self.heartbeat_age()
        _log("valid=%d/%d ok=%d fail=%d rej=%d high_risk=%d avg=%.2fs hb=%s purged=%d "
             "crawler_evicted=%d%s state=%s"
             % (valid, self.target, st["minted"], st["failed"], st["rejected_by_verify"],
                st["high_risk"], st["avg_mint_seconds"],
                ("%.0fs" % age) if age is not None else "-", st["purged"],
                st["evicted_by_crawler"],
                (" no_proxy=%d" % st["no_proxy"]) if st["no_proxy"] else "",
                self._state))

    # ---------------------------------------------------------------- 主循环（4.1）
    def _next_interval(self, info: dict, need: int) -> float:
        """按状态选巡检间隔：池满 → IDLE（低频，不空转）；补铸中 → BUSY；其余 → INSPECT。"""
        if self._stop.is_set():
            return 0.0
        if need > 0:
            if self._empty_topups > 0:
                # 铸票侧连续全失败 → 退避（唯一允许的退避），避免 0.5s 疯狂重试打爆 Apple
                return min(BACKOFF_MAX, BACKOFF_BASE * (2 ** (self._empty_topups - 1)))
            return BUSY_INTERVAL
        if info["valid"] >= self.target:
            return IDLE_INTERVAL
        return self.inspect_interval

    def _sleep(self, seconds: float) -> None:
        """可被 ``stop()`` 立即打断的休眠；期间按 ``HEARTBEAT_INTERVAL`` 持续写心跳。

        IDLE_INTERVAL(30s) 大于心跳周期(5s)，所以休眠必须分片，否则心跳会超时被爬虫判为失联。
        """
        end = time.time() + max(0.0, seconds)
        while not self._stop.is_set():
            remaining = end - time.time()
            if remaining <= 0:
                return
            self._stop.wait(min(remaining, HEARTBEAT_INTERVAL))
            if self._stop.is_set():
                return
            if (time.time() - self._last_hb_ts) >= HEARTBEAT_INTERVAL - 0.05:
                self.write_heartbeat()
                self._maybe_status_line()

    def run(self) -> None:
        """主循环：巡检 → 缺口补铸 → 心跳 → 按状态休眠。单次巡检失败不终止进程。"""
        self._print_banner()
        self._start_proxy_pool()
        try:
            os.makedirs(self.pool_dir, exist_ok=True)
        except OSError as e:
            _warn("[启动] 创建票目录 %s 失败：%s" % (self.pool_dir, e))
        self._state = "inspect"
        self.write_heartbeat()

        while not self._stop.is_set():
            need = 0
            try:
                info = self.inspect()
                need = info["need"]
                if need > 0:
                    self._state = "busy"
                    res = self.top_up(need)
                    self._last_top_up_seconds = res["seconds"]
                    self._empty_topups = self._empty_topups + 1 if res["ok"] == 0 else 0
                    if self._empty_topups >= 2:
                        _warn("[退避] 连续 %d 轮补铸 0 成功，退避 %.1fs 后重试"
                              "（铸票侧退避，与抓取侧无关）"
                              % (self._empty_topups,
                                 min(BACKOFF_MAX, BACKOFF_BASE * (2 ** (self._empty_topups - 1)))))
                else:
                    self._state = "idle" if info["valid"] >= self.target else "inspect"
                if need > 0:
                    self._refresh_valid(info)     # 让心跳/状态行反映「补铸后」水位
                self.write_heartbeat()
                self._maybe_status_line(info)
            except Exception as e:
                self._inspect_fails += 1
                self._state = "backoff"
                backoff = min(BACKOFF_MAX, BACKOFF_BASE * (2 ** (self._inspect_fails - 1)))
                _warn("[巡检] 第 %d 次连续失败：%r —— %.1fs 后重试（单次巡检失败不终止进程）"
                      % (self._inspect_fails, e, backoff))
                if self._inspect_fails <= 3:
                    traceback.print_exc()
                try:
                    self.write_heartbeat()
                except Exception:
                    pass
                self._sleep(backoff)
                continue
            self._sleep(self._next_interval(info, need))

        self.stop()

    def run_once(self) -> int:
        """只巡检补铸一轮就退出（冒烟用，``--once``）。返回退出码。"""
        self._print_banner()
        self._start_proxy_pool()
        try:
            os.makedirs(self.pool_dir, exist_ok=True)
        except OSError as e:
            _warn("[启动] 创建票目录 %s 失败：%s" % (self.pool_dir, e))
        self._state = "once"
        info = self.inspect()
        _log("[巡检] valid=%d/%d need=%d purged=%d"
             % (info["valid"], self.target, info["need"], info["purged"]))
        res: Dict[str, Any] = {"ok": 0, "fail": 0, "rejected": 0, "high_risk": 0, "seconds": 0.0}
        if info["need"] > 0:
            res = self.top_up(info["need"])
            self._last_top_up_seconds = res["seconds"]
            self._refresh_valid(info)
        self.write_heartbeat()
        self._maybe_status_line(info, force=True)
        self.stop()
        bad = int(res.get("fail", 0)) + int(res.get("rejected", 0)) + int(res.get("high_risk", 0))
        return 0 if bad == 0 else 1

    # ---------------------------------------------------------------- 生命周期
    def _start_proxy_pool(self) -> None:
        """启动出口代理池（预热 + 后台补拉线程）。失败不终止进程 —— 铸票侧会逐次报 ``no_proxy``。

        为什么必须走代理：本机直连只有 ~180 请求的 Shield 频次配额，铸票这种持续高频
        进程必然打穿；且封控跨 apple.com / apple.com.cn 全局共享，会连带打死爬虫的
        HK 直连路径。详见 ``proxy_pool.py`` 文件头的封控归因实测。
        """
        if not USE_PROXY:
            _log("[代理] 已禁用（COOKIE_MINTER_USE_PROXY=0）→ 铸票走直连出口")
            return
        t0 = time.perf_counter()
        try:
            # ★ 必须把本进程的停止标志接进代理池：预热是 50 路并发探测，实测 16.84s，
            #   期间主线程完全阻塞、``request_stop()`` 只置标志打不断它。不接进去的话
            #   SIGTERM 会被这 16.84s 吃穿爬虫侧的 12s 死线 → 「优雅退出」退化成 SIGKILL。
            pp.get_pool().start(stop_event=self._stop)
        except Exception as e:
            _warn("[代理] 池启动失败（不终止进程，铸票将逐次重试）：%r" % (e,))
            return
        if self._stop.is_set():
            _warn("[代理] 预热被停止请求打断（%.2fs）→ 直接退出" % (time.perf_counter() - t0,))
            return
        snap = pp.snapshot()
        _log("[代理] 池就绪 avail=%d/%d 预热 %.2fs stats=%s"
             % (snap["available"], pp.SPARE_TARGET, time.perf_counter() - t0, snap["stats"]))
        if snap["available"] == 0:
            _warn("[代理] 预热后无可用 IP（juliangip 拉取失败或全部校验不通过）→ 铸票会持续 no_proxy")

    def request_stop(self, reason: str = "") -> None:
        """只置停止标志（供信号处理器调用，不做任何可能阻塞/取锁的收尾动作）。"""
        self._stop.set()
        self._state = "stopping"
        if reason and not self._stop_reason:
            self._stop_reason = reason

    def stop(self) -> None:
        """幂等停止：置停止标志 + 等待在途铸票收尾（带超时）+ 写最后一次心跳。"""
        self._stop.set()
        with self._stop_lock:
            if self._stopped:
                return
            deadline = time.time() + self.shutdown_timeout
            while time.time() < deadline:
                with self._inflight_lock:
                    n = self._inflight
                if n <= 0:
                    break
                time.sleep(0.05)
            else:
                with self._inflight_lock:
                    n = self._inflight
                if n > 0:
                    _warn("[退出] 仍有 %d 张在途铸票未收尾（超过 %.1fs），不再等待"
                          % (n, self.shutdown_timeout))
            with self._executor_lock:
                executor, self._executor = self._executor, None
            self._stopped = True
        if executor is not None:
            executor.shutdown(wait=False, cancel_futures=True)
        self._state = "stopping"
        self.write_heartbeat(stopping=True)
        try:
            pp.get_pool().stop()
        except Exception:
            pass
        st = self.stats.as_dict()
        leftover = [t.name for t in threading.enumerate() if t is not threading.current_thread()]
        with self._dist_lock:
            by_sf = dict(self._sf_minted)
            by_dev = dict(self._dev_used)
        _log("[退出] 优雅退出完成 pid=%d 原因=%s 运行 %.1fs | minted=%d fail=%d rej=%d high_risk=%d "
             "purged=%d crawler_evicted=%d no_proxy=%d avg=%.3fs | 门店分布=%s 画像分布=%s | 残留线程=%s"
             % (os.getpid(), self._stop_reason or "主动停止",
                time.time() - self._started_at, st["minted"], st["failed"],
                st["rejected_by_verify"], st["high_risk"], st["purged"],
                st["evicted_by_crawler"], st["no_proxy"], st["avg_mint_seconds"], by_sf, by_dev,
                leftover or "无"))

    def _print_banner(self) -> None:
        _log("=" * 72)
        _log("[启动] 常驻铸票进程 cookie_minter v%s pid=%d python=%s"
             % (VERSION, os.getpid(), sys.version.split()[0]))
        _log("[启动] 票目录=%s" % self.pool_dir)
        _log("[启动] 心跳文件=%s（周期 %.1fs，必须 < 失联阈值 %ds）"
             % (cp.HEARTBEAT_FILE_ABS, HEARTBEAT_INTERVAL, MINTER_HEARTBEAT_TTL))
        _log("[启动] target=%d concurrency=%d verify=%s storefront_mix=%s"
             % (self.target, self.concurrency, self.verify,
                {k: round(v, 3) for k, v in sorted(self.storefront_mix.items())}))
        _log("[启动] 间隔 inspect=%.1fs busy=%.1fs idle=%.1fs status_log=%.1fs | "
             "临期阈值=%ds | 落盘闸门 risk_score==%d + 重放 200"
             % (self.inspect_interval, BUSY_INTERVAL, IDLE_INTERVAL, STATUS_LOG_INTERVAL,
                CK_SAFETY_MARGIN, RISK_SCORE_OK))
        _log("[启动] 池满进入 %.1fs 低频巡检（不空转铸票）；SIGINT/SIGTERM 优雅退出（上限 %.1fs）"
             % (IDLE_INTERVAL, self.shutdown_timeout))
        if USE_PROXY:
            _log("[启动] 出口=代理池（★必须走代理：本机直连只有 ~180 请求的 Shield 频次配额，"
                 "铸票必打穿且封控跨域，会连带打死爬虫 HK 直连）"
                 " max_inflight/IP=%d fetch_num=%d 预验证=%s"
                 % (pp.MAX_INFLIGHT_PER_IP, pp.FETCH_NUM, pp.VALIDATE_ENABLED))
        else:
            _log("[启动] 出口=直连（COOKIE_MINTER_USE_PROXY=0；预期重放 541，仅用于对照实验）")
        _log("=" * 72)


# =========================================================
# 信号与 CLI
# =========================================================
def _install_signal_handlers(minter: CookieMinter) -> None:
    """SIGINT/SIGTERM → 优雅退出（只置标志，收尾在主流程做）。"""

    def handler(signum: int, _frame: Any) -> None:
        try:
            name = signal.Signals(signum).name
        except ValueError:
            name = str(signum)
        _warn("[信号] 收到 %s，开始优雅退出（等待在途铸票收尾，上限 %.1fs）"
              % (name, minter.shutdown_timeout))
        minter.request_stop(name)

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, handler)
        except (ValueError, OSError, RuntimeError) as e:
            _warn("[信号] 注册 %s 处理器失败（非主线程？）：%r" % (sig, e))


def _cmd_stats() -> int:
    """``--stats``：打印当前池状态 + 最近一次 minter 心跳后退出。"""
    hb = cp.read_heartbeat()
    age = cp.heartbeat_age()
    ids = cp.list_ticket_ids()
    valid = cp.count_valid_tickets()
    by_sf: Counter = Counter()
    by_uc: Counter = Counter()
    by_risk: Counter = Counter()
    by_dev: Counter = Counter()
    ttls: List[float] = []
    now = time.time()
    for tid in ids:
        t = cp.load_ticket(tid)
        if t is None:
            continue
        by_sf[t.storefront or "?"] += 1
        by_uc[t.ua_class or "?"] += 1
        by_risk[t.risk_score] += 1
        by_dev[str((t.device or {}).get("name") or "?")] += 1
        ttls.append(t.ttl(now))
    print("=" * 72)
    print("票目录      : %s" % cp.POOL_DIR_ABS)
    print("心跳文件    : %s" % cp.HEARTBEAT_FILE_ABS)
    print("有效票数    : %d   (文件数 %d / POOL_TARGET=%d / POOL_MIN=%d)"
          % (valid, len(ids), POOL_TARGET, cp.POOL_MIN))
    if hb is None:
        print("minter 心跳 : 无心跳文件（minter 未启动过）")
    else:
        alive = age is not None and age <= MINTER_HEARTBEAT_TTL
        print("minter 心跳 : age=%s alive=%s pid=%s state=%s version=%s"
              % (("%.1fs" % age) if age is not None else "-", alive,
                 hb.get("pid"), hb.get("state"), hb.get("version")))
        print("心跳内容    : %s" % json.dumps(hb, ensure_ascii=False, sort_keys=True))
    print("  storefront: %s" % (dict(by_sf) or "{}"))
    print("  ua_class  : %s" % (dict(by_uc) or "{}"))
    print("  risk_score: %s" % (dict(by_risk) or "{}"))
    print("  device    : %s" % (dict(by_dev) or "{}"))
    if ttls:
        print("  ttl       : min=%.0fs max=%.0fs" % (min(ttls), max(ttls)))
    else:
        print("  ttl       : -（池内无票）")
    print("=" * 72)
    return 0


def _build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="cookie_minter.py",
        description="常驻铸票进程：维持 .cookie_pool 水位 / 临期清理 / 心跳 / 优雅退出",
    )
    ap.add_argument("--concurrency", type=int, default=MINT_CONCURRENCY,
                    help="铸票并发（默认 %(default)s）")
    ap.add_argument("--target", type=int, default=POOL_TARGET,
                    help="目标池水位（默认 %(default)s）")
    ap.add_argument("--once", action="store_true",
                    help="只巡检补铸一轮就退出（冒烟；隐含 -v 逐张打印）")
    ap.add_argument("--no-verify", action="store_true",
                    help="落盘前跳过真实重放校验（默认开启，spec 要求开启）")
    ap.add_argument("--storefront", default="mixed",
                    choices=[*sorted(sm.STOREFRONTS), "mixed"],
                    help="门店：CN / HK / mixed（默认按 --storefront-mix 配比）")
    ap.add_argument("--storefront-mix", default=None, metavar='"CN=0.7,HK=0.3"',
                    help="池内门店配比，优先级高于 --storefront（默认 %s）" % DEFAULT_STOREFRONT_MIX)
    ap.add_argument("--interval", type=float, default=INSPECT_INTERVAL,
                    help="水位正常时的巡检周期秒数（默认 %(default)s）")
    ap.add_argument("--stats", action="store_true", help="打印当前统计与池状态后退出")
    ap.add_argument("-v", "--verbose", action="store_true", help="逐张打印铸票结果")
    return ap


def _resolve_mix(args: argparse.Namespace) -> Dict[str, float]:
    if args.storefront_mix:
        return _parse_storefront_mix(args.storefront_mix)
    if args.storefront in sm.STOREFRONTS:
        return {args.storefront.upper(): 1.0}
    return dict(STOREFRONT_MIX)


def _reap_stray_threads(code: int) -> None:
    """让进程**真的**退出：委托 :func:`proxy_pool.reap_stray_threads`。

    收尾（等在途铸票 / 最后心跳 / ``executor.shutdown`` / 退出统计）已在
    :meth:`CookieMinter.stop` 里做完，这里没有任何需要 atexit 保护的资源。
    代理池遗留的探测 worker 若不肯收敛，就跳过 atexit 直接 ``os._exit(code)``。

    ★ 预算（实测校准）：爬虫侧 ``MINTER_TERM_TIMEOUT=12s`` 是死线，本进程的收尾必须
      稳稳落在里面 ——
      ``stop()`` 等在途铸票 ≤ ``GRACEFUL_SHUTDOWN_TIMEOUT=10s``（仅在有在途任务时才吃满）
      + ``ProxyPool.stop()`` join ≤ 2s
      + 这里 grace 2s。
      而**启动期代理池预热**曾经是最大的坑：SIGTERM 到达时主线程正阻塞在
      ``pp.get_pool().start()`` 的 50 路探测里（实测 16.84s），光这一步就吃穿 12s，
      导致「优雅退出完成」打印于 17:05:42、SIGKILL 落在 17:05:44。
      现已把 minter 的 ``_stop`` 通过 ``start(stop_event=...)`` 接进代理池，
      预热可在 0.2s 内被打断，这条路径不再超时。
    """
    pp.reap_stray_threads(code, grace=2.0, warn=_warn)


def main(argv: Optional[List[str]] = None) -> int:
    args = _build_arg_parser().parse_args(argv)

    if args.stats:
        return _cmd_stats()

    try:
        mix = _resolve_mix(args)
    except ValueError as e:
        print("[minter][!] 门店配比参数错误：%s" % e)
        return 2
    if args.concurrency < 1 or args.target < 1:
        print("[minter][!] --concurrency / --target 必须 >= 1")
        return 2

    minter = CookieMinter(
        concurrency=args.concurrency,
        target=args.target,
        verify=not args.no_verify,
        storefront_mix=mix,
        inspect_interval=args.interval,
        verbose=bool(args.verbose or args.once),
    )
    _install_signal_handlers(minter)
    code = 0
    try:
        if args.once:
            code = minter.run_once()
        else:
            minter.run()
    except KeyboardInterrupt:      # 未注册处理器的兜底（例如非主线程启动）
        _warn("[退出] KeyboardInterrupt")
        code = 0
    finally:
        minter.stop()
    # ★ 收尾（在途铸票 / 最后心跳 / executor / 退出统计）已在 stop() 里做完，
    #   这里只负责让进程**真的**消失，别让代理池的探测线程把解释器拖到被 SIGKILL。
    _reap_stray_threads(code)
    return code


if __name__ == "__main__":
    sys.exit(main())
