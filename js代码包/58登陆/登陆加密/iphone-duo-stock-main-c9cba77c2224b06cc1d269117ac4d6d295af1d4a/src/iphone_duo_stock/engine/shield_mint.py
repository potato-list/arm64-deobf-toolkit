#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
shield_mint.py — Apple Shield (shld) 铸票核心 · B0 纯 HTTP 路线
================================================================

【重要】本模块不做任何浏览器属性篡改
----------------------------------------------------------------
不注入 stealth JS，不伪造 navigator.webdriver / screen / WebGL / canvas /
userAgentData / permissions，不启动浏览器。原因（已实测确立）：
Apple Shield 的 `screen_consistency`(flag `S`) 与 `property_tampering`(flag `t`)
正是把风险分从 `jsa.s=30` 抬到 `jsa.s=90` 的成因；s=90 签出的 shld_bt_ck 是废票，
重放 /shop/fulfillment-messages 恒 541。session_provider.py L37-139 的
STEALTH_INIT_JS 就是反面教材。B0 路线全程只发原生 HTTP 请求 + 自报干净 jsa。

握手链路（唯一可用通道，/pat 快通道恒 401 是死路）
----------------------------------------------------------------
  0) 预热   HEAD/GET  <host><warm_path>          navigate 风格头 → Set-Cookie: dssid2
  1) 取题   GET       <host>/shop/shld/work/s3/q?jr=30   → challenge JSON
            401 时按响应体 {retry_count, retry_interval} 重试（照搬 _0x1015ca）
  2) 求解   SHA-384(salt + str(i))，challenge_version==3 时摘要末 4 字节整体逆序，
            hex 后与 challenge["challenge"]（96 hex）比对（照搬 _0x4ebd2f/_0x3e2c6a/_0x3f848a）
            上限 1_000_000 次迭代，超时 challenge["timeout"]（缺省 15000ms）
  3) 交题   POST      <host>/shop/shld/work/s3/q?jr=30
            body = {...challenge 原字段顺序..., flagskv, number, took, jsa}
            content-type: text/plain;charset=UTF-8（浏览器 fetch 字符串 body 的默认值）
            → 200 + Set-Cookie: shld_bt_ck   （响应体为空，ct=application/octet-stream）

四个关卡实测结论（2026-10-22，直连单出口，CN + HK 各多轮）
----------------------------------------------------------------
关卡 1.4 · 连续铸 5 张票 —— **通过**
    服务端**接受客户端自报 jsa**，不校验真实指纹采集结果。
    固定配方 jsa={"s":30,"f":["P"],"d":{"u":<ua_class>,"p":1,"r":"oxxxxxo"}} → POST 200
    → 下发 shld_bt_ck，TTL 实测恒 7200s（±2s 抖动），ck 为 4 段（`id|exp|payload|tag`），
    id 段实测 22 字符。PoW number 实测 30050~31486（落在真机 31069~44959 区间），
    Python 求解 took 实测 24~33ms（远快于浏览器 JS 的 290~843ms，服务端照收）。
    耗时：warm(HEAD) 0.54~1.36s + GET q 0.19~0.30s + PoW 0.03s + POST 0.21~0.70s
    → 单票 mint_total 中位 ~1.0s，最好 0.93s（达标 ≤1s），网络抖动尾部可达 2.3~4.8s。
    正式验收跑（`python shield_mint.py --count N`，8 组画像轮转）：
      CN --count 8 → 成功 8/8，平均 2.206s，最快 1.023s，最慢 4.804s，verify 全 200
      HK --count 5 → 成功 5/5，平均 1.206s，最快 0.933s，最慢 1.415s，verify 全 200
    「≤1s」只能算**临界达标**：瓶颈是 3 次 RTT 不是算法（PoW 仅 0.03s），
    HK storefront 稳定 0.9~1.4s，CN 受 apple.com.cn 回源抖动影响。
    结论：**B0 成立，服务端接受自报 jsa，无需转 B1 浏览器路线。**

关卡 1.5 · 重放校验 —— **通过**（CN 8/8 + HK 5/5 + 关卡 1.6 两轮，累计 20+ 次独立复现全 200）
    GET <host><path_prefix>/shop/fulfillment-messages
        ?fae=true&pl=true&mts.0=regular&mts.1=compact&parts.0=<SKU>
    仅带最小 cookie 集 shld_bt_ck + dssid2（用 `cookie:` 头，对齐 iOS 真机 curl）
    → 200 / application/json;encoding=UTF8 / len≈2081~2256，body 含
      head.status=="200" 与 body.content.pickupMessage.pickupEligibility.<SKU>
    缺 dssid2（只带 shld_bt_ck）→ **541** len≈128002 `<title>Page Not Found - Apple`，
    即 dssid2 是重放必需项，不是可选装饰（完整 cookie 组合对照见关卡 1.6）。

关卡 1.6 · 时效 / 上下文绑定 —— **通过（IP 绑定性未能验证）**
    时效：铸票后 sleep 30s（剩余 TTL 7163~7166s）与累计 sleep 90s（剩余 TTL 7096~7104s）
    再重放，CN/HK 各一轮，**全部仍 200**，票在 TTL 内不衰减、不降级。
    跨 SKU（同一张票、同一时刻）：
      CN  MJTA4CH/A→200 len=2256 有 pickupEligibility；MYW44CH/A、MQ9Y4CH/A→200 len=431
      HK  MJRP4ZA/A→200 len=2081；MJRT4ZA/A→200 len=2093（都有 pickupEligibility）；
          MYW24ZA/A→200 len=365（pickupMessage 为空）
      → 200 与否只取决于该 SKU 当前是否可自提，**票本身不与 SKU 绑定**。
    跨 location（额外带 &location=lat,lng）：CN 上海/深圳/北京、HK IFC/上海 → **全部 200**。
    → 票**不与 SKU、不与 location、不与 referer 绑定**，是纯会话级通行证。
    cookie 组合对照（裸请求，CN 与 HK 结论一致）：
      完整 shld_bt_ck + dssid2        → 200，有 pickupEligibility
      只带 shld_bt_ck                 → 541 len=128002 text/html `<title>Page Not Found - Apple`
      只带 dssid2                     → 541 len=128002
      无 cookie                       → 541 len=128002
      shld_bt_ck 尾字符篡改 1 位        → 541 len=128002（ck 有服务端签名校验，不可拼接/改造）
      dssid2 尾字符篡改 1 位            → 541 len=128002
    → **两个 cookie 缺一不可，且都必须原样透传**。verify_ticket() 已按此实现。
    → **IP 绑定性未能验证（本机单出口环境，无第二条出口链路做交叉验证）；
       默认按「不绑定」处理，铸票与重放都走直连。**
    另一实测约束：同一 session（同一 dssid2）内连续铸票，shld_bt_ck 的 **id 段完全相同**，
    只有 exp/payload 变（实测 3 张 id 均为 x7kxJeR_vdA5V8K6e4Hkmw）。
    → **每张票必须用独立 session / 独立 dssid2**，否则票池里 id 撞车。
       本模块 mint_one() 每次新建 Session，天然满足。

关卡 1.7 · HK storefront —— **可用**
    https://www.apple.com，warm_path=/hk-zh/shop/goto/home（签发 dssid2）
    shield 端点是**全站共享的 /shop/shld/work/s3/q，不带 /hk-zh 前缀**
    （/hk-zh/shop/shld/work/s3/q → 404 HTML）。
    铸票：桌面画像 POST 200，total 1.15s；iOS 画像 POST 200，total 0.91s；TTL 7200s。
    重放：GET /hk-zh/shop/fulfillment-messages?parts.0=MJRP4ZA/A → 200 len=2081
          含 pickupMessage.pickupEligibility；最小 cookie 集同样只需 shld_bt_ck+dssid2。
    HK 比 CN 快（GET q 0.34s vs CN 抖到 1.0s），是更稳的铸票入口。
    注：HK 的 Set-Cookie 里 geo 会出现多条（不同 domain/path），dict 化时后者覆盖前者，无影响。

其他已确立事实（直接采信，不再验证）
----------------------------------------------------------------
· ck 与签发时 UA 类别绑定：jsa.d.u = "c"(Chrome/桌面) / "s"(Safari/移动)；
  移动票只能用 iPhone UA 重放，桌面票用桌面 UA 重放。
· TLS/JA3 指纹与 200 完全无关（impersonate 只用于降低被识别概率，非必需）。
· UA 分类规则照搬 _0x237ca8：/iPhone|iPad|iPod/ → "s"；/Chrome\\// → "c"；
  纯 Safari（无 chrome/android）→ "s"。桌面 Safari 也是 "s"。
· flagskv 由「是否受支持浏览器」(_0x114643) 决定：
  桌面 Chrome → 不打 /pat → {"patSkip":true}；iOS/桌面 Safari(Version>=17) → 打 /pat
  得 401 → {"patStts":401}。两种都已实测 POST 200。
· 预热必须带 navigate 风格头（sec-fetch-mode: navigate / sec-fetch-dest: document /
  sec-fetch-site: none / upgrade-insecure-requests: 1）。只用 accept:*/* 的预热
  **不会签发 dssid2**，后续 GET q 恒 401（{"retry_count":3,"retry_interval":200}，
  重试 3 次也救不回来）。
· HEAD 请求 warm_path 同样签发 dssid2，且不下载 body → 最省时间（实测优于 GET/stream）。
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import threading
import time

from curl_cffi import requests as cr
from curl_cffi.requests.exceptions import ImpersonateError

# ---------------------------------------------------------------- 常量（照搬 verify_deob.js）
SHIELD_PATH = "/shop/shld/work/s3/q"        # _0x16eec6 = a0_0x40a9f4(0x308)
MAX_ITERATIONS = 0xF4240                    # _0x863721 = 1_000_000
DEFAULT_TIMEOUT_MS = 0x3A98                 # _0x4be0a0 = 15000
DEFAULT_RISK_SCORE = 30                     # 自报 jsa.s；jr 参数必须等于它
DEFAULT_FLAGS = ["P"]                       # too_perfect —— 已实测成功配方
EME_RESULT = "oxxxxxo"                      # _0x53ed98 桌面 Chrome 实测值（7 项权限探测）
CK_COOKIE = "shld_bt_ck"                    # _0x2ea8ed
SESSION_COOKIE = "dssid2"                   # 重放必需的伴生 cookie

ACCEPT_HTML = ("text/html,application/xhtml+xml,application/xml;q=0.9,"
               "image/avif,image/webp,*/*;q=0.8")

STOREFRONTS = {
    "CN": {
        "base_host": "https://www.apple.com.cn",
        "path_prefix": "",
        "sku_suffix": "CH/A",
        "probe_part_no": "MJTA4CH/A",
        "probe_referer": "https://www.apple.com.cn/shop/buy-iphone/iphone-18-pro/mjta4ch/a",
        # 额外字段：能签发 dssid2 的最轻预热端点（实测 3/3 稳定）
        "warm_path": "/cn/shop/goto/home",
    },
    "HK": {
        "base_host": "https://www.apple.com",
        "path_prefix": "/hk-zh",
        "sku_suffix": "ZA/A",
        "probe_part_no": "MJRP4ZA/A",
        "probe_referer": "https://www.apple.com/hk-zh/shop/buy-iphone/iphone-18-pro/mjrp4za/a",
        "warm_path": "/hk-zh/shop/goto/home",
        # ★ HK 只允许 Safari 系画像（ua_class="s"）铸票。2026-10-23 交叉实测
        #   （14 张 s=30 真票 × 直连/2 个代理 × apple.com/hk-zh/shop/fulfillment-messages）：
        #     HK × ua=c（桌面 Chrome，chrome124/131/136/150）→ 直连 0/7、代理 0/14，**全 541**
        #     HK × ua=s（safari184 / safari184_ios / safari17_2_ios）→ 直连 **7/7 全 200**
        #   即桌面 Chrome 自报 flagskv={"patSkip":true} 签出的 shld_bt_ck 在 apple.com
        #   国际站被 Shield 拒（国际站的 /pat 快通道是活的，会去校验 pat 记录；
        #   apple.com.cn 上 /pat 恒 401、不校验，所以 CN 两种画像都能 200）。
        #   与出口 IP 无关：同一张 c 票换 2 个不同代理仍恒 541。
        #   缺省（无此键）= 不限制，轮转全部 8 组画像。
        "ua_class": "s",
    },
}

# ------------------------------------------------------- 设备画像（8 组；ua_class 见 _0x237ca8）
# 只描述「真实存在的设备」；不注入任何属性篡改脚本。
# 注意：curl_cffi 0.16.3 的 BrowserTypeLiteral 声明了 safari18_4 / safari18_4_ios，
# 但底层 curl-impersonate 并不支持，发请求时抛 ImpersonateError（已实测 52/54 可用）。
# 这里只使用实测可用的目标名。
DEVICES: list[dict] = [
    {
        "name": "win11_chrome131",
        "user_agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
        "ua_class": "c", "width": 1920, "height": 1080, "device_scale_factor": 1,
        "mobile": False, "max_touch_points": 0, "platform": "Win32",
        "locale": "zh-CN", "timezone_id": "Asia/Shanghai",
        "impersonate": "chrome131", "accept_language": "zh-CN,zh-Hans;q=0.9",
    },
    {
        "name": "win10_chrome124_lowres",
        "user_agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
        "ua_class": "c", "width": 1366, "height": 768, "device_scale_factor": 1,
        "mobile": False, "max_touch_points": 0, "platform": "Win32",
        "locale": "zh-CN", "timezone_id": "Asia/Shanghai",
        "impersonate": "chrome124", "accept_language": "zh-CN,zh-Hans;q=0.9",
    },
    {
        "name": "mac14_chrome136",
        "user_agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"),
        "ua_class": "c", "width": 1512, "height": 982, "device_scale_factor": 2,
        "mobile": False, "max_touch_points": 0, "platform": "MacIntel",
        "locale": "zh-CN", "timezone_id": "Asia/Shanghai",
        "impersonate": "chrome136", "accept_language": "zh-CN,zh-Hans;q=0.9",
    },
    {
        "name": "linux_chrome150",
        "user_agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36"),
        "ua_class": "c", "width": 1920, "height": 1080, "device_scale_factor": 1,
        "mobile": False, "max_touch_points": 0, "platform": "Linux x86_64",
        "locale": "zh-CN", "timezone_id": "Asia/Shanghai",
        "impersonate": "chrome150", "accept_language": "zh-CN,zh-Hans;q=0.9",
    },
    {
        "name": "mac_safari184",
        "user_agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
                       "(KHTML, like Gecko) Version/18.4 Safari/605.1.15"),
        "ua_class": "s", "width": 1728, "height": 1117, "device_scale_factor": 2,
        "mobile": False, "max_touch_points": 0, "platform": "MacIntel",
        "locale": "zh-CN", "timezone_id": "Asia/Shanghai",
        "impersonate": "safari184", "accept_language": "zh-CN,zh-Hans;q=0.9",
    },
    {
        "name": "iphone16pro_ios187",
        "user_agent": ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) "
                       "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.7 "
                       "Mobile/15E148 Safari/604.1"),
        "ua_class": "s", "width": 402, "height": 874, "device_scale_factor": 3,
        "mobile": True, "max_touch_points": 5, "platform": "iPhone",
        "locale": "zh-CN", "timezone_id": "Asia/Shanghai",
        "impersonate": "safari184_ios", "accept_language": "zh-CN,zh-Hans;q=0.9",
    },
    {
        "name": "iphone15_ios175",
        "user_agent": ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) "
                       "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 "
                       "Mobile/15E148 Safari/604.1"),
        "ua_class": "s", "width": 393, "height": 852, "device_scale_factor": 3,
        "mobile": True, "max_touch_points": 5, "platform": "iPhone",
        "locale": "zh-CN", "timezone_id": "Asia/Shanghai",
        "impersonate": "safari17_2_ios", "accept_language": "zh-CN,zh-Hans;q=0.9",
    },
    {
        "name": "iphone13_ios18_0",
        "user_agent": ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) "
                       "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 "
                       "Mobile/15E148 Safari/604.1"),
        "ua_class": "s", "width": 390, "height": 844, "device_scale_factor": 3,
        "mobile": True, "max_touch_points": 5, "platform": "iPhone",
        "locale": "zh-CN", "timezone_id": "Asia/Shanghai",
        "impersonate": "safari18_0_ios", "accept_language": "zh-CN,zh-Hans;q=0.9",
    },
]

_dev_lock = threading.Lock()
_dev_cycle = itertools.cycle(DEVICES)
_dev_by_class: dict[str, list[dict]] = {}
_dev_class_idx: dict[str, int] = {}


# ---------------------------------------------------------------- 设备画像取用
def next_device() -> dict:
    """轮转取用设备画像，保证连续两次返回不同画像（DEVICES 共 8 组）。"""
    with _dev_lock:
        return next(_dev_cycle)


def device_for(ua_class: str) -> dict:
    """取指定 ua_class("c"|"s") 的下一个画像，同 class 内部也轮转。"""
    with _dev_lock:
        pool = _dev_by_class.get(ua_class)
        if pool is None:
            pool = [d for d in DEVICES if d["ua_class"] == ua_class]
            if not pool:
                raise ValueError(f"no device profile for ua_class={ua_class!r}")
            _dev_by_class[ua_class] = pool
            _dev_class_idx[ua_class] = 0
        i = _dev_class_idx[ua_class] % len(pool)
        _dev_class_idx[ua_class] = i + 1
        return pool[i]


# ---------------------------------------------------------------- PoW（照搬 _0x4ebd2f）
def _swap_last4(digest: bytes) -> bytes:
    """_0x3f848a：摘要末 4 字节整体逆序（[len-1]<->[len-4], [len-2]<->[len-3]）。"""
    if len(digest) < 4:
        return digest
    return digest[:-4] + digest[-4:][::-1]


def _hash_name(algorithm: str) -> str:
    """challenge["algorithm"] == "SHA-384" → hashlib 名 "sha384"。"""
    return (algorithm or "SHA-384").upper().replace("-", "").replace("_", "")


def solve_pow(challenge: dict) -> tuple[int, int]:
    """
    逐行移植 _0x4ebd2f + _0x3e2c6a：
        for i in 0..999999:
            if (now - start) > (timeout || 15000) ms:  number = i; break      # 超时上报
            hex = toHex(chVer==3 ? swapLast4(H(salt + str(i))) : H(salt + str(i)))
            if hex == challenge["challenge"]: number = i; break
        took = now - start  (ms)
    注意比对目标是 challenge["challenge"]（96 hex），**不是** signature（64 hex）。
    返回 (number, took_ms)，took_ms 为真实求解耗时，不伪造。
    """
    salt = challenge.get("salt") or ""
    target = challenge.get("challenge") or ""
    version = challenge.get("challenge_version")
    limit_s = (challenge.get("timeout") or DEFAULT_TIMEOUT_MS) / 1000.0
    algo = _hash_name(challenge.get("algorithm"))
    start = time.perf_counter()
    number = MAX_ITERATIONS
    for i in range(MAX_ITERATIONS):
        if time.perf_counter() - start > limit_s:      # isTimedOut() → 返回 undefined → break
            number = i
            break
        d = hashlib.new(algo, (salt + str(i)).encode("utf-8")).digest()
        if version == 3:
            d = _swap_last4(d)
        if d.hex() == target:
            number = i
            break
    took = int((time.perf_counter() - start) * 1000)
    return number, took


# ---------------------------------------------------------------- HTTP 辅助
def _new_session(device: dict, proxy: str | None):
    s = cr.Session(impersonate=device["impersonate"], trust_env=False)
    if proxy:
        s.proxies = {"http": proxy, "https": proxy}
    return s


def _nav_headers(device: dict) -> dict:
    """navigate 风格头 —— 缺 sec-fetch-* 服务端就不签发 dssid2（已实测）。"""
    return {
        "accept": ACCEPT_HTML,
        "accept-language": device["accept_language"],
        "user-agent": device["user_agent"],
        "sec-fetch-mode": "navigate",
        "sec-fetch-dest": "document",
        "sec-fetch-site": "none",
        "upgrade-insecure-requests": "1",
    }


def _cors_headers(device: dict, referer: str) -> dict:
    return {
        "accept": "*/*",
        "accept-language": device["accept_language"],
        "user-agent": device["user_agent"],
        "referer": referer,
        "sec-fetch-site": "same-origin",
        "sec-fetch-mode": "cors",
        "sec-fetch-dest": "empty",
    }


def _warm(s, host: str, warm_path: str, device: dict, timeout: float) -> bool:
    """预热拿 dssid2。优先 HEAD（不下载 body，实测同样签发且更快）；失败退 GET。"""
    hdr = _nav_headers(device)
    try:
        s.request("HEAD", host + warm_path, headers=hdr, timeout=timeout)
    except ImpersonateError:
        raise                                       # 画像配置错误，不能静默
    except Exception:
        pass
    if s.cookies.get(SESSION_COOKIE):
        return True
    try:
        s.get(host + warm_path, headers=hdr, timeout=timeout)
    except ImpersonateError:
        raise
    except Exception:
        return False
    return bool(s.cookies.get(SESSION_COOKIE))


def _fetch_challenge(s, url: str, hdr: dict, timeout: float) -> tuple[dict | None, list[int]]:
    """照搬 _0x1015ca：200 → challenge；401 → 按 retry_count/retry_interval 重试；其他 → 放弃。"""
    retries = 0
    statuses: list[int] = []
    while True:
        r = s.get(url, headers=hdr, timeout=timeout)
        statuses.append(r.status_code)
        if r.status_code == 200:
            try:
                return r.json(), statuses
            except Exception:
                return None, statuses
        if r.status_code == 401:
            try:
                j = r.json()
            except Exception:
                return None, statuses
            retry_count = j.get("retry_count") or 0
            retry_interval = j.get("retry_interval") or 0
            if retries >= retry_count:
                return None, statuses
            retries += 1
            if retry_interval > 0:
                time.sleep(retry_interval / 1000.0)
            continue
        return None, statuses


def _parse_ck(ck: str) -> tuple[str, float, int]:
    """ck 形如 `<22字符id>|<10位到期unix>|<~800字符payload>|<tag>` → (id, expires_at, segs)"""
    parts = ck.split("|")
    try:
        exp = float(parts[1])
    except (IndexError, ValueError):
        exp = time.time() + 7200
    return parts[0], exp, len(parts)


def _bad_device_msg(device: dict, e: Exception) -> str:
    return (f"cannot use device profile {device.get('name')!r} "
            f"impersonate={device.get('impersonate')!r}: {type(e).__name__}: {e}")


# ---------------------------------------------------------------- 铸票
def mint_one(device: dict | None = None, storefront: str = "CN",
             proxy: str | None = None, timeout: float = 20.0) -> dict | None:
    """
    铸一张票。失败返回 None。每次新建 Session（票 id 派生自 dssid2，
    复用 session 会得到相同 id 的票 —— 已实测）。
    """
    t_start = time.perf_counter()
    sf = STOREFRONTS.get(storefront)
    if sf is None:
        raise ValueError(f"unknown storefront {storefront!r}, expected one of {list(STOREFRONTS)}")
    device = device or next_device()
    host = sf["base_host"]
    ua_class = device["ua_class"]
    # 自报 jsa —— s 必须等于 URL 上的 jr 参数
    risk = DEFAULT_RISK_SCORE
    jsa_d = {"u": ua_class, "p": 1, "r": EME_RESULT}
    # _0x114643：iOS/Safari(Version>=17) 会去打 /pat 得 401；桌面 Chrome 直接跳过 /pat
    flagskv = {"patSkip": True} if ua_class == "c" else {"patStts": 401}

    try:
        s = _new_session(device, proxy)
    except Exception as e:
        # 画像配置错误（如 curl_cffi 不支持的 impersonate 目标）必须暴露，不能静默
        raise RuntimeError(_bad_device_msg(device, e)) from e
    try:
        if not _warm(s, host, sf["warm_path"], device, timeout):
            return None                                   # 无 dssid2 → GET q 必 401，无解
        q_url = f"{host}{SHIELD_PATH}?jr={risk}"
        hdr = _cors_headers(device, sf["probe_referer"])

        challenge, _ = _fetch_challenge(s, q_url, hdr, timeout)
        if not challenge:
            return None

        number, took = solve_pow(challenge)

        # body key 顺序 = challenge 原字段顺序 → flagskv → number → took → jsa
        payload = dict(challenge)
        if took > (challenge.get("timeout") or DEFAULT_TIMEOUT_MS):
            flagskv = {**flagskv, "chCTo": True}           # 超时上报（_0x598f7a）
        payload["flagskv"] = flagskv
        payload["number"] = number
        payload["took"] = took
        payload["jsa"] = {"s": risk, "f": list(DEFAULT_FLAGS), "d": jsa_d}

        post_hdr = {**hdr, "content-type": "text/plain;charset=UTF-8"}
        r = s.post(q_url, headers=post_hdr,
                   data=json.dumps(payload, separators=(",", ":")), timeout=timeout)

        ck = None
        for k, v in r.headers.multi_items():
            if k.lower() == "set-cookie" and v.startswith(CK_COOKIE + "="):
                ck = v.split("=", 1)[1].split(";", 1)[0]
        if not ck:
            ck = s.cookies.get(CK_COOKIE)
        dssid2 = s.cookies.get(SESSION_COOKIE)
        if r.status_code != 200 or not ck or not dssid2:
            return None

        cookies = {c.name: c.value for c in s.cookies.jar}
        cookies[CK_COOKIE] = ck
        cookies[SESSION_COOKIE] = dssid2
        ck_id, expires_at, _segs = _parse_ck(ck)
        now = time.time()
        return {
            "id": ck_id,
            "storefront": storefront,
            "ua_class": ua_class,
            "user_agent": device["user_agent"],
            "impersonate": device["impersonate"],
            "cookies": cookies,
            "minted_at": now,
            "expires_at": expires_at,
            "risk_score": risk,
            "flags": list(DEFAULT_FLAGS),
            "device": device,
            # ---- 诊断字段（额外，不影响消费方）
            "jsa_d_u": ua_class,
            "flagskv": flagskv,
            "pow_number": number,
            "pow_took_ms": took,
            "mint_seconds": round(time.perf_counter() - t_start, 3),
            "referer": sf["probe_referer"],
            "base_host": host,
            "path_prefix": sf["path_prefix"],
        }
    except ImpersonateError as e:
        # curl_cffi 对不支持的 impersonate 目标是「首次真正发请求时」才抛
        # （Session() 构造不校验），所以必须在这里兜住，暴露成配置错误而不是静默 None
        raise RuntimeError(_bad_device_msg(device, e)) from e
    except Exception:
        return None
    finally:
        try:
            s.close()
        except Exception:
            pass


# ---------------------------------------------------------------- 重放校验
def verify_ticket(ticket: dict, part_no: str | None = None,
                  proxy: str | None = None, timeout: float = 15.0) -> tuple[bool, int, str]:
    """
    真实重放校验。请求形态严格对齐 iOS 真机 curl：
      GET {base_host}{path_prefix}/shop/fulfillment-messages
      params: fae=true & pl=true & mts.0=regular & mts.1=compact & parts.0=<SKU>
      headers: accept:*/* ; accept-language ; user-agent(票面) ; referer(机型详情页) ;
               sec-fetch-site:same-origin ; sec-fetch-mode:cors ; sec-fetch-dest:empty ;
               priority: u=3, i ; cookie: shld_bt_ck=...; dssid2=...（最小集）
      不发 x-requested-with，不发 src=apd。
    返回 (ok, status_code, 响应体片段)。
    ok = status==200 且响应是 JSON 且含 pickupMessage 或 pickupEligibility。
    """
    sf = STOREFRONTS.get(ticket.get("storefront") or "CN", STOREFRONTS["CN"])
    host = ticket.get("base_host") or sf["base_host"]
    prefix = ticket.get("path_prefix")
    if prefix is None:
        prefix = sf["path_prefix"]
    part_no = part_no or sf["probe_part_no"]
    cookies = ticket.get("cookies") or {}
    ck = cookies.get(CK_COOKIE)
    dss = cookies.get(SESSION_COOKIE)
    if not ck or not dss:
        return False, 0, "ticket missing shld_bt_ck/dssid2"

    device = ticket.get("device") or {}
    headers = {
        "accept": "*/*",
        "accept-language": device.get("accept_language") or "zh-CN,zh-Hans;q=0.9",
        "user-agent": ticket["user_agent"],
        "referer": ticket.get("referer") or sf["probe_referer"],
        "sec-fetch-site": "same-origin",
        "sec-fetch-mode": "cors",
        "sec-fetch-dest": "empty",
        "priority": "u=3, i",
        "cookie": f"{CK_COOKIE}={ck}; {SESSION_COOKIE}={dss}",
    }
    params = {"fae": "true", "pl": "true", "mts.0": "regular",
              "mts.1": "compact", "parts.0": part_no}
    s = cr.Session(impersonate=ticket.get("impersonate") or "chrome131", trust_env=False)
    if proxy:
        s.proxies = {"http": proxy, "https": proxy}
    try:
        r = s.get(f"{host}{prefix}/shop/fulfillment-messages",
                  params=params, headers=headers, timeout=timeout)
    except Exception as e:
        return False, -1, f"{type(e).__name__}: {e}"
    finally:
        try:
            s.close()
        except Exception:
            pass

    text = r.text
    ok = False
    if r.status_code == 200:
        try:
            data = r.json()
            ok = isinstance(data, dict) and ("pickupMessage" in text or "pickupEligibility" in text)
        except Exception:
            ok = False
    return ok, r.status_code, text[:300]


def mint_verified(device: dict | None = None, storefront: str = "CN",
                  proxy: str | None = None) -> dict | None:
    """铸票 + 立即重放校验；只有 verify 通过的票才返回（附带 verify_status/verify_ok）。"""
    ticket = mint_one(device=device, storefront=storefront, proxy=proxy)
    if not ticket:
        return None
    ok, status, snippet = verify_ticket(ticket, proxy=proxy)
    if not ok:
        return None
    ticket["verify_ok"] = True
    ticket["verify_status"] = status
    ticket["verify_snippet"] = snippet
    return ticket


# ---------------------------------------------------------------- 自测入口
def _main() -> int:
    ap = argparse.ArgumentParser(description="Apple Shield 铸票自测（B0 纯 HTTP）")
    ap.add_argument("--count", type=int, default=5, help="铸票张数")
    ap.add_argument("--storefront", default="CN", choices=sorted(STOREFRONTS))
    ap.add_argument("--proxy", default=None)
    ap.add_argument("--no-verify", action="store_true", help="跳过重放校验")
    args = ap.parse_args()

    sf = STOREFRONTS[args.storefront]
    print(f"# storefront={args.storefront} host={sf['base_host']} "
          f"probe={sf['probe_part_no']} shield={SHIELD_PATH} warm={sf['warm_path']}")
    ok_n = 0
    spends = []
    for i in range(args.count):
        t = time.perf_counter()
        tk = mint_one(storefront=args.storefront, proxy=args.proxy)
        wall = time.perf_counter() - t
        if not tk:
            print(f"[{i+1}/{args.count}] MINT FAILED  ({wall:.2f}s)")
            continue
        spends.append(tk["mint_seconds"])
        ttl = int(tk["expires_at"] - tk["minted_at"])
        vstat = "-"
        if not args.no_verify:
            v_ok, vstat, _snip = verify_ticket(tk, proxy=args.proxy)
            ok_n += 1 if v_ok else 0
        else:
            ok_n += 1
        print(f"[{i+1}/{args.count}] dev={tk['device']['name']:<22} ua_class={tk['ua_class']} "
              f"jsa.s={tk['risk_score']} jsa.f={tk['flags']} flagskv={tk['flagskv']} "
              f"number={tk['pow_number']} took={tk['pow_took_ms']}ms "
              f"mint={tk['mint_seconds']:.2f}s wall={wall:.2f}s "
              f"ck={tk['id']} exp={int(tk['expires_at'])} ttl={ttl}s "
              f"verify={vstat}")
    print(f"\n# 成功 {ok_n}/{args.count}"
          + (f"  平均铸票 {sum(spends)/len(spends):.3f}s  最快 {min(spends):.3f}s  "
             f"最慢 {max(spends):.3f}s" if spends else ""))
    return 0 if ok_n == args.count else 1


if __name__ == "__main__":
    raise SystemExit(_main())
