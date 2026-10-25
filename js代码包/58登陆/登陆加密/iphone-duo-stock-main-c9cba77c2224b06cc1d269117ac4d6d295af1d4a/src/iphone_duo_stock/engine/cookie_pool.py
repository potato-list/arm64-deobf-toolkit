# -*- coding: utf-8 -*-
"""
cookie_pool.py —— 文件型 Cookie 池
====================================
铸票进程（``cookie_minter.py``）与爬虫（``list_正式.py``）之间**唯一的共享介质**。

设计要点（对应 spec `### Requirement: 文件型 Cookie 池` 与 checklist B1~B7）：

- **每票一个 JSON 文件**：``.cookie_pool/active/<id>.json``，``id`` = ``shld_bt_ck`` 的
  ``'|'`` 前 22 字符（同时也是文件名）。
- **无锁并发**：写入 = 临时文件 + ``os.replace``（原子）；淘汰 = ``os.unlink``（原子）。
  多个爬虫进程与铸票进程可以同时读写同一目录，不需要任何跨进程锁 —— 读者永远只会看到
  「完整的旧文件」或「完整的新文件」，绝不会看到半截 JSON。
- **取票零磁盘 IO**：``CookiePool`` 后台线程以 ≤1s 周期扫描目录，用 ``(文件名 → mtime)``
  做增量比对，只重读新增/变更的文件；``acquire()`` 只查内存字典 + 一把轻量锁。
- **轮转取票**：共享游标 round-robin，保证 47 个并发线程不会全部挤在同一张票上。
- **淘汰不可逆**：``evict()`` 的 id 进入本进程淘汰集合，优先级最高 —— 即使该 id 的文件
  被重新写回，本进程也不会再返回它。
- **临期过滤**：``expires_at - now < CK_SAFETY_MARGIN`` 的票既不进内存缓存，也不会被
  ``acquire()`` / ``count_valid_tickets()`` 计入。

只使用标准库，无任何第三方依赖。

命令行自测入口::

    python cookie_pool.py selftest    # 50 线程并发自测（写入 + acquire + evict ≥5s）
    python cookie_pool.py stats       # 打印当前池状态
    python cookie_pool.py fake <n>    # 造 n 张假票（fake=true）供下游联调
"""

from __future__ import annotations

import base64
import json
import os
import random
import re
import shutil
import sys
import tempfile
import threading
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

# =========================================================
# 路径与全局配置（全部可被环境变量覆盖）
# =========================================================
# engine/ -> iphone_duo_stock/ -> src/ -> 项目根（.cookie_pool/ 落在项目根，可写）
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def _abspath(p: str) -> str:
    """把配置里的相对路径解析为「相对项目根」的绝对路径。"""
    p = os.fspath(p)
    if not os.path.isabs(p):
        p = os.path.join(PROJECT_ROOT, p)
    return os.path.normpath(p)


def _env_str(name: str, default: str) -> str:
    v = os.getenv(name)
    return default if v is None or v == "" else v


def _env_int(name: str, default: int) -> int:
    v = os.getenv(name)
    if v is None or v == "":
        return default
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return default


def _env_float(name: str, default: float) -> float:
    v = os.getenv(name)
    if v is None or v == "":
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


POOL_DIR = _env_str("COOKIE_POOL_DIR", ".cookie_pool/active")
HEARTBEAT_FILE = _env_str("COOKIE_POOL_HEARTBEAT", ".cookie_pool/minter.heartbeat")
POOL_DIR_ABS = _abspath(POOL_DIR)
HEARTBEAT_FILE_ABS = _abspath(HEARTBEAT_FILE)

POOL_TARGET = _env_int("COOKIE_POOL_TARGET", 24)          # minter 维持的目标水位
POOL_MIN = _env_int("COOKIE_POOL_MIN", 4)                 # 爬虫可接受的最低水位
MINT_CONCURRENCY = _env_int("COOKIE_MINT_CONCURRENCY", 6)  # minter 铸票并发
CK_SAFETY_MARGIN = _env_int("COOKIE_CK_SAFETY_MARGIN", 300)  # 距到期 <300s 视为临期
MINTER_HEARTBEAT_TTL = _env_int("COOKIE_MINTER_HEARTBEAT_TTL", 60)  # 心跳失联阈值
POOL_WAIT_TIMEOUT = _env_float("COOKIE_POOL_WAIT_TIMEOUT", 10.0)    # 池空时最长等待
MAX_COOKIE_RETRY = _env_int("COOKIE_MAX_COOKIE_RETRY", 4)           # 单请求最多换几张票
COOKIE_MODE = _env_str("COOKIE_MODE", "full")               # "full" | "minimal"
POOL_SCAN_INTERVAL = _env_float("COOKIE_POOL_SCAN_INTERVAL", 0.5)   # 必须 <= 1s

# minimal 模式只发这两个（R3 实测 200）；full 模式发票面全部 cookie（R1 实测 200）
MINIMAL_COOKIE_KEYS = ("shld_bt_ck", "dssid2")

# 扫描周期上限：spec 要求刷新周期 SHALL NOT 超过 1s
_MAX_SCAN_INTERVAL = 1.0

_QUIET = _env_str("COOKIE_POOL_QUIET", "0") == "1"


def _log(msg: str) -> None:
    """日志风格对齐 list_正式.py：中文 + [模块] 前缀（额外带时间戳便于排查）。"""
    if _QUIET:
        return
    print("[%s][cookie_pool] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


# =========================================================
# 内部工具
# =========================================================
_ID_BAD_CHARS = re.compile(r"[^A-Za-z0-9_.\-]")
_TOKEN_ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"

# 坏文件（半截 JSON / 非法结构）读取计数：单个坏文件不得影响整池，只静默跳过并计数
_CORRUPT_LOCK = threading.Lock()
_CORRUPT_READS = 0
_CORRUPT_IDS: List[str] = []
_CORRUPT_LOGGED = 0


def _rand_token(n: int = 6) -> str:
    return "".join(random.choices(_TOKEN_ALPHABET, k=n))


def _rand_b64(n_bytes: int) -> str:
    """base64url（无 padding），16 字节 → 22 字符，与真实 ck sessionid 形态一致。"""
    return base64.urlsafe_b64encode(os.urandom(n_bytes)).decode("ascii").rstrip("=")


def _safe_id(ticket_id: str) -> str:
    """把票 id 规范化为安全的文件名片段（防路径穿越、防非法字符）。"""
    s = _ID_BAD_CHARS.sub("_", str(ticket_id or "")).replace("..", "_").strip("._")
    return s[:64]


def _pool_dir(pool_dir: Optional[str] = None) -> str:
    return _abspath(pool_dir) if pool_dir else POOL_DIR_ABS


def _ticket_path(ticket_id: str, pool_dir: Optional[str] = None) -> str:
    return os.path.join(_pool_dir(pool_dir), _safe_id(ticket_id) + ".json")


def _to_float(v: Any, default: float = 0.0) -> float:
    try:
        if v is None or v == "":
            return default
        return float(v)
    except (TypeError, ValueError):
        return default


def _to_int(v: Any, default: int = 0) -> int:
    try:
        if v is None or v == "":
            return default
        return int(float(v))
    except (TypeError, ValueError):
        return default


def _atomic_write_json(path: str, data: dict) -> None:
    """原子写：``<dir>/.<name>.tmp.<pid>.<rand>`` → ``os.replace`` → ``path``。

    临时文件以 ``.`` 开头，因此 ``list_ticket_ids()`` / ``refresh()`` 的目录扫描天然看不到它，
    读者永远只会读到完整文件（B2）。
    """
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    tmp = os.path.join(
        directory, ".%s.tmp.%d.%s" % (os.path.basename(path), os.getpid(), _rand_token(6))
    )
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _note_corrupt(ticket_id: str, path: str) -> None:
    """静默计数一个坏文件；前若干条打日志，之后只计数，避免刷屏。"""
    global _CORRUPT_READS, _CORRUPT_LOGGED
    with _CORRUPT_LOCK:
        _CORRUPT_READS += 1
        if len(_CORRUPT_IDS) < 500:
            _CORRUPT_IDS.append(ticket_id)
        _CORRUPT_LOGGED += 1
        n = _CORRUPT_READS
        should_log = _CORRUPT_LOGGED <= 10
    if should_log:
        _log("[容错] 跳过无法解析的票文件（累计 %d 次）: %s" % (n, os.path.basename(path)))


def corrupt_read_stats() -> Tuple[int, List[str]]:
    """返回 ``(坏文件读取次数, 涉及 id 列表)``，用于自测与诊断。"""
    with _CORRUPT_LOCK:
        return _CORRUPT_READS, list(_CORRUPT_IDS)


# =========================================================
# shld_bt_ck 解析
# =========================================================
def ticket_id_from_ck(ck: str) -> str:
    """``shld_bt_ck`` 的 ``'|'`` 前缀（前 22 字符），同时作为票 id / 文件名。"""
    if not ck:
        return ""
    return str(ck).split("|", 1)[0].strip()[:22]


def expires_from_ck(ck: str) -> Optional[float]:
    """从 ``<sid>|<10位unix>|<sig>|<tail>`` 中解析到期时间戳（unix 秒）。解析失败返回 None。"""
    if not ck:
        return None
    parts = str(ck).split("|")
    if len(parts) < 2:
        return None
    token = parts[1].strip()
    if not token.isdigit() or len(token) < 9:
        return None
    try:
        return float(int(token))
    except (TypeError, ValueError):
        return None


# =========================================================
# 票记录
# =========================================================
@dataclass
class Ticket:
    """一张可用的 Shield 票。字段严格对齐 ``shield_mint.py`` 的落盘 schema。"""

    id: str
    storefront: str
    ua_class: str
    user_agent: str
    impersonate: str
    cookies: dict
    minted_at: float
    expires_at: float
    risk_score: int = 30
    flags: list = field(default_factory=list)
    device: dict = field(default_factory=dict)
    # 未知字段原样保留（jsa_d_u / flagskv / pow_number / pow_took_ms / mint_seconds / fake ...）
    extra: dict = field(default_factory=dict)

    _KNOWN_KEYS = frozenset(
        {
            "id", "storefront", "ua_class", "user_agent", "impersonate",
            "cookies", "minted_at", "expires_at", "risk_score", "flags", "device",
        }
    )

    def to_dict(self) -> dict:
        """序列化。已知字段用当前值，``extra`` 里的未知字段原样补回（不覆盖已知字段）。"""
        d = {
            "id": self.id,
            "storefront": self.storefront,
            "ua_class": self.ua_class,
            "user_agent": self.user_agent,
            "impersonate": self.impersonate,
            "cookies": dict(self.cookies or {}),
            "minted_at": _to_float(self.minted_at),
            "expires_at": _to_float(self.expires_at),
            "risk_score": _to_int(self.risk_score, 30),
            "flags": list(self.flags or []),
            "device": dict(self.device or {}),
        }
        for k, v in (self.extra or {}).items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Ticket":
        """容错反序列化：缺字段给默认值，未知字段全部塞进 ``extra`` 原样保留。"""
        if not isinstance(d, dict):
            raise TypeError("票记录必须是 dict，收到 %r" % type(d).__name__)

        extra: Dict[str, Any] = {}
        for k, v in d.items():
            if k in cls._KNOWN_KEYS:
                continue
            if k == "extra" and isinstance(v, dict):
                extra.update(v)
            else:
                extra[k] = v

        cookies = d.get("cookies")
        cookies = dict(cookies) if isinstance(cookies, dict) else {}

        tid = str(d.get("id") or "").strip()
        if not tid:
            tid = ticket_id_from_ck(str(cookies.get("shld_bt_ck") or ""))

        expires = _to_float(d.get("expires_at"), 0.0)
        if not expires:
            expires = expires_from_ck(str(cookies.get("shld_bt_ck") or "")) or 0.0

        flags = d.get("flags")
        if isinstance(flags, (list, tuple, set)):
            flags = list(flags)
        elif flags in (None, ""):
            flags = []
        else:
            flags = [flags]

        device = d.get("device")
        device = dict(device) if isinstance(device, dict) else {}

        return cls(
            id=tid,
            storefront=str(d.get("storefront") or "CN"),
            ua_class=str(d.get("ua_class") or ""),
            user_agent=str(d.get("user_agent") or ""),
            impersonate=str(d.get("impersonate") or ""),
            cookies=cookies,
            minted_at=_to_float(d.get("minted_at"), 0.0),
            expires_at=expires,
            risk_score=_to_int(d.get("risk_score"), 30),
            flags=flags,
            device=device,
            extra=extra,
        )

    def ttl(self, now: Optional[float] = None) -> float:
        """剩余寿命（秒），可能为负（已过期）。"""
        if now is None:
            now = time.time()
        return _to_float(self.expires_at) - now

    def is_fresh(self, now: Optional[float] = None) -> bool:
        """``expires_at - now >= CK_SAFETY_MARGIN``（B6：临期票一律不可用）。"""
        return self.ttl(now) >= CK_SAFETY_MARGIN

    def cookies_to_send(self, mode: Optional[str] = None) -> dict:
        """按 ``COOKIE_MODE`` 返回实际要发送的 cookie 字典（返回副本，调用方可安全修改）。

        - ``minimal`` → 只返回 ``shld_bt_ck`` + ``dssid2``
        - ``full``（或其它/未知取值）→ 返回票面全部 cookie
        """
        cookies = self.cookies or {}
        m = (mode or COOKIE_MODE or "full").strip().lower()
        if m == "minimal":
            return {k: cookies[k] for k in MINIMAL_COOKIE_KEYS if k in cookies}
        return dict(cookies)

    def __repr__(self) -> str:  # 精简 repr，避免日志里打出整个 cookie
        return "<Ticket %s %s/%s s=%s ttl=%.0fs>" % (
            self.id, self.storefront, self.ua_class, self.risk_score, self.ttl(),
        )


# =========================================================
# 写入 / 淘汰 / 扫描（minter 与 crawler 都会用）
# =========================================================
def save_ticket(ticket: Any, pool_dir: Optional[str] = None) -> str:
    """原子落盘一张票，返回最终文件路径。

    ``ticket`` 可以是 :class:`Ticket` 或 dict（dict 时原样序列化，未知字段不丢）。
    """
    if isinstance(ticket, Ticket):
        data = ticket.to_dict()
    elif isinstance(ticket, dict):
        data = dict(ticket)
    else:
        raise TypeError("save_ticket 只接受 Ticket 或 dict，收到 %r" % type(ticket).__name__)

    tid = _safe_id(data.get("id"))
    if not tid:
        cookies = data.get("cookies")
        ck = cookies.get("shld_bt_ck") if isinstance(cookies, dict) else None
        tid = _safe_id(ticket_id_from_ck(str(ck or "")))
        if tid:
            data["id"] = tid
    if not tid:
        raise ValueError("票缺少可用的 id（且无法从 cookies.shld_bt_ck 推导）")

    directory = _pool_dir(pool_dir)
    os.makedirs(directory, exist_ok=True)
    final_path = os.path.join(directory, tid + ".json")
    _atomic_write_json(final_path, data)
    return final_path


def _unlink_ticket_file(ticket_id: str, pool_dir: Optional[str] = None) -> bool:
    """``os.unlink`` 票文件；吞 ``FileNotFoundError``；返回是否真的删掉了文件。"""
    sid = _safe_id(ticket_id)
    if not sid:
        return False
    path = os.path.join(_pool_dir(pool_dir), sid + ".json")
    try:
        os.unlink(path)
        return True
    except FileNotFoundError:
        return False
    except OSError as e:
        _log("[淘汰] 删除 %s.json 失败: %s" % (sid, e))
        return False


def evict(ticket_id: str, pool_dir: Optional[str] = None) -> bool:
    """淘汰一张票（进程无关的纯文件操作）。返回是否真的删掉了文件。

    爬虫侧请优先使用 :meth:`CookiePool.evict`，它会额外维护「本进程淘汰集合」（B5）。
    """
    return _unlink_ticket_file(ticket_id, pool_dir)


def list_ticket_ids(pool_dir: Optional[str] = None) -> List[str]:
    """目录扫描，只返回票 id 列表（跳过 ``.`` 开头的临时文件与非 ``.json``）。"""
    directory = _pool_dir(pool_dir)
    try:
        names = os.listdir(directory)
    except FileNotFoundError:
        return []
    except OSError as e:
        _log("[扫描] listdir(%s) 失败: %s" % (directory, e))
        return []
    out = []
    for name in names:
        if name.startswith(".") or not name.endswith(".json"):
            continue
        out.append(name[:-5])
    return out


def _read_ticket_file(path: str) -> Tuple[Optional[Ticket], str]:
    """读取并解析单个票文件，返回 ``(ticket, status)``。

    ``status`` ∈ ``ok`` / ``missing``（文件消失或不可读）/ ``corrupt``（半截 JSON、非法结构）。
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
    except FileNotFoundError:
        return None, "missing"
    except OSError:
        return None, "missing"
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return None, "corrupt"
    if not isinstance(data, dict):
        return None, "corrupt"
    try:
        return Ticket.from_dict(data), "ok"
    except Exception:
        return None, "corrupt"


def load_ticket(ticket_id: str, pool_dir: Optional[str] = None) -> Optional[Ticket]:
    """容错加载单张票：半截 JSON / 已删除 / 结构非法 一律返回 ``None``，绝不抛异常。"""
    sid = _safe_id(ticket_id)
    if not sid:
        return None
    path = os.path.join(_pool_dir(pool_dir), sid + ".json")
    ticket, status = _read_ticket_file(path)
    if status == "corrupt":
        _note_corrupt(sid, path)
    return ticket


def count_valid_tickets(now: Optional[float] = None, pool_dir: Optional[str] = None) -> int:
    """统计池内**可用**票数：排除已过期与临期（``expires_at - now < CK_SAFETY_MARGIN``）。"""
    now = time.time() if now is None else float(now)
    n = 0
    for tid in list_ticket_ids(pool_dir):
        t = load_ticket(tid, pool_dir)
        if t is not None and t.is_fresh(now):
            n += 1
    return n


def purge_expired(now: Optional[float] = None, pool_dir: Optional[str] = None) -> int:
    """minter 用：删除临期与过期票（顺带清掉无法解析的坏文件），返回实际删除数。"""
    now = time.time() if now is None else float(now)
    removed = 0
    for tid in list_ticket_ids(pool_dir):
        t = load_ticket(tid, pool_dir)
        if t is not None and t.is_fresh(now):
            continue
        if _unlink_ticket_file(tid, pool_dir):
            removed += 1
    return removed


# =========================================================
# 心跳（minter 写，crawler 读）
# =========================================================
def write_heartbeat(pool_dir: Optional[str] = None, **fields: Any) -> None:
    """原子写心跳文件；自动补 ``ts`` 字段（unix 秒）。

    ``pool_dir`` 在此处指**心跳文件路径**（默认 :data:`HEARTBEAT_FILE_ABS`）。
    """
    path = _abspath(pool_dir) if pool_dir else HEARTBEAT_FILE_ABS
    data = dict(fields)
    data["ts"] = time.time()
    try:
        _atomic_write_json(path, data)
    except OSError as e:
        _log("[心跳] 写入失败 %s: %s" % (path, e))


def read_heartbeat(heartbeat_file: Optional[str] = None) -> Optional[dict]:
    """读取心跳；文件不存在 / 半截 JSON 一律返回 ``None``。"""
    path = _abspath(heartbeat_file) if heartbeat_file else HEARTBEAT_FILE_ABS
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
    except FileNotFoundError:
        return None
    except OSError:
        return None
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        # 兜底：裸时间戳文本
        try:
            return {"ts": float(raw.strip())}
        except (ValueError, AttributeError):
            return None
    if isinstance(data, dict):
        return data
    if isinstance(data, (int, float)):
        return {"ts": float(data)}
    return None


def heartbeat_age(now: Optional[float] = None, heartbeat_file: Optional[str] = None) -> Optional[float]:
    """心跳年龄（秒）。无心跳文件 / 无时间戳 → ``None``。"""
    hb = read_heartbeat(heartbeat_file)
    if not hb:
        return None
    now = time.time() if now is None else float(now)
    ts = _to_float(hb.get("ts"), 0.0)
    if ts <= 0:
        path = _abspath(heartbeat_file) if heartbeat_file else HEARTBEAT_FILE_ABS
        try:
            ts = os.stat(path).st_mtime
        except OSError:
            return None
    return now - ts


# =========================================================
# 便捷函数
# =========================================================
def build_cookie_header(ticket: Ticket, mode: Optional[str] = None) -> str:
    """把 ``cookies_to_send()`` 拼成 ``'k=v; k2=v2'`` 形式的 Cookie 头字符串。"""
    if ticket is None:
        return ""
    return "; ".join("%s=%s" % (k, v) for k, v in ticket.cookies_to_send(mode).items())


# =========================================================
# 爬虫侧只读视图
# =========================================================
class CookiePool:
    """爬虫侧的只读 cookie 池视图。

    - 后台守护线程按 ``scan_interval``（默认 0.5s，硬上限 1s）扫描目录并增量刷新内存缓存；
    - :meth:`acquire` **只做内存操作 + 一把轻量锁**，取票路径上绝不发生磁盘扫描（B3）；
    - 磁盘 IO（``listdir`` / ``stat`` / ``open``）全部在锁**外**完成，只在合并结果时短暂持锁，
      因此刷新不会阻塞 47 个并发取票线程。

    锁策略：单把 ``threading.RLock``（``self._lock``）保护
    ``_tickets`` / ``_order`` / ``_mtimes`` / ``_evicted`` / ``_rr``；
    ``self._cond`` 复用同一把锁，供 :meth:`wait_for_ticket` 阻塞等待新票。
    """

    def __init__(
        self,
        pool_dir: Optional[str] = None,
        scan_interval: float = POOL_SCAN_INTERVAL,
        cookie_mode: str = COOKIE_MODE,
        auto_start: bool = True,
    ) -> None:
        self._pool_dir = _abspath(pool_dir) if pool_dir else POOL_DIR_ABS
        interval = _to_float(scan_interval, POOL_SCAN_INTERVAL)
        if interval > _MAX_SCAN_INTERVAL:
            _log("[初始化] scan_interval=%.3fs 超过 spec 上限 %.1fs，已夹紧" % (interval, _MAX_SCAN_INTERVAL))
            interval = _MAX_SCAN_INTERVAL
        self._scan_interval = max(0.05, interval)
        self.cookie_mode = (cookie_mode or COOKIE_MODE or "full").strip().lower()

        self._lock = threading.RLock()
        self._cond = threading.Condition(self._lock)
        self._start_lock = threading.Lock()

        self._tickets: Dict[str, Ticket] = {}      # id -> Ticket（只含可用票）
        self._mtimes: Dict[str, float] = {}        # id -> 文件 mtime（增量刷新依据）
        self._order: List[str] = []                # round-robin 稳定顺序
        self._evicted: Set[str] = set()            # 本进程淘汰集合（优先级最高，B5）
        self._rr = 0                               # 共享轮转游标

        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._last_summary = -1

        if auto_start:
            self.start()

    # ---------------- 生命周期 ----------------
    @property
    def pool_dir(self) -> str:
        return self._pool_dir

    def start(self) -> None:
        """启动后台刷新线程（幂等）。启动时先同步刷新一次，便于调用方立刻取到票。"""
        with self._start_lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop_event.clear()
            try:
                os.makedirs(self._pool_dir, exist_ok=True)
            except OSError as e:
                _log("[初始化] 创建池目录 %s 失败: %s" % (self._pool_dir, e))
            try:
                self.refresh(force=True)
            except Exception as e:  # 刷新失败不应阻止启动
                _log("[初始化] 首次刷新失败: %r" % (e,))
            th = threading.Thread(
                target=self._scan_loop,
                name="cookie-pool-scan-%d" % os.getpid(),
                daemon=True,
            )
            self._thread = th
            th.start()
            _log("[初始化] 池目录=%s 扫描周期=%.2fs cookie_mode=%s 当前可用=%d"
                 % (self._pool_dir, self._scan_interval, self.cookie_mode, self.size()))

    def stop(self) -> None:
        """停止后台线程（幂等），带超时 join，并唤醒所有等待者。"""
        self._stop_event.set()
        th = self._thread
        self._thread = None
        if th is not None and th.is_alive() and th is not threading.current_thread():
            th.join(timeout=self._scan_interval + 2.0)
        with self._cond:
            self._cond.notify_all()

    def __enter__(self) -> "CookiePool":
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()

    def _scan_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.refresh()
            except Exception as e:
                _log("[刷新] 异常（已忽略，池继续服务）: %r" % (e,))
            # Event.wait 可被 stop() 立即打断，且不忙等
            self._stop_event.wait(self._scan_interval)

    # ---------------- 刷新 ----------------
    def refresh(self, force: bool = False) -> None:
        """扫描目录，用 ``(文件名 → mtime)`` 增量比对刷新内存缓存。

        - 只读取「新增」或「mtime 变化」的文件，避免每 0.5s 全量重读所有 JSON；
        - 磁盘上消失的文件从缓存剔除；
        - 同时剔除本进程已淘汰的票（B5）与临期/过期票（B6）；
        - 坏文件（半截 JSON）静默跳过并计数，不影响整池（B4）。
        """
        now = time.time()

        # --- 阶段1：锁外做目录扫描 + stat ---
        try:
            names = os.listdir(self._pool_dir)
        except FileNotFoundError:
            names = []
            try:
                os.makedirs(self._pool_dir, exist_ok=True)
            except OSError:
                pass
        except OSError as e:
            _log("[刷新] listdir 失败: %s" % e)
            names = []

        seen: Dict[str, float] = {}
        for name in names:
            if name.startswith(".") or not name.endswith(".json"):
                continue  # 跳过临时文件与非票文件
            tid = name[:-5]
            try:
                seen[tid] = os.stat(os.path.join(self._pool_dir, name)).st_mtime
            except OSError:
                continue  # 刚好被别的进程 unlink 了

        # --- 阶段2：短暂持锁，算出需要重读的 id ---
        with self._lock:
            prev = self._mtimes
            evicted = self._evicted
            to_read = [
                tid for tid, mt in seen.items()
                if tid not in evicted and (force or prev.get(tid) != mt)
            ]
            gone = [tid for tid in prev if tid not in seen]

        # --- 阶段3：锁外读文件（磁盘 IO 不阻塞 acquire）---
        loaded: Dict[str, Ticket] = {}
        corrupt: List[Tuple[str, float]] = []
        vanished: List[str] = []
        for tid in to_read:
            path = os.path.join(self._pool_dir, tid + ".json")
            ticket, status = _read_ticket_file(path)
            if status == "ok" and ticket is not None:
                loaded[tid] = ticket
            elif status == "corrupt":
                _note_corrupt(tid, path)
                corrupt.append((tid, seen[tid]))
            else:
                vanished.append(tid)

        # --- 阶段4：短暂持锁合并结果 ---
        with self._cond:
            for tid in gone:
                self._tickets.pop(tid, None)
                self._mtimes.pop(tid, None)
            for tid in corrupt:
                # 记下 mtime，避免每周期反复重读同一个坏文件；文件被重写后 mtime 变化会再读一次
                self._tickets.pop(tid[0], None)
                self._mtimes[tid[0]] = tid[1]
            for tid, mt in seen.items():
                if tid in evicted:
                    self._tickets.pop(tid, None)
                    self._mtimes.pop(tid, None)
                    continue
                if tid in loaded:
                    self._tickets[tid] = loaded[tid]
                    self._mtimes[tid] = mt
            # 临期/过期票移出可用集合（保留 mtime，避免每周期重读同一个临期文件）
            stale = [tid for tid, t in self._tickets.items() if not t.is_fresh(now)]
            for tid in stale:
                self._tickets.pop(tid, None)
            self._rebuild_order_locked()
            changed = bool(loaded or gone or stale or corrupt)
            total = len(self._tickets)
            notify = changed or total != self._last_summary
            self._last_summary = total
            if notify:
                self._cond.notify_all()

        if changed and (loaded or gone or stale):
            _log("[刷新] 可用票 %d 张（新增 %d / 消失 %d / 临期剔除 %d / 坏文件 %d）"
                 % (total, len(loaded), len(gone), len(stale), len(corrupt)))
        del vanished  # 仅作调试用途

    def _rebuild_order_locked(self) -> None:
        """重建 round-robin 顺序：保留既有相对次序，新增 id 按字典序追加到尾部。"""
        alive = self._tickets
        order = [tid for tid in self._order if tid in alive]
        known = set(order)
        for tid in sorted(alive.keys()):
            if tid not in known:
                order.append(tid)
                known.add(tid)
        self._order = order
        if self._rr >= len(order):
            self._rr = 0

    # ---------------- 取票 ----------------
    def _pick_locked(
        self,
        now: float,
        storefront: Optional[str],
        ua_class: Optional[str],
        exclude: Optional[Set[str]],
    ) -> Optional[Ticket]:
        """纯内存的 round-robin 选票；**必须在持有 self._lock 时调用**。"""
        order = self._order
        n = len(order)
        if n == 0:
            return None
        sf = storefront.strip().upper() if isinstance(storefront, str) and storefront else None
        uc = ua_class.strip().lower() if isinstance(ua_class, str) and ua_class else None
        evicted = self._evicted
        tickets = self._tickets
        start = self._rr % n
        for i in range(n):
            idx = start + i
            if idx >= n:
                idx -= n
            tid = order[idx]
            if tid in evicted:                       # B5：淘汰集合优先级最高
                continue
            if exclude is not None and tid in exclude:
                continue
            t = tickets.get(tid)
            if t is None:
                continue
            if sf is not None and (t.storefront or "").upper() != sf:
                continue
            if uc is not None and (t.ua_class or "").lower() != uc:
                continue
            if not t.is_fresh(now):                  # B6：临期/过期不取
                continue
            self._rr = idx + 1 if idx + 1 < n else 0  # 共享游标 → 并发线程各拿不同票
            return t
        return None

    def acquire(
        self,
        storefront: Optional[str] = None,
        ua_class: Optional[str] = None,
        exclude: Optional[Set[str]] = None,
    ) -> Optional[Ticket]:
        """从内存缓存轮转取一张票（round-robin，线程安全，**无任何磁盘 IO**）。

        :param storefront: ``"CN"`` / ``"HK"``，``None`` 表示不限
        :param ua_class:   ``"c"``（桌面 Chrome）/ ``"s"``（移动 Safari），``None`` 表示不限
        :param exclude:    本次请求已经试过、需要跳过的票 id 集合（配合 ``MAX_COOKIE_RETRY``）
        :return: 无可用票时返回 ``None``

        返回的是缓存内的共享对象，调用方 SHALL 只读（``cookies_to_send()`` 已返回副本）。
        """
        with self._lock:
            return self._pick_locked(time.time(), storefront, ua_class, exclude)

    def wait_for_ticket(
        self,
        timeout: float = POOL_WAIT_TIMEOUT,
        storefront: Optional[str] = None,
        ua_class: Optional[str] = None,
    ) -> Optional[Ticket]:
        """池空时阻塞等待新票，超时返回 ``None``（由调用方跳过本轮，不崩溃）。

        用 ``Condition.wait`` 挂起，由后台刷新线程在池变动时 ``notify_all`` 唤醒；
        同时带 0.25s 的等待上限兜底，不忙等、不占满 CPU。
        """
        deadline = time.time() + max(0.0, _to_float(timeout, POOL_WAIT_TIMEOUT))
        with self._cond:
            while True:
                t = self._pick_locked(time.time(), storefront, ua_class, None)
                if t is not None:
                    return t
                remaining = deadline - time.time()
                if remaining <= 0:
                    return None
                self._cond.wait(min(remaining, 0.25))

    # ---------------- 淘汰 ----------------
    def evict(self, ticket_id: str) -> None:
        """淘汰一张票（幂等）：删文件 + 加入本进程淘汰集合 + 从内存缓存移除。

        淘汰集合优先级最高 —— 即使 minter 之后用同一 id 把文件写回，本进程也不再返回它（B5）。
        """
        sid = _safe_id(ticket_id)
        if not sid:
            return
        with self._cond:
            self._evicted.add(sid)
            self._tickets.pop(sid, None)
            self._mtimes.pop(sid, None)
            if sid in self._order:
                self._order = [t for t in self._order if t != sid]
                if self._rr >= len(self._order):
                    self._rr = 0
        _unlink_ticket_file(sid, self._pool_dir)

    def evicted_ids(self) -> Set[str]:
        """本进程已淘汰的票 id 集合（副本）。"""
        with self._lock:
            return set(self._evicted)

    # ---------------- 观测 ----------------
    def size(self) -> int:
        """内存缓存中当前**可用**（未过期、未临期）的票数。"""
        now = time.time()
        with self._lock:
            return sum(1 for t in self._tickets.values() if t.is_fresh(now))

    def stats(self) -> dict:
        """池状态快照（含 minter 心跳），供每轮汇总日志与熔断判据使用。"""
        now = time.time()
        with self._lock:
            tickets = [t for t in self._tickets.values() if t.is_fresh(now)]
            evicted_n = len(self._evicted)
        by_sf: Counter = Counter()
        by_uc: Counter = Counter()
        by_risk: Counter = Counter()
        ttls: List[float] = []
        for t in tickets:
            by_sf[t.storefront or "?"] += 1
            by_uc[t.ua_class or "?"] += 1
            by_risk[_to_int(t.risk_score, -1)] += 1
            ttls.append(t.ttl(now))
        age = heartbeat_age(now)
        corrupt_n, _ = corrupt_read_stats()
        return {
            "total": len(tickets),
            "by_storefront": dict(by_sf),
            "by_ua_class": dict(by_uc),
            "evicted": evicted_n,
            "min_ttl": min(ttls) if ttls else 0.0,
            "max_ttl": max(ttls) if ttls else 0.0,
            "risk_scores": dict(by_risk),
            "heartbeat_age": age,
            "minter_alive": age is not None and age <= MINTER_HEARTBEAT_TTL,
            # 以下为诊断附加字段
            "corrupt_reads": corrupt_n,
            "pool_dir": self._pool_dir,
            "scan_interval": self._scan_interval,
            "cookie_mode": self.cookie_mode,
        }

    def pool_status_reason(self) -> str:
        """可区分的告警原因：``ok`` / ``minter_lost`` / ``pool_empty`` / ``pool_low``。

        优先级：铸票进程失联 > 票全部失效 > 水位偏低 > 正常。
        （失联是「因」，池空是「果」；两者同时成立时报因，调用方可用 :meth:`stats`
        同时拿到 ``total`` 与 ``heartbeat_age`` 打出完整告警。）
        """
        age = heartbeat_age()
        if age is None or age > MINTER_HEARTBEAT_TTL:
            return "minter_lost"
        total = self.size()
        if total <= 0:
            return "pool_empty"
        if total < POOL_MIN:
            return "pool_low"
        return "ok"

    # ---------------- cookie 便捷方法 ----------------
    def cookies_to_send(self, ticket: Ticket, mode: Optional[str] = None) -> dict:
        return ticket.cookies_to_send(mode or self.cookie_mode)

    def cookie_header(self, ticket: Ticket, mode: Optional[str] = None) -> str:
        return build_cookie_header(ticket, mode or self.cookie_mode)


# =========================================================
# 假票工厂（仅供 `fake` 命令与自测使用；真票由 shield_mint.py 铸造）
# =========================================================
_FAKE_DEVICES = [
    {
        "ua_class": "s",
        "user_agent": ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) "
                       "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"),
        "impersonate": "safari18_0_ios",
        "viewport": [390, 844], "deviceScaleFactor": 3, "mobile": True,
        "maxTouchPoints": 5, "platform": "iPhone", "locale": "zh-CN", "timezoneId": "Asia/Shanghai",
    },
    {
        "ua_class": "c",
        "user_agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
        "impersonate": "chrome131",
        "viewport": [1440, 900], "deviceScaleFactor": 2, "mobile": False,
        "maxTouchPoints": 0, "platform": "macOS", "locale": "zh-CN", "timezoneId": "Asia/Shanghai",
    },
    {
        "ua_class": "s",
        "user_agent": ("Mozilla/5.0 (iPad; CPU OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
                       "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"),
        "impersonate": "safari18_0_ios",
        "viewport": [834, 1194], "deviceScaleFactor": 2, "mobile": True,
        "maxTouchPoints": 5, "platform": "iPad", "locale": "zh-CN", "timezoneId": "Asia/Shanghai",
    },
    {
        "ua_class": "c",
        "user_agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
        "impersonate": "chrome131",
        "viewport": [1920, 1080], "deviceScaleFactor": 1, "mobile": False,
        "maxTouchPoints": 0, "platform": "Win32", "locale": "zh-CN", "timezoneId": "Asia/Shanghai",
    },
    {
        "ua_class": "s",
        "user_agent": ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) "
                       "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"),
        "impersonate": "safari17_2_ios",
        "viewport": [393, 852], "deviceScaleFactor": 3, "mobile": True,
        "maxTouchPoints": 5, "platform": "iPhone", "locale": "zh-Hans-CN", "timezoneId": "Asia/Shanghai",
    },
    {
        "ua_class": "c",
        "user_agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
        "impersonate": "chrome131",
        "viewport": [1600, 1200], "deviceScaleFactor": 1, "mobile": False,
        "maxTouchPoints": 0, "platform": "Linux x86_64", "locale": "zh-CN", "timezoneId": "Asia/Shanghai",
    },
]


def make_fake_ticket(
    index: int = 0,
    ttl_seconds: float = 7200.0,
    storefront: Optional[str] = None,
    ua_class: Optional[str] = None,
    now: Optional[float] = None,
    mark_fake: bool = True,
) -> Ticket:
    """造一张结构与真票完全一致的**假票**（ck 是随机串，打真实接口必然 541）。

    仅用于 ``fake`` 命令与并发自测：让下游在没有真票时也能联调取票/淘汰/换票链路。
    """
    now = time.time() if now is None else float(now)
    # 用 index//2 选设备：index 的奇偶已被 storefront 占用，若直接用 index%6 会让
    # ua_class 与 storefront 完全绑定（只出现 CN/s 与 HK/c），下游按
    # acquire(storefront=..., ua_class=...) 取票时会有一半组合永远取不到。
    dev = _FAKE_DEVICES[(index // 2) % len(_FAKE_DEVICES)]
    if ua_class is not None:
        dev = next((d for d in _FAKE_DEVICES if d["ua_class"] == ua_class), dev)
    sf = storefront or ("HK" if index % 2 == 1 else "CN")

    sid = _rand_b64(16)  # 22 字符
    expires = int(now + ttl_seconds)
    ck = "%s|%d|%s|%s" % (sid, expires, _rand_b64(256), _rand_b64(32))
    ua_cls = dev["ua_class"]

    cookies = {
        "shld_bt_ck": ck,
        "dssid2": "%s-%s-%s-%s-%s" % (_rand_b64(6), _rand_b64(2), _rand_b64(2), _rand_b64(2), _rand_b64(6)),
        "dssf": "1",
        "as_dc": "ucp6" if sf == "CN" else "hk",
        "geo": sf,
        "shld_bt_m": "%s|%d|%s|%s" % (_rand_b64(16), expires, _rand_b64(16), _rand_b64(24)),
    }

    t = Ticket(
        id=ticket_id_from_ck(ck),
        storefront=sf,
        ua_class=ua_cls,
        user_agent=dev["user_agent"],
        impersonate=dev["impersonate"],
        cookies=cookies,
        minted_at=now,
        expires_at=float(expires),
        risk_score=30,
        flags=["P"],
        device={k: v for k, v in dev.items() if k not in ("user_agent", "impersonate")},
        extra={
            "jsa_d_u": ua_cls,
            "flagskv": {"patSkip": True} if ua_cls == "c" else {"patStts": 401},
            "pow_number": random.randint(1000, 999999),
            "pow_took_ms": random.randint(80, 900),
            "mint_seconds": round(random.uniform(0.2, 0.9), 3),
        },
    )
    if mark_fake:
        t.extra["fake"] = True
    return t


# =========================================================
# CLI：selftest / stats / fake
# =========================================================
def _cmd_stats() -> int:
    pool = CookiePool(auto_start=False)
    pool.refresh(force=True)
    st = pool.stats()
    reason = pool.pool_status_reason()
    print("=" * 68)
    print("池目录      : %s" % st["pool_dir"])
    print("心跳文件    : %s" % HEARTBEAT_FILE_ABS)
    print("状态原因    : %s" % reason)
    print("可用票数    : %d   (POOL_MIN=%d / POOL_TARGET=%d)" % (st["total"], POOL_MIN, POOL_TARGET))
    print("  storefront: %s" % (st["by_storefront"] or "{}"))
    print("  ua_class  : %s" % (st["by_ua_class"] or "{}"))
    print("  risk_score: %s" % (st["risk_scores"] or "{}"))
    if st["total"]:
        print("  ttl       : min=%.1fs  max=%.1fs" % (st["min_ttl"], st["max_ttl"]))
    else:
        print("  ttl       : -（池内无可用票）")
    print("已淘汰      : %d" % st["evicted"])
    print("坏文件读取  : %d" % st["corrupt_reads"])
    if st["heartbeat_age"] is None:
        print("minter 心跳 : 无心跳文件（alive=False）")
    else:
        print("minter 心跳 : %.1fs 前（alive=%s, TTL=%ds）"
              % (st["heartbeat_age"], st["minter_alive"], MINTER_HEARTBEAT_TTL))
    hb = read_heartbeat()
    if hb:
        print("心跳内容    : %s" % json.dumps(hb, ensure_ascii=False, sort_keys=True))
    print("-" * 68)
    now = time.time()
    with pool._lock:  # 仅 CLI 展示用
        tickets = sorted(pool._tickets.values(), key=lambda x: x.id)
    if not tickets:
        print("（池内无票。可执行 `python cookie_pool.py fake 5` 造假票联调）")
    for t in tickets:
        print("  %-24s %s/%s s=%-3s ttl=%7.1fs fake=%s" % (
            t.id, t.storefront, t.ua_class, t.risk_score, t.ttl(now),
            bool(t.extra.get("fake")),
        ))
    print("=" * 68)
    return 0


def _cmd_fake(n: int) -> int:
    n = max(1, int(n))
    os.makedirs(POOL_DIR_ABS, exist_ok=True)
    now = time.time()
    paths = []
    for i in range(n):
        t = make_fake_ticket(index=i, ttl_seconds=7200.0, now=now)
        paths.append(save_ticket(t))
    _log("[fake] 已写入 %d 张假票到 %s" % (n, POOL_DIR_ABS))
    for p in paths:
        print("  %s" % p)
    _log("[fake] 提示：假票的 shld_bt_ck 是随机串，打真实接口必然 541，仅用于联调取票/换票/淘汰链路")
    _log("[fake] 清理：rm -f %s/*.json" % POOL_DIR_ABS)
    st = CookiePool(auto_start=False)
    st.refresh(force=True)
    s = st.stats()
    _log("[fake] 当前池: total=%d by_storefront=%s by_ua_class=%s min_ttl=%.1fs"
         % (s["total"], s["by_storefront"], s["by_ua_class"], s["min_ttl"]))
    return 0


# ---------------- selftest ----------------
_SELFTEST_ERRORS: List[str] = []
_SELFTEST_ERR_LOCK = threading.Lock()


def _st_fail(msg: str) -> None:
    with _SELFTEST_ERR_LOCK:
        if len(_SELFTEST_ERRORS) < 200:
            _SELFTEST_ERRORS.append(msg)


_SEED_TICKETS = 200  # 并发压测开局预置的票数


def _selftest_concurrency(tmp_dir: str, duration: float = 6.0) -> dict:
    """3.7：50 线程并发 acquire/evict 与写入端同时跑 ≥5s。"""
    # 预置足够多的票：44 个 reader 以 ~3 万次/秒 的频率轮询，若种子太少，
    # 开跑瞬间就会被 evict 抽干，前 1~2 秒全是 miss（那是压测参数问题，不是池的问题）。
    seed_now = time.time()
    for i in range(_SEED_TICKETS):
        save_ticket(make_fake_ticket(index=i, ttl_seconds=7200.0, now=seed_now), tmp_dir)

    pool = CookiePool(pool_dir=tmp_dir, scan_interval=0.2, cookie_mode="full", auto_start=True)

    stop = threading.Event()
    counters = Counter()
    ctr_lock = threading.Lock()
    acquired_ids = Counter()
    latencies: List[float] = []
    lat_lock = threading.Lock()
    _MAX_EVICT = 3  # 每个 reader 线程最多淘汰几张票（44 × 3 = 132 次 B5 验证）

    def bump(key: str, n: int = 1) -> None:
        with ctr_lock:
            counters[key] += n

    # ---- 写入端：4 线程持续 save_ticket（含覆盖同 id，触发 mtime 变化）----
    def writer(wid: int) -> None:
        i = 0
        try:
            while not stop.is_set():
                i += 1
                # 30% 造临期票（ttl=60 < CK_SAFETY_MARGIN=300），验证 B6：不可被取用且会被 purge
                ttl = 60.0 if (i % 10) < 3 else 7200.0
                t = make_fake_ticket(index=wid * 7 + i, ttl_seconds=ttl)
                save_ticket(t, tmp_dir)
                bump("saved")
                if i % 15 == 0:  # 覆盖写：同 id 重写，验证增量刷新走 mtime 分支
                    save_ticket(t, tmp_dir)
                    bump("overwritten")
                time.sleep(0.03)
        except Exception as e:
            _st_fail("writer%d 异常: %r" % (wid, e))

    # ---- 坏文件注入端：1 线程，模拟「非原子写 + 进程崩溃」留下的半截 JSON ----
    def corruptor() -> None:
        ids = ("CORRUPT_A", "CORRUPT_B")
        try:
            while not stop.is_set():
                for cid in ids:
                    path = os.path.join(tmp_dir, cid + ".json")
                    with open(path, "w", encoding="utf-8") as f:
                        f.write('{"id": "%s", "cookies": {"shld_bt_ck": "aaa|179' % cid)
                        f.flush()  # 故意不写完，模拟半截 JSON
                bump("corrupt_injected", 2)
                time.sleep(0.25)
        except Exception as e:
            _st_fail("corruptor 异常: %r" % (e,))

    # ---- 清理端：1 线程，模拟 minter 巡检 ----
    def purger() -> None:
        try:
            while not stop.is_set():
                removed = purge_expired(pool_dir=tmp_dir)
                if removed:
                    bump("purged", removed)
                time.sleep(0.5)
        except Exception as e:
            _st_fail("purger 异常: %r" % (e,))

    # ---- 读取端：44 线程 acquire / evict / wait_for_ticket / stats ----
    def reader(rid: int) -> None:
        rng = random.Random(1000 + rid)
        local_evicted = 0
        try:
            while not stop.is_set():
                sf = rng.choice([None, None, "CN", "HK"])
                uc = rng.choice([None, None, "c", "s"])
                t0 = time.perf_counter()
                t = pool.acquire(storefront=sf, ua_class=uc)
                dt = time.perf_counter() - t0
                with lat_lock:
                    if len(latencies) < 200000:
                        latencies.append(dt)
                if t is None:
                    bump("miss")
                else:
                    bump("hit")
                    with ctr_lock:
                        acquired_ids[t.id] += 1
                    # B6：取到的票必须未临期
                    if t.ttl() < CK_SAFETY_MARGIN - 0.5:
                        _st_fail("取到临期票 %s ttl=%.1f" % (t.id, t.ttl()))
                    # B7：cookie 模式
                    if len(t.cookies_to_send("minimal")) > 2:
                        _st_fail("minimal 模式返回了超过 2 个 cookie")
                    if "shld_bt_ck" not in t.cookies_to_send("full"):
                        _st_fail("full 模式缺少 shld_bt_ck")
                    build_cookie_header(t, "minimal")

                # 偶发淘汰，并立刻验证 B5：淘汰后本线程再也取不到它
                # 每线程最多淘汰 _MAX_EVICT 次：reader 轮询频率（~2 万次/秒）远高于 writer
                # 产票速度（~90 张/秒），若按比例无限淘汰，池会被抽干、命中率失真。
                if t is not None and local_evicted < _MAX_EVICT and rng.random() < 0.05:
                    victim = t.id
                    pool.evict(victim)
                    local_evicted += 1
                    bump("evicted")
                    if os.path.exists(os.path.join(tmp_dir, victim + ".json")):
                        _st_fail("evict 后文件仍存在: %s" % victim)
                    for _ in range(20):
                        again = pool.acquire()
                        if again is not None and again.id == victim:
                            _st_fail("B5 违规：已淘汰票 %s 又被 acquire 返回" % victim)
                            break

                if rng.random() < 0.02:
                    pool.wait_for_ticket(timeout=0.05)
                    bump("waited")
                if rng.random() < 0.01:
                    pool.stats()
                    pool.pool_status_reason()
                    bump("stats")
                time.sleep(0.001)
        except Exception as e:
            _st_fail("reader%d 异常: %r" % (rid, e))

    threads: List[threading.Thread] = []
    for w in range(4):
        threads.append(threading.Thread(target=writer, args=(w,), name="st-writer-%d" % w))
    threads.append(threading.Thread(target=corruptor, name="st-corruptor"))
    threads.append(threading.Thread(target=purger, name="st-purger"))
    for r in range(44):
        threads.append(threading.Thread(target=reader, args=(r,), name="st-reader-%d" % r))
    assert len(threads) == 50, len(threads)

    t_start = time.perf_counter()
    for th in threads:
        th.start()
    try:
        time.sleep(duration)
    finally:
        stop.set()
    hung = []
    for th in threads:
        th.join(timeout=15)
        if th.is_alive():
            hung.append(th.name)
    elapsed = time.perf_counter() - t_start
    pool.stop()

    corrupt_reads, corrupt_ids = corrupt_read_stats()
    bad_corrupt = [c for c in corrupt_ids if not c.startswith("CORRUPT")]

    lat_sorted = sorted(latencies) if latencies else [0.0]

    def pct(p: float) -> float:
        idx = min(len(lat_sorted) - 1, int(len(lat_sorted) * p))
        return lat_sorted[idx] * 1e6  # → 微秒

    top = acquired_ids.most_common()
    _hits = counters.get("hit", 0)
    _miss = counters.get("miss", 0)
    return {
        "elapsed": elapsed,
        "hung": hung,
        "counters": dict(counters),
        "hit_rate": _hits / max(1, _hits + _miss),
        "distinct_tickets": len(acquired_ids),
        "top_ticket_share": (top[0][1] / max(1, sum(acquired_ids.values()))) if top else 0.0,
        "lat_avg_us": (sum(lat_sorted) / len(lat_sorted)) * 1e6,
        "lat_p99_us": pct(0.99),
        "lat_max_us": lat_sorted[-1] * 1e6,
        "corrupt_reads": corrupt_reads,
        "corrupt_injected": counters.get("corrupt_injected", 0),
        "bad_corrupt_ids": bad_corrupt,
        "final_stats": pool.stats(),
        "leftover_tmp": [n for n in os.listdir(tmp_dir) if n.startswith(".") and ".tmp." in n],
    }


def _selftest_deterministic(tmp_dir: str) -> List[str]:
    """确定性的 B2 / B5 / B6 / B7 / 坏文件容错 校验，返回失败原因列表。"""
    fails: List[str] = []
    now = time.time()
    corrupt_before, _ = corrupt_read_stats()

    # ---- B2：原子写 + 无临时文件残留 ----
    z = make_fake_ticket(index=1, ttl_seconds=7200.0, now=now)
    path = save_ticket(z, tmp_dir)
    if not os.path.exists(path):
        fails.append("B2: save_ticket 后文件不存在")
    if os.path.basename(path) != z.id + ".json":
        fails.append("B2: 文件名应为 <id>.json，实际 %s" % os.path.basename(path))
    leftovers = [n for n in os.listdir(tmp_dir) if n.startswith(".") and ".tmp." in n]
    if leftovers:
        fails.append("B2: 残留临时文件 %s" % leftovers)

    # ---- 字段完整性（B1）+ extra 原样保留 ----
    loaded = load_ticket(z.id, tmp_dir)
    if loaded is None:
        fails.append("B1: load_ticket 返回 None")
    else:
        for k in ("id", "storefront", "ua_class", "user_agent", "impersonate",
                  "cookies", "minted_at", "expires_at", "risk_score", "flags", "device"):
            if k not in loaded.to_dict():
                fails.append("B1: 缺字段 %s" % k)
        for k in ("jsa_d_u", "flagskv", "pow_number", "pow_took_ms", "mint_seconds", "fake"):
            if k not in loaded.extra:
                fails.append("extra 字段丢失: %s" % k)
        if loaded.to_dict() != z.to_dict():
            fails.append("to_dict/from_dict 往返不一致")

    # ---- B5：淘汰不可逆（即使同 id 被重新写回）----
    pool = CookiePool(pool_dir=tmp_dir, scan_interval=0.2, auto_start=True)
    pool.refresh(force=True)
    got = None
    for _ in range(50):
        t = pool.acquire()
        if t is not None and t.id == z.id:
            got = t
            break
    if got is None:
        fails.append("B5: 未能 acquire 到刚写入的票")
    else:
        pool.evict(z.id)
        if os.path.exists(path):
            fails.append("B5: evict 后文件仍存在")
        if z.id not in pool.evicted_ids():
            fails.append("B5: evict 后不在 evicted_ids()")
        # minter 用同一 id 重新写回
        save_ticket(z, tmp_dir)
        pool.refresh(force=True)
        for _ in range(300):
            t = pool.acquire()
            if t is not None and t.id == z.id:
                fails.append("B5 违规：同 id 写回后又被 acquire 返回")
                break
        # 幂等
        pool.evict(z.id)
        pool.evict(z.id)
        if not os.path.exists(path):
            pass
        elif os.path.exists(path):
            fails.append("B5: 第二次 evict 未删除被写回的文件")
    pool.stop()

    # ---- B6：临期票不可取用、count_valid_tickets 不计入、purge_expired 删除 ----
    pool2 = CookiePool(pool_dir=tmp_dir, scan_interval=0.2, auto_start=True)
    near = make_fake_ticket(index=2, ttl_seconds=CK_SAFETY_MARGIN - 60, now=now)
    save_ticket(near, tmp_dir)
    pool2.refresh(force=True)
    for _ in range(200):
        t = pool2.acquire()
        if t is not None and t.id == near.id:
            fails.append("B6: 临期票被 acquire 返回（ttl=%.1f）" % t.ttl())
            break
    if near.id not in list_ticket_ids(tmp_dir):
        fails.append("B6: 临期票文件应仍存在（由 minter 负责删除）")
    valid_ids = {t.id for t in [load_ticket(i, tmp_dir) for i in list_ticket_ids(tmp_dir)]
                 if t is not None and t.is_fresh()}
    if near.id in valid_ids:
        fails.append("B6: count_valid_tickets 口径把临期票算作有效")
    if count_valid_tickets(pool_dir=tmp_dir) != len(valid_ids):
        fails.append("B6: count_valid_tickets 与实际有效票数不一致")
    purged = purge_expired(pool_dir=tmp_dir)
    if purged < 1:
        fails.append("B6: purge_expired 未删除临期票（返回 %d）" % purged)
    if os.path.exists(os.path.join(tmp_dir, near.id + ".json")):
        fails.append("B6: purge_expired 后临期票文件仍存在")
    pool2.stop()

    # ---- B7：COOKIE_MODE ----
    t7 = make_fake_ticket(index=0, ttl_seconds=7200.0, now=now)
    minimal = t7.cookies_to_send("minimal")
    full = t7.cookies_to_send("full")
    if set(minimal.keys()) != {"shld_bt_ck", "dssid2"}:
        fails.append("B7: minimal 应为 shld_bt_ck+dssid2，实际 %s" % sorted(minimal.keys()))
    if len(full) <= 2:
        fails.append("B7: full 应包含票面全部 cookie，实际 %d 个" % len(full))
    hdr = build_cookie_header(t7, "minimal")
    if hdr.count(";") != 1 or "shld_bt_ck=" not in hdr or "dssid2=" not in hdr:
        fails.append("B7: build_cookie_header 结果异常: %s" % hdr[:80])
    if "shld_bt_ck" in minimal and minimal["shld_bt_ck"] != full["shld_bt_ck"]:
        fails.append("B7: minimal/full 的 shld_bt_ck 值不一致")

    # ---- 坏文件容错：半截 JSON 静默跳过并计数，不崩 ----
    bad_path = os.path.join(tmp_dir, "CORRUPT_DET.json")
    with open(bad_path, "w", encoding="utf-8") as f:
        f.write('{"id": "CORRUPT_DET", "cook')
    pool3 = CookiePool(pool_dir=tmp_dir, scan_interval=0.2, auto_start=True)
    pool3.refresh(force=True)
    corrupt_after, corrupt_ids = corrupt_read_stats()
    if corrupt_after <= corrupt_before:
        fails.append("坏文件未被计数（corrupt_reads 未增加：%d -> %d）" % (corrupt_before, corrupt_after))
    if "CORRUPT_DET" not in corrupt_ids:
        fails.append("坏文件 id 未被记录，实际记录尾部=%s" % (corrupt_ids[-5:],))
    for _ in range(50):
        t = pool3.acquire()
        if t is None:
            break
        if t.id == "CORRUPT_DET":
            fails.append("坏文件 CORRUPT_DET 进入了内存缓存并被 acquire 返回")
            break
    if load_ticket("CORRUPT_DET", tmp_dir) is not None:
        fails.append("load_ticket 对半截 JSON 应返回 None")
    pool3.stop()
    try:
        os.unlink(bad_path)
    except OSError:
        pass

    # ---- 心跳：write / read / age / pool_status_reason ----
    hb_file = os.path.join(tmp_dir, "minter.heartbeat")
    if heartbeat_age(heartbeat_file=hb_file) is not None:
        fails.append("心跳文件不存在时 heartbeat_age 应返回 None")
    if read_heartbeat(hb_file) is not None:
        fails.append("心跳文件不存在时 read_heartbeat 应返回 None")
    _hb_saved = globals()["HEARTBEAT_FILE_ABS"]
    try:
        globals()["HEARTBEAT_FILE_ABS"] = hb_file
        save_ticket(make_fake_ticket(index=3, ttl_seconds=7200.0), tmp_dir)
        pool4 = CookiePool(pool_dir=tmp_dir, scan_interval=0.2, auto_start=True)
        if pool4.pool_status_reason() != "minter_lost":
            fails.append("无心跳时 pool_status_reason 应为 minter_lost，实际 %s"
                         % pool4.pool_status_reason())
        write_heartbeat(hb_file, pid=os.getpid(), active=1, minted_total=1)
        hb = read_heartbeat(hb_file)
        if not hb or "ts" not in hb:
            fails.append("write_heartbeat 后 read_heartbeat 未拿到 ts 字段: %r" % (hb,))
        if hb and hb.get("pid") != os.getpid():
            fails.append("心跳附加字段未原样保留: %r" % (hb,))
        age = heartbeat_age(heartbeat_file=hb_file)
        if age is None or age > 5.0:
            fails.append("刚写的心跳 age 异常: %r" % (age,))
        if pool4.pool_status_reason() not in ("ok", "pool_low", "pool_empty"):
            fails.append("有心跳后不应再报 minter_lost，实际 %s" % pool4.pool_status_reason())
        if not pool4.stats()["minter_alive"]:
            fails.append("stats()['minter_alive'] 应为 True")

        # ---- wait_for_ticket：空池超时返回 None，且不忙等 ----
        empty_dir = os.path.join(tmp_dir, "_empty_sub")
        os.makedirs(empty_dir, exist_ok=True)
        pool5 = CookiePool(pool_dir=empty_dir, scan_interval=0.2, auto_start=True)
        t0 = time.perf_counter()
        r = pool5.wait_for_ticket(timeout=0.6)
        cost = time.perf_counter() - t0
        if r is not None:
            fails.append("空池 wait_for_ticket 应返回 None")
        if cost < 0.5 or cost > 3.0:
            fails.append("wait_for_ticket 超时时长异常: %.3fs（期望 ~0.6s）" % cost)
        if pool5.pool_status_reason() != "pool_empty":
            fails.append("心跳正常但池空时应报 pool_empty，实际 %s" % pool5.pool_status_reason())
        # 后台线程写入后应能被 wait_for_ticket 唤醒拿到
        def _late_writer() -> None:
            time.sleep(0.3)
            save_ticket(make_fake_ticket(index=5, ttl_seconds=7200.0), empty_dir)
        th = threading.Thread(target=_late_writer, name="st-late-writer")
        th.start()
        t0 = time.perf_counter()
        r2 = pool5.wait_for_ticket(timeout=3.0)
        wake_cost = time.perf_counter() - t0
        th.join(timeout=5)
        if r2 is None:
            fails.append("后台写入新票后 wait_for_ticket 未能拿到票")
        elif wake_cost > 2.0:
            fails.append("wait_for_ticket 唤醒过慢: %.3fs" % wake_cost)
        pool5.stop()
        pool4.stop()
    finally:
        globals()["HEARTBEAT_FILE_ABS"] = _hb_saved

    # ---- round-robin 确定性：N 张票连续 acquire 2N 次，每张恰好 2 次 ----
    rr_dir = os.path.join(tmp_dir, "_rr_sub")
    os.makedirs(rr_dir, exist_ok=True)
    n_rr = 5
    rr_ids = []
    for i in range(n_rr):
        t = make_fake_ticket(index=i, ttl_seconds=7200.0)
        save_ticket(t, rr_dir)
        rr_ids.append(t.id)
    pool6 = CookiePool(pool_dir=rr_dir, scan_interval=0.2, auto_start=True)
    pool6.refresh(force=True)
    seq = [pool6.acquire() for _ in range(n_rr * 2)]
    if any(x is None for x in seq):
        fails.append("round-robin: %d 张票却 acquire 到 None" % n_rr)
    else:
        cnt = Counter(x.id for x in seq)
        if set(cnt.keys()) != set(rr_ids):
            fails.append("round-robin: 覆盖不全 %s vs %s" % (sorted(cnt), sorted(rr_ids)))
        if sorted(cnt.values()) != [2] * n_rr:
            fails.append("round-robin: 分布不均 %s" % dict(cnt))
        if len({seq[i].id for i in range(n_rr)}) != n_rr:
            fails.append("round-robin: 前 %d 次出现重复票" % n_rr)
    # 过滤参数
    only_cn = [pool6.acquire(storefront="CN") for _ in range(8)]
    if any(t is not None and t.storefront != "CN" for t in only_cn):
        fails.append("acquire(storefront='CN') 返回了非 CN 票")
    only_s = [pool6.acquire(ua_class="s") for _ in range(8)]
    if any(t is not None and t.ua_class != "s" for t in only_s):
        fails.append("acquire(ua_class='s') 返回了非 s 票")
    if pool6.acquire(storefront="ZZ") is not None:
        fails.append("acquire(storefront='ZZ') 应返回 None")
    pool6.stop()

    return fails


def _cmd_selftest(duration: float = 6.0) -> int:
    """`selftest` 子命令：确定性校验（B1/B2/B5/B6/B7）+ 3.7 并发压测（50 线程）。"""
    tmp_dir = tempfile.mkdtemp(prefix="cookie_pool_selftest_")
    _log("[selftest] 临时池目录: %s" % tmp_dir)
    ok = True
    det_fails: List[str] = []
    res: dict = {}
    try:
        print("-" * 68)
        print("[selftest] 阶段 1/2：确定性校验（B1 字段 / B2 原子写 / B5 淘汰 / B6 临期 / B7 mode）")
        t0 = time.perf_counter()
        det_fails = _selftest_deterministic(tmp_dir)
        det_cost = time.perf_counter() - t0
        if det_fails:
            ok = False
            for m in det_fails:
                print("    FAIL: %s" % m)
        print("    -> %s（耗时 %.2fs）" % ("PASS" if not det_fails else "FAIL", det_cost))

        print("-" * 68)
        print("[selftest] 阶段 2/2：3.7 并发压测（50 线程 acquire/evict + 写入端 + 坏文件注入，%.0fs）"
              % duration)
        # 并发阶段用干净的子目录，避免受确定性阶段残留影响
        conc_dir = os.path.join(tmp_dir, "_conc")
        os.makedirs(conc_dir, exist_ok=True)
        res = _selftest_concurrency(conc_dir, duration=duration)
        c = res["counters"]
        total_ops = sum(c.values())
        acquired = c.get("hit", 0)
        missed = c.get("miss", 0)
        print("    线程数        : 50（4 writer + 1 corruptor + 1 purger + 44 reader + 1 pool 扫描线程）")
        print("    实际耗时      : %.2fs" % res["elapsed"])
        print("    挂死线程      : %s" % (res["hung"] or "无"))
        print("    操作计数      : %s" % json.dumps(c, ensure_ascii=False, sort_keys=True))
        print("    总操作/吞吐   : %d 次，%.0f 次/秒" % (total_ops, total_ops / max(1e-9, res["elapsed"])))
        print("    acquire 命中  : %d 次（未命中 %d 次，命中率 %.1f%%）"
              % (acquired, missed, 100.0 * res["hit_rate"]))
        print("    acquire 延迟  : avg=%.1fus  p99=%.1fus  max=%.1fus"
              % (res["lat_avg_us"], res["lat_p99_us"], res["lat_max_us"]))
        print("    轮转覆盖      : %d 张不同票被取到，最热票占比 %.2f%%"
              % (res["distinct_tickets"], 100.0 * res["top_ticket_share"]))
        print("    磁盘文件数    : %d（目录末尾快照）"
              % len([n for n in os.listdir(conc_dir) if n.endswith(".json")]))
        print("    坏文件        : 注入 %d 次，读到 %d 次，非注入源坏文件=%s"
              % (res["corrupt_injected"], res["corrupt_reads"], res["bad_corrupt_ids"] or "无"))
        print("    临时文件残留  : %s" % (res["leftover_tmp"] or "无"))
        print("    结束时池状态  : %s" % json.dumps(
            {k: v for k, v in res["final_stats"].items() if k != "pool_dir"},
            ensure_ascii=False, sort_keys=True, default=str))

        if res["hung"]:
            _st_fail("并发阶段有线程挂死: %s" % res["hung"])
        if res["bad_corrupt_ids"]:
            _st_fail("读到非注入源的半截 JSON: %s" % res["bad_corrupt_ids"][:5])
        if res["leftover_tmp"]:
            _st_fail("并发阶段残留临时文件: %s" % res["leftover_tmp"][:5])
        if res["corrupt_reads"] <= 0:
            _st_fail("并发阶段未触发任何坏文件读取（注入端可能没跑起来）")
        if c.get("evicted", 0) <= 0:
            _st_fail("并发阶段未发生任何 evict")
        elif c.get("evicted", 0) < 40:
            _st_fail("并发阶段 evict 样本过少（%d 次），B5 覆盖不足" % c.get("evicted", 0))
        if res["hit_rate"] < 0.50:
            _st_fail("并发阶段 acquire 命中率过低: %.1f%%（池内应长期有票可取）"
                     % (100.0 * res["hit_rate"]))
        if c.get("saved", 0) <= 0:
            _st_fail("并发阶段写入端未产出任何票")
        if acquired <= 0:
            _st_fail("并发阶段 acquire 一次都没命中")
        if res["distinct_tickets"] < 2:
            _st_fail("round-robin 失效：%d 张票里只取到 %d 张"
                     % (res["final_stats"].get("total", 0), res["distinct_tickets"]))
        if res["top_ticket_share"] > 0.30:
            _st_fail("取票过于集中：最热票占比 %.2f%%" % (100.0 * res["top_ticket_share"]))
        if res["lat_p99_us"] > 20000.0:
            _st_fail("acquire p99 延迟过高: %.1fus（取票路径不应有磁盘 IO）" % res["lat_p99_us"])

        with _SELFTEST_ERR_LOCK:
            errs = list(_SELFTEST_ERRORS)
        if errs:
            ok = False
            print("    并发阶段失败 %d 条（最多列 20 条）:" % len(errs))
            for m in errs[:20]:
                print("      FAIL: %s" % m)
        else:
            print("    -> PASS（无异常、无半截 JSON 泄漏到取票路径）")
    except Exception as e:
        import traceback
        ok = False
        print("    自测抛出未捕获异常: %r" % (e,))
        traceback.print_exc()
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        if os.path.exists(tmp_dir):
            _log("[selftest] 警告：临时目录未能清理 %s" % tmp_dir)

    print("=" * 68)
    if ok:
        _log("[selftest] PASS ✅  确定性校验 + 50 线程并发压测全部通过")
        return 0
    _log("[selftest] FAIL ❌  详见上方失败原因")
    return 1


_USAGE = """用法: python cookie_pool.py <子命令>

  selftest [秒]   跑确定性校验 + 50 线程并发自测（默认 6s，要求 >=5s）
  stats           打印当前 Cookie 池状态（票数 / storefront / ua_class / ttl / 心跳）
  fake <n>        造 n 张假票写入池目录，供下游联调取票/换票/淘汰链路
                  （假票 ck 是随机串，打真实接口必然 541）
"""


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = (argv[0] if argv else "stats").strip().lower()

    if cmd in ("selftest", "self-test", "test"):
        dur = 6.0
        if len(argv) > 1:
            try:
                dur = max(5.0, float(argv[1]))
            except ValueError:
                print("无效的时长参数: %s" % argv[1])
                print(_USAGE)
                return 2
        return _cmd_selftest(duration=dur)

    if cmd in ("stats", "stat", "status"):
        return _cmd_stats()

    if cmd in ("fake", "make-fake"):
        if len(argv) < 2:
            print("fake 需要一个数量参数，例如: python cookie_pool.py fake 5")
            print(_USAGE)
            return 2
        try:
            n = int(argv[1])
        except ValueError:
            print("无效的数量参数: %s" % argv[1])
            print(_USAGE)
            return 2
        if n <= 0:
            print("数量必须为正整数")
            return 2
        return _cmd_fake(n)

    if cmd in ("-h", "--help", "help"):
        print(_USAGE)
        return 0

    print("未知子命令: %s" % cmd)
    print(_USAGE)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))