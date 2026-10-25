#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""共享出口 IP 代理池（默认 juliangip，ip-pool-sdk 为兜底），供铸票进程与爬虫进程复用。

为什么必须走代理 —— 2026-10-23 封控归因实测
-------------------------------------------
本机直连出口 IP 会被 Apple Shield **频次封控**。低频时完全可用（直连铸票的 PoW
链路正常：``jsa.s=30`` / ``number=31254`` / ``took=28ms`` / ``ck ttl=7198s``；
直连重放首轮 82/82 全 200），但累计约 **180 个请求**后 11 张不同票**同时**全 541，
且**跨域**（apple.com.cn 与 apple.com/hk-zh 一起死）、**不自愈**（随后 492 请求
0 个 200）。封控时刻同一批票换 juliang 代理 → **22/24 = 91.7% 200**，铁证票无罪。

    出口                     铸票 risk   重放 fulfillment-messages
    本机直连（低频 <180 请求）  30         200   ← 配额内可用
    本机直连（超配额）         30         541   ← ck 正常，但 IP 被频次封控
    juliang 代理 A            30         200
    juliang 代理 B(≠A)         —          200   ← ★ 异 IP 重放同样通过

=> **代理池不是封控点，代理池是解药**；真正的封控点是「单一直连 IP 承压过高」。
   爬虫 CN 侧每轮 100+ 请求，必超配额 → CN 只能走代理。HK 每轮 ~10 请求看似可直连，
   但 2026-10-23 方案二的实测**推翻**了这一点：13.3 把 HK 任务粒度从 5 个（商圈）改成
   10 个（商圈,批）后，同一直连 IP 上的瞬时并发翻倍 → HK 541 密度/小时 **+178%**
   （超线性于轮次 +30%）、换票 3.1×、物理 200 率 91.3% → 88.5%，涉事票全是
   risk=30 + ua=s 的合规票 → 病灶在出口不在票。故 HK 的 ``no_proxy`` 已撤，
   **CN / HK 两侧都走代理池**（开关见 list_正式.region_uses_proxy()）。
=> ``shld_bt_ck`` **不与出口 IP 绑定**（异代理重放 200 已证实），所以铸票与爬虫
   各自独立取代理即可，不需要 ticket ↔ proxy 一对一绑定。这也意味着代理可以是
   短效秒拨 IP：票在代理消失后依然能用，只要爬虫换一个干净 IP 重放。

★★★ 出口 IP 的真实寿命只有 ~70 秒（2026-10-23 _exp_ttl.py 决定性实测）
--------------------------------------------------------------------
对同一批 10 个「刚通过深度校验」的 juliangip 秒拨 IP，按年龄逐轮各发 1 次真实黄金
请求（parts=20，响应 344KB，票池真票），得到一条**悬崖式**衰减曲线：

    IP 年龄    200 率         失败形态
    ≤45s      100% (10/10)   —
    72s        80% (8/10)    2 个开始 reset
    75s        10% (1/10)    9 个在 0.02~0.11s 内**零字节** reset
    98s         0% (0/10)    reset / conn_fail 全是瞬时
    250s       10% (1/10)    仅 1 个长命 IP 还活着

每 IP 首次死亡年龄高度集中：8/10 落在 **66~69s**。且失败全是 0.02~0.11s 的
**瞬时零字节**失败（不是传输中途断开）→ IP 是被服务商到期回收，不是带宽不够。

=> 由此推翻两个曾写进本文件的旧结论：
   ① 「大响应摊薄带宽导致半途 reset」——**错**。同一批 IP 在 45s 龄时打 parts=20
     （344KB）12/12 全 200（_exp_size.py），体积与 reset 完全无关；Apple 也确实
     不支持压缩（带 accept-encoding 仍返回 identity），但那不是失败原因。
   ② 「reset 是偶发带宽抖动，8s 后能恢复」——**错**。juliangip 的 IP 到期后**永不
     恢复**，短冷却只会让僵尸 IP 被反复选中、反复瞬时失败：e2e8 实测「带宽抖动=184」、
     单轮 200 率仅 42~46%、minter 长驻后铸票 0.01~0.11s 秒失败，全是同一个根因。
=> 正确做法（本文件已实现）：给每个 IP 记**出生时刻**（= 取数时刻，不是校验通过时刻，
   这样才把校验排队的 5~12s 也算进预算），年龄到 ``IP_TTL`` 就主动摘除；补拉改为按
   **新鲜 IP 缺口**持续小步涓流，使池里任何时刻都只有新鲜 IP（``available()`` 从此
   才真正等于「能用」）。

★★★ 但两家供应商的失效模型完全相反（_exp_ippool.py Q4 逐轮寿命曲线）
------------------------------------------------------------------
ip-pool-sdk 的隧道端口**没有**年龄悬崖：136s 龄仍能 200，且**死掉会复活**
（IP#01 58.217.206.93:15382 的 8 轮结果 = conn,200,200,conn,200,200,200,200）。
它的失败全是 0.06~0.14s 的 conn_fail，总体 200 率只有 37.5%，首次失败年龄
最小 0s / 中位 17s / 最大 48s —— 是**随机瞬死**，不是到期回收。

=> 所以 TTL 与「瞬时失败判死」都只对 juliangip 生效（``IP_TTL_APPLIES_TO``）；
   对 ip-pool 只短冷却保留、累计 ``INSTANT_FAIL_MAX`` 次才摘除，否则会把能复活的
   IP 全白扔掉。

★★★ 供应商选型：juliangip 明显更好，A/B 同口径实测（_exp_ippool2.py）
------------------------------------------------------------------
各取 40 个 IP、8 张真票、parts=20 黄金请求，Q5 深校验（16 并发）+ Q6 60 个逻辑
请求（并发 16、每逻辑最多换 3 个 IP）：

    指标                          ip-pool       juliangip
    深校验第 1 次通过率            25.0% (10/40)  90.0% (36/40)
    深校验 3 次重试累计通过率       45.0% (18/40)  97.5% (39/40)
    Q6 逻辑成功率                  81.7% (49/60) 100.0% (60/60)
    Q6 单次物理命中率              40.5%          84.5%
    Q6 做 60 个逻辑请求花的物理数   121            71
    Q6 wall / 有效逻辑 rps         43.5s / 1.13   36.4s / 1.65

判据是「Q6 逻辑成功率 >= 95% 且 rps 不低于 juliangip 基线才可当主供应商」，ip-pool
两项都没达标 → **默认主供应商 = juliang**，ip-pool 只在主供应商取空/接口挂时兜底，
需要额外容量时可 ``PROXY_PROVIDER=both``。详细论证见配置区 ``PROXY_PROVIDER``。

并发上限（Task 13.2 实测，写死为 MAX_INFLIGHT_PER_IP 的依据）
----------------------------------------------------------
24 张真票下逐步加压：并发 64 → 128 请求 100% 200 / 0×541 / 0 换票；
并发 96 → 200 率跌到 64.8%、541 率 29.9%、换票 72 次、**票池被 evict 级联打光**。
根因是「每个出口承载的并发」过高（96/17 ≈ 5.6）。因此这里按 **≤2 并发/IP** 设闸，
36 个 IP × 2 = 72 槽位 ≥ 爬虫默认 64 并发，从结构上杜绝级联。
（注：2 这个值与带宽无关——_exp_size.py 的 A/B 对照里「并发 2」组失败率更高只是因为
  它跑在更晚、IP 更老的时刻；年龄才是唯一变量。保留 2 是因为 Task 13.2 的级联证据
  依然成立，而不是因为带宽。）

除已在 pyproject 声明的 ``ip-pool-sdk``（取数）外只用标准库；``common/.env`` 的解析也是
标准库手写的 20 行（项目没装 python-dotenv，且本模块要给铸票/爬虫两个进程复用）。
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Dict, List, Optional, Set, Tuple

try:
    import fcntl  # 跨进程节流锁（POSIX）
except ImportError:  # pragma: no cover - 非 POSIX 平台
    fcntl = None  # type: ignore[assignment]

# ---------------------------------------------------------------- 环境变量
def _env_str(name: str, default: str) -> str:
    v = os.getenv(name)
    return v if v not in (None, "") else default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _env_bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    if v is None or v == "":
        return default
    return v.strip().lower() in ("1", "true", "yes", "y", "on")


# ---------------------------------------------------------------- .env 载入
# 凭据统一放在 ``common/.env``（与 common/mysql.py 同一份）。项目**没有**装
# python-dotenv（common/mysql.py 那行 import 在当前 .venv 里就是 ModuleNotFoundError），
# 所以这里用标准库手写解析：只补 os.environ 里**尚不存在**的键
# → 显式导出的环境变量 / crawlerctl.sh 传的值优先级最高，便于按进程临时调参。
# 凭据统一放在项目根的 ``.env``（与 config.load_env_file 同一份）。
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
_ENV_FILE = os.path.join(_PROJECT_ROOT, ".env")


def _load_env_file(path: str = _ENV_FILE) -> int:
    """把 ``KEY=VALUE`` 文件里尚未设置的键灌进 os.environ，返回新增条数（文件缺失静默）。"""
    n = 0
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                k = k.strip()
                v = v.strip().strip("'\"")
                if k and k not in os.environ:
                    os.environ[k] = v
                    n += 1
    except OSError:
        pass
    return n


_load_env_file()


# ---------------------------------------------------------------- 配置
ENABLED = _env_bool("PROXY_POOL_ENABLED", True)      # 总开关：False 时 acquire() 恒返回 None

# ★★★ 出口 IP 供应商（2026-10-23 起默认 ip-pool-sdk，juliangip 降为兜底）
#
# 换掉 juliangip 的原因不是「质量」而是**补给速度追不上到期速度**：
#   · 它的 sign 与整条 query 绑定，单次只能取 2 个 IP（实测 num=18 / filter=1 一律 401），
#     补 36 个要 18 次 API 调用 + 18 次校验排队 ≈ 9s；
#   · 而出口 IP 的真实寿命只有 ~70s（见文件头 _exp_ttl.py 曲线）；
#   · 结果就是池里长期堆满已到期僵尸，available() 看着健康、派出去全瞬时 reset。
# ip-pool 单次返回 ~40 个、耗时 ~0.06s（juliangip 的 1/300），才撑得起
# 「按新鲜 IP 缺口高频重复取数」这套 TTL 主动淘汰机制。
#
# ★★ 2026-10-24 更新：巨量换成「不限提取」新接口 /unlimited/getips —— **单次 50 个、0.05s**，
#    上面这条「补给追不上到期」的理由已经**不成立**：juliang 重回主供应商，ip-pool 退回纯兜底。
#    历史论证保留（它是 IP_TTL / MAX_INFLIGHT_PER_IP / 涓流补拉 这些机制的实测依据，别删）。
#
# ★ 三个凭据（IP_POOL_TOKEN / IP_POOL_KEY / IP_POOL_URL，取自 common/.env）齐全才启用；
#   任一为空则自动退回 juliangip；juliangip 也失败就返回 []（acquire 得 None → 上层空等）。
# ★ 故意**不**读 common/.env 里的 ``PROXY_ENABLED=0``：那条开关的语义是「他们另一个爬虫
#   直连出网」，而本项目已实测本机直连累计 ~180 请求后必被 Shield 跨域频次封控且不自愈
#   （见文件头），照搬会把整条链路打死。本模块的总开关是 PROXY_POOL_ENABLED（默认 True）。
IP_POOL_TOKEN = _env_str("IP_POOL_TOKEN", "")
IP_POOL_KEY = _env_str("IP_POOL_KEY", "")
IP_POOL_URL = _env_str("IP_POOL_URL", "")
IP_POOL_TIMEOUT = _env_float("IP_POOL_TIMEOUT", 10.0)
IPPOOL_READY = bool(IP_POOL_TOKEN and IP_POOL_KEY and IP_POOL_URL)

# ★★★ 供应商选型：2026-10-23 ``_exp_ippool2.py`` 同口径 A/B 实测（各 40 个 IP、8 张真票、
#     parts=20 黄金请求、Q5 深校验 + Q6 60 个逻辑请求×并发16×每逻辑最多换 3 个 IP）
#
#     指标                          ip-pool      juliangip
#     深校验第 1 次通过率            25.0% (10/40) 90.0% (36/40)
#     深校验 3 次重试累计通过率       45.0% (18/40) 97.5% (39/40)
#     Q6 逻辑成功率                  81.7% (49/60) **100.0% (60/60)**
#     Q6 单次物理命中率              40.5%         **84.5%**
#     Q6 做 60 个逻辑请求花的物理数   121           **71**
#     Q6 wall / 有效逻辑 rps         43.5s / 1.13  **36.4s / 1.65**
#
# => 结论与用户预告一致（「我这个也是很快失效也是有获取质量本身不行的」）：ip-pool 的
#    「可以重复获取」确实成立（重试把 25% 拉到 45%、取数 0.01s 几乎免费），但**重复获取
#    补不回单次质量**——juliangip 同样能重复获取（20 次调用 0.4s 拿 40 个全新 IP，
#    surplus 9330），而且它单次就是 90%。混着用只会把池子平均质量拉低、白费请求。
# => 所以默认主供应商仍是 **juliang**，ip-pool 作为「主供应商取空/取数异常」时的兜底，
#    以及需要额外容量时的补充。想整体切过去只需 ``PROXY_PROVIDER=ippool``（或 ``both``）。
PROXY_PROVIDER = _env_str("PROXY_PROVIDER", "juliang").strip().lower()   # juliang|ippool|both

# ★★★ 主供应商：巨量 IP（2026-10-24 起用「不限提取」新接口 /unlimited/getips）
#
# ★ sign 与「整条 query 字符串」绑定：改**任何**一个参数都 401「签名校验失败」，
#   所以下面这条 URL 必须**整串原样**使用（不能再像旧接口那样 ``format(num=...)``）。
#   2026-10-24 再变更：result_type=json + split=2 + **去掉 auth_info**（sign 同步换新）。
#     实测：整串原样 -> code=200，data.proxy_list 回 50 个 "ip:port"（无内联账密）；
#           改 num=3（其余同）-> code=401 签名校验失败（sign 绑整条 query，num 也动不得）。
#   （旧的 /company/dynamic/getips?num={num}、result_type=text+auth_info=1 那条均已失效。）
#
# ★ 新接口三点差异（解析改造全在 :func:`_parse_juliang_body`）：
#   ① 单次固定 50 个（URL 里的 num=50 改不了）→ 补池一次调用就够，不再需要并发多签；
#   ② result_type=json：正文 ``{"code":200,"data":{"proxy_list":["ip:port",...],"surplus_quantity":0}}``，
#      错误体同结构（code=401/500）→ 解析器先探 JSON（含 code/msg）再兜底按文本行解析；
#   ③ 去掉 auth_info 后 proxy_list 只回 ``ip:port``（无内联账密）。auto_white=1 白名单与账号
#      密码认证**实测都 200**，但白名单绑本机出口 IP（出口一变全废）→ 用 JULIANG_PROXY_USER/PASS
#      给巨量 IP 补登记固定账密（更稳），登记只发生在 :func:`_fetch_juliang` 生产路径。
#      ★ 池内 raw 主键一律归一成 ``ip:port``，账密单独记在 ``_PROXY_AUTH``：raw 会进日志、
#        冷却记录、minter verbose 输出、心跳与落库产物，密码不能跟着到处跑；
#        真正发请求时才由 :func:`proxy_url` 现拼 ``http://user:pass@ip:port``。
JULIANG_API_URL = _env_str("JULIANG_API_URL", "http://v2.api.juliangip.com/unlimited/getips?auto_white=1&num=50&pt=1&result_type=json&split=2&trade_no=5364172994973055&sign=b13a8c5619ebddb0c855c7ca28443b55")
# 单次调用返回量：新接口从 URL 的 ``num=`` 读出来（50）；若仍配旧的 ``{num}`` 占位 URL，
# 则走 legacy 分支（占位符填这个值，旧签名把它锁死在 2）。
JULIANG_LEGACY_TEMPLATE = "{num}" in JULIANG_API_URL


def _juliang_num_in_url(url: str, default: int = 50) -> int:
    """从取数 URL 里抠出 ``num=`` 的值（签名固定 → 这就是单次能拿到的 IP 数）。"""
    m = re.search(r"[?&]num=(\d+)", url or "")
    return int(m.group(1)) if m else default


JULIANG_PER_CALL = _env_int(
    "PROXY_JULIANG_PER_CALL",
    2 if JULIANG_LEGACY_TEMPLATE else _juliang_num_in_url(JULIANG_API_URL),
)
JULIANG_TIMEOUT = _env_float("PROXY_JULIANG_TIMEOUT", 10.0)

# ★ 2026-10-24 接口再次变更：result_type=json + split=2 + **去掉 auth_info** →
#   data.proxy_list 只回 ``ip:port``（不再内联账密）。但账密认证比白名单稳（白名单绑本机
#   出口 IP，出口一变全废；实测同一批 IP auth / noauth 两种都 200），所以这里给无内联
#   账密的巨量 IP 补登记一对固定账密。仅在 :func:`_fetch_juliang` 生产路径登记 ——
#   单测直连 :func:`_parse_juliang_body` 且用 203.0.113.x，不受影响。
JULIANG_PROXY_USER = _env_str("JULIANG_PROXY_USER", "").strip()
JULIANG_PROXY_PASS = _env_str("JULIANG_PROXY_PASS", "").strip()
# ★ 跨进程节流 + 富余暂存：爬虫进程与铸票进程各持一份池，旧实现每 ~2s 各打一次巨量
#   → 合计 ~1 次/s 触发「请求频率超出限制」(429) → 兜底到 ip-pool（实测仅 ~40% 可用）
#   污染池子。现在：① 单次 50 个的富余进 _JULIANG_STASH，补池优先复用（TTL 内不打接口）；
#   ② 真要打接口时用 /tmp 锁文件把两进程的调用间隔拉到 >= JULIANG_MIN_INTERVAL。
JULIANG_MIN_INTERVAL = _env_float("PROXY_JULIANG_MIN_INTERVAL", 1.5)
JULIANG_THROTTLE_FILE = _env_str(
    "PROXY_JULIANG_THROTTLE_FILE",
    os.path.join(tempfile.gettempdir(), "iphone_duo_juliang.throttle"),
)
JULIANG_STASH_MAX = _env_int("PROXY_JULIANG_STASH_MAX", 400)
# ★★ 2026-10-24 暂存复用必须带「年龄闸门」（hk-run1 复盘的直接病根）：
#   旧实现只要 ``age < IP_TTL`` 就复用暂存 IP，于是补池拿到的是 35~40s 的**准临期** IP：
#   浅校验再吃掉 3~10s → 入池瞬间就被 TTL 收割（日志「入池12/cap12 → 新鲜可用 0/48」），
#   或刚派出去就撞上秒拨 66~69s 死亡悬崖（128KB 响应跑满 60s 只下到 16~83KB，curl 28）。
#   闸门收紧到 STASH_MAX_AGE：超龄暂存直接丢、重新打接口取新 IP。
#   代价只是多打几次巨量接口 —— 用户已明确：429 等 0.5s 重试即可，**不设任何冷却**。
JULIANG_STASH_MAX_AGE = _env_float("PROXY_JULIANG_STASH_MAX_AGE", 12.0)
# ★ 2026-10-24 用户指示：巨量返回 {"code":429,"msg":"请求频率超出限制..."} 时，直接等
#   0.5s 重新取一批即可，**不需要任何冷却**——429 是瞬时限频（不是封禁），重试就能拿到新 IP。
JULIANG_429_RETRY_WAIT = _env_float("PROXY_JULIANG_429_RETRY_WAIT", 0.5)
JULIANG_429_MAX_RETRY = _env_int("PROXY_JULIANG_429_MAX_RETRY", 6)
FETCH_NUM = _env_int("PROXY_FETCH_NUM", 50)

# ★★ 2026-10-24 浅校验域名必须跟着 TARGET_REGIONS 走（exp3 实测，50 个同批秒拨 IP）：
#      https://www.apple.com/favicon.ico     通 38/50 (76%)
#      https://www.apple.com.cn/favicon.ico  通 33/50 (66%)，且其中 2 个 **.com 不通**
#   HK 打的是 www.apple.com（国际边缘节点，从中国住宅出口走国际链路，实测仅 14~40KB/s），
#   用 .com.cn 做闸门会放进一批「国内 CDN 能通、国际站不通」的 IP → 热路径白耗一次 30s 超时。
#   所以：CN 不在采集范围内时，默认校验 .com；显式配了 PROXY_VALIDATE_URL 则完全尊重配置。
_DEFAULT_VALIDATE_URL = (
    "https://www.apple.com.cn/favicon.ico"
    if "CN" in {
        c.strip().upper()
        for c in _env_str("TARGET_REGIONS", "CN,HK").split(",") if c.strip()
    }
    else "https://www.apple.com/favicon.ico"
)
VALIDATE_URL = _env_str("PROXY_VALIDATE_URL", _DEFAULT_VALIDATE_URL)
VALIDATE_TIMEOUT = _env_float("PROXY_VALIDATE_TIMEOUT", 5.0)
VALIDATE_WORKERS = _env_int("PROXY_VALIDATE_WORKERS", 16)
# 默认开预验证：实测约 1/4 的秒拨 IP 连不通（mint 直接失败 / status=-1），
# 预验证一轮并行 HEAD ~1s，比浪费一次 2.2s 铸票划算。
VALIDATE_ENABLED = _env_bool("PROXY_VALIDATE", True)

# ★ 每 IP 在途上限：2（依据是 Task 13.2 的「并发 96 → 票池级联打光」，与带宽无关）。
#   旧注释曾归因为「150~330KB 大响应摊薄上行带宽」，已被 _exp_size.py 证伪：同一 IP 在
#   45s 龄时打 344KB 响应 12/12 全 200。真正的失败原因是 IP 到期（见文件头实测曲线）。
MAX_INFLIGHT_PER_IP = _env_int("PROXY_MAX_INFLIGHT_PER_IP", 2)

# ★★★ IP 年龄上限（2026-10-23 _exp_ttl.py 实测：juliangip 的死亡悬崖在 66~69s，8/10 集中于此）。
#   取 35s = 悬崖（66~69s）前留 ~31s 余量（2026-10-24 结合 list_正式 反封控：更激进地摘除，
#   宁可多 churn 也绝不派临期 IP，保证池里始终是低龄高存活率的票）。
#   年龄从**取数时刻**起算（不是校验通过时刻）——这才是服务商真实的签发点，比从校验起算
#   更保守，把校验排队的 5~12s 也算进了预算。年龄到点**主动摘除**，不再派给 worker。
#   ★ 只对 juliangip 生效：ip-pool 实测**没有**年龄悬崖（见下 IP_TTL_APPLIES_TO）。
IP_TTL = _env_float("PROXY_IP_TTL", 35.0)

# ★★ 2026-10-24 派单低龄优先（hk-run1 复盘）：秒拨 IP 的**剩余寿命 = 死亡悬崖(66~69s) - 年龄**，
#   而 HK 单个响应 128~404KB、实测国际出口带宽仅 14~40KB/s → 要跑 5~30s。
#   旧的纯轮转（round-robin）会按入队顺序把 35~40s 的准临期 IP 派给大响应，
#   结果必然是「下到一半 IP 死了」（curl 28 with 16366 out of 128002 bytes）。
#   现在：优先派「年龄 <= DISPATCH_MAX_AGE」的低龄子集（子集内仍轮转摊薄并发），
#   子集为空（池被打空）才回落到全体轮转 —— 绝不因为挑年龄而空手。
#   <=0 关闭该策略，退回纯轮转。默认 = IP_TTL * 0.6。
DISPATCH_MAX_AGE = _env_float("PROXY_DISPATCH_MAX_AGE", -1.0)
if DISPATCH_MAX_AGE < 0:
    DISPATCH_MAX_AGE = IP_TTL * 0.6

# ★ 瞬时零字节失败判死阈值：耗时 < 此值的 curl(56)/(7) 判「IP 已到期」。
#   实测到期 IP 的失败耗时全在 0.01~0.14s；正常请求 1.6~4.5s；真正的「下到一半断」必然 >= 1s。
DEAD_RESET_MAX_SECONDS = _env_float("PROXY_DEAD_RESET_SECONDS", 1.0)

# ★★★ 两种供应商是**两种完全不同的失效模型**，所以淘汰策略必须按来源分开
#   （_exp_ippool.py Q4 逐轮寿命曲线，4 个通过深校验的 ip-pool IP × 8 轮 × parts=20）：
#
#     轮次年龄     15.6s  20.8s  34.9s  47.2s  66.2s  86.6s 104.1s 136.2s
#     200 率        50%    75%    50%     0%    25%    50%    25%    25%
#     IP#01 58.217.206.93:15382 → conn,200,200,conn,200,200,200,200  ★失败后**复活**
#     IP#02 110.7.18.40:11383   → 200,200,200,conn,conn,200,conn,conn
#     IP#03 42.56.88.248:20345  → 200 后连死 7 轮（真死）
#     总体 12/32 = 37.5%；首次失败年龄 最小 0s / 中位 17s / 最大 48s；失败全是 0.06~0.14s
#
#   juliangip：66~69s **悬崖**，此后**永不恢复** → 按年龄主动摘除 + 瞬时失败一次即判死。
#   ip-pool  ：**无悬崖**，隧道端口随机瞬死又复活 → 不能按年龄摘（会白扔 136s 仍能 200 的 IP），
#              瞬时失败只短冷却保留，累计 ``INSTANT_FAIL_MAX`` 次才摘除。
#              （上一版对所有供应商一律「瞬时失败判死」，对 ip-pool 是错的。）
IP_TTL_APPLIES_TO = frozenset(
    s.strip().lower() for s in
    _env_str("PROXY_IP_TTL_PROVIDERS", "juliang").split(",") if s.strip()
)
INSTANT_FAIL_MAX = _env_int("PROXY_INSTANT_FAIL_MAX", 3)   # 累计瞬时失败几次才摘除（ip-pool 用）

# ★ 补拉水位（2026-10-23 改为「按新鲜 IP 缺口持续小步补拉」）：
#   旧逻辑是 available()<SPARE_LOW 就一次性补 SPARE_TARGET 个，配上无 TTL 的池子，
#   结果是池里堆满 130~212 个**已过期僵尸**，available() 看着很健康、派出去全 reset。
#   现在有 TTL 主动摘除，available() 才真正等于「新鲜可用」；补拉量按缺口算
#   （deficit = SPARE_TARGET - available），使新鲜 IP 数稳定在 SPARE_TARGET 附近，
#   且各 IP 的出生时刻自然错开，避免整批同时到期造成的锯齿。
SPARE_LOW = _env_int("PROXY_SPARE_LOW", 36)          # acquire() 空手时的强制补拉水位
SPARE_TARGET = _env_int("PROXY_SPARE_TARGET", 48)    # 新鲜可用数目标（48×2=96 槽位 ≥ 64 并发）
POOL_MAX = _env_int("PROXY_POOL_MAX", 96)            # 队列硬上限，防止无脑堆积与配额浪费
# ★ 涓流补拉：每次只取「缺口」量（deficit = SPARE_TARGET - 新鲜可用数），最少 REFILL_MIN_BATCH 个。
#   juliangip 消耗速率 = 36 个 / 50s = 0.72 个/s，配上 2s 的节流就是每轮补 ~2 个
#   → 各 IP 的出生时刻天然错开，到期也错开，不会整批同时死掉造成锯齿；
#   → 且每轮只校验 2~4 个 IP（而不是 36 个），深校验占用的真票请求数降到 1/10。
REFILL_MIN_BATCH = _env_int("PROXY_REFILL_MIN_BATCH", 4)
REFILL_MIN_INTERVAL = _env_float("PROXY_REFILL_MIN_INTERVAL", 2.0)   # 两次拉取最小间隔
REFILL_LOOP_INTERVAL = _env_float("PROXY_REFILL_INTERVAL", 3.0)      # 后台补拉巡检周期
# ★ 复探节流：ip-pool 的批次每 20s 只滚动 0~7 个（_exp_ippool.py 实测），不节流的话
#   「缺口>0 → 每 2s 重新校验同一批 40 个」会把深校验的真票请求量放大 20 倍。
#   已在池里 / 刚探过（不论成败）的 raw 一律跳过；失败的 raw 过了 REPROBE_INTERVAL 再给一次机会
#   （因为 ip-pool 的 IP 会复活）。
REPROBE_INTERVAL = _env_float("PROXY_REPROBE_INTERVAL", 20.0)
VALIDATE_MAX_PER_REFILL = _env_int("PROXY_VALIDATE_MAX_PER_REFILL", 24)
# ★ 2026-10-24 二级校验 + 入池限流（结合 list_正式 反封控改造）：
#   一次多取（oversample）→ 浅校验大批量过滤网络层死 IP → 深校验少量幸存者（真票黄金请求）
#   → 按 add_cap 限流入池，避免「同 born 必同时死」的同龄堆积。
# ★ 12 → 24：add_cap 本来就有 SPARE_TARGET 自限项，12 这个硬顶在「缺口 48 / 通过 27」时
#   成为唯一瓶颈（日志恒为 入池12/cap12），池子永远填不满 → 派单只能挑准临期 IP。
ADD_MAX_PER_REFILL = _env_int("PROXY_ADD_MAX_PER_REFILL", 24)          # 单次 refill 最多入池数
REFILL_OVERSAMPLE = _env_float("PROXY_REFILL_OVERSAMPLE", 3.0)         # 取数放大倍数（缺口×此值）
SHALLOW_TIMEOUT = _env_float("PROXY_SHALLOW_TIMEOUT", 2.5)             # 浅校验（网络层）超时
SHALLOW_WORKERS = _env_int("PROXY_SHALLOW_WORKERS", 64)                # 浅校验并发
SHALLOW_PREFILTER_MAX = _env_int("PROXY_SHALLOW_PREFILTER_MAX", 50)    # 单次浅校验上限（= JULIANG_PER_CALL）

COOLDOWN_541 = _env_float("PROXY_COOLDOWN_541", 120.0)   # 该 IP 被 Apple 判死的冷却
COOLDOWN_ERR = _env_float("PROXY_COOLDOWN_ERR", 60.0)    # 连不通 / 到期 / 407 / 460 的冷却
# ★ 只用于「真的下到一半断了」（curl 28 带 "with N out of M bytes"，或耗时 >= 1s 的
#   curl 56）：这类才是带宽抖动，短暂避让后 IP 还能用。到期 IP 走 COOLDOWN_ERR 摘除。
#   旧版把所有 curl(56) 都算抖动，实测后果是 e2e8「带宽抖动=184」、200 率仅 46%。
COOLDOWN_TRANSIENT = _env_float("PROXY_COOLDOWN_TRANSIENT", 8.0)
# ★ 同一个 IP **连续**这么多次「真抖动」就升级为长冷却摘除。连续成功一次即清零计数，
#   所以只惩罚「持续烂」的 IP，不误伤偶发抖动。
FLAKY_MAX = _env_int("PROXY_FLAKY_MAX", 3)
ACQUIRE_TIMEOUT = _env_float("PROXY_ACQUIRE_TIMEOUT", 6.0)  # 取不到代理时最长等待

QUIET = _env_bool("PROXY_POOL_QUIET", False)

# 收尾轮询粒度：``validate_many`` 用它把「阻塞等一批探测」拆成可中断的小片。
_STOP_POLL_INTERVAL = 0.2

# ★ 进程收尾静音开关 + 闩锁，由 :meth:`ProxyPool.stop` 一次性落下（单向，不再复位）。
#   静音为什么必须有：``proxy-refill`` 是 daemon 线程，``stop()`` 只 ``join(2.0)`` 就放手，
#   它可能还在跑完最后一批探测。若此时解释器已进入 finalizing，daemon 线程再 ``print``
#   会撞上 CPython 的 ``Fatal Python error: _enter_buffered_busy``（拿不到 stdout 的锁）
#   → 进程被 SIGABRT（退出码 -6），把本来干净的 143 冲掉。实测踩过：
#   ``kill -TERM`` 爬虫后日志里仍出现「[代理池] 缺口24 取50 探50 …」，紧接着就是该致命错误。
#   闩锁为什么必须有：爬虫的 ``engine.start()`` 跑在 ``asyncio.to_thread`` 里、**不可取消**，
#   Ctrl+C / SIGTERM 之后它会与 finally 里的 ``engine.stop()`` 并发重叠。实测 stop() 已经
#   打印「[minter] run 结束，终止铸票进程」8 秒后，start() 才慢悠悠打出
#   「[代理池] 就绪 … 预热 16.50s」—— 刚停掉的池又被重新预热、继续烧代理 IP、继续 print。
_SILENT = False
_SHUTDOWN = False


def _enter_shutdown() -> None:
    global _SILENT, _SHUTDOWN
    _SILENT = True
    _SHUTDOWN = True


def _log(msg: str) -> None:
    if not QUIET and not _SILENT:
        print(msg, flush=True)


# ---------------------------------------------------------------- 拉取 / 校验
# ip-pool-sdk 客户端：进程内复用一个（它自带 requests.Session，keep-alive 后单次 0.01s）。
_IPPOOL_CLIENT = None
_IPPOOL_LOCK = threading.Lock()


def _ippool_client():
    """惰性构造 :class:`ip_pool_sdk.IpPoolClient`；SDK 缺失/未配置时返回 None（不抛）。"""
    global _IPPOOL_CLIENT
    if not IPPOOL_READY:
        return None
    with _IPPOOL_LOCK:
        if _IPPOOL_CLIENT is None:
            try:
                from ip_pool_sdk import IpPoolClient
            except Exception as e:
                _log(f"[代理池] ip-pool-sdk 不可用，退回 juliangip: {type(e).__name__}: {e}")
                return None
            _IPPOOL_CLIENT = IpPoolClient(token=IP_POOL_TOKEN, key=IP_POOL_KEY,
                                          url=IP_POOL_URL, timeout=IP_POOL_TIMEOUT)
        return _IPPOOL_CLIENT


# 代理账密注册表（巨量 auth_info=1）：raw(``ip:port``) -> (用户名, 密码)
_PROXY_AUTH: Dict[str, Tuple[str, str]] = {}
_AUTH_LOCK = threading.Lock()


def _register_auth(raw: str, user: str, pwd: str) -> None:
    """登记某个出口的账密（缺任一项就不登记 → 退化为白名单/免认证）。"""
    if raw and user and pwd:
        with _AUTH_LOCK:
            _PROXY_AUTH[raw] = (user, pwd)


def proxy_auth(raw: str) -> Optional[Tuple[str, str]]:
    """该 raw 的代理账密；没有则 ``None``。"""
    with _AUTH_LOCK:
        return _PROXY_AUTH.get(str(raw or "").strip())


# 巨量富余 IP 暂存：单次固定 50 个、补池只要「缺口」量 → 富余进这里，TTL 内由
# :func:`_drain_juliang_stash` 复用，避免旧实现「每 ~2s 重取一次 → 429」。
_JULIANG_STASH: List[Tuple[str, float]] = []     # (raw, 真实取数时刻)
_JULIANG_BORN: Dict[str, float] = {}             # raw -> 真实取数时刻（暂存后再入池按真实年龄算 TTL）
_STASH_LOCK = threading.Lock()


def normalize_raw(raw: object) -> str:
    """把供应商给的一行归一成池内主键 ``ip:port``，顺手把账密登记进 :data:`_PROXY_AUTH`。

    支持 ``ip:port``（ip-pool / 巨量旧接口）与 ``ip:port:user:pass``（巨量 auth_info=1
    的 text 行）；畸形项返回 ``""``（调用方按空串丢弃）。
    """
    s = str(raw or "").strip()
    if not s:
        return ""
    parts = s.split(":")
    if len(parts) == 2:
        return s if parts[0] and parts[1].isdigit() else ""
    if len(parts) == 4:
        ip, port, user, pwd = parts
        if not (ip and port.isdigit()):
            return ""
        key = f"{ip}:{port}"
        _register_auth(key, user, pwd)
        return key
    return ""


def proxy_url(raw: str) -> str:
    """raw → 出口 URL。有账密就拼 ``http://user:pass@ip:port``，否则 ``http://ip:port``。

    ★ 全项目**只有这里**把账密拼进字符串（collector / minter / 校验器都走它），
      保证密码不会随 raw 出现在日志、心跳、落库产物里。
      也容忍调用方直接把接口原行 ``ip:port:user:pass`` 传进来。
    """
    s = str(raw or "").strip()
    if not s:
        return ""
    parts = s.split(":")
    if len(parts) == 4:
        host, user, pwd = f"{parts[0]}:{parts[1]}", parts[2], parts[3]
    else:
        host = s
        auth = proxy_auth(s)
        user, pwd = auth if auth else ("", "")
    if user and pwd:
        return "http://%s:%s@%s" % (urllib.parse.quote(user, safe=""),
                                    urllib.parse.quote(pwd, safe=""), host)
    return f"http://{host}"


def _parse_juliang_body(body: str) -> Tuple[List[str], Optional[int]]:
    """解析巨量取数响应 → ``(归一后的 raw 列表, surplus_quantity 或 None)``。

    ★ 新接口 ``result_type=text`` 正文是纯文本行，但**错误体仍是 JSON**
      （``{"code":401,"msg":"签名校验失败..."}``）→ 先按 JSON 探一次：
      有 ``code`` 就按 JSON 处理（同时兼容旧接口的 ``data.proxy_list``），否则按文本行解析。
    """
    text = str(body or "").strip()
    if not text:
        return [], None
    if text.startswith("{"):
        try:
            data = json.loads(text)
        except Exception:
            _log(f"[代理池] 响应无法解析（既非 JSON 也非文本行）: {text[:120]!r}")
            return [], None
        code = data.get("code")
        if code != 200:
            _log(f"[代理池] API 错误: code={code} msg={data.get('msg')}")
            return [], None
        payload = data.get("data") or {}
        surplus = payload.get("surplus_quantity")
        items = payload.get("proxy_list") or payload.get("list") or []
        out: List[str] = []
        for it in items:
            if isinstance(it, dict):
                ip, port = str(it.get("ip") or ""), str(it.get("port") or "")
                if not (ip and port):
                    continue
                key = f"{ip}:{port}"
                _register_auth(key, str(it.get("username") or it.get("user") or ""),
                               str(it.get("password") or it.get("pass") or ""))
                out.append(key)
            else:
                key = normalize_raw(it)
                if key:
                    out.append(key)
        return out, (int(surplus) if surplus is not None else None)

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    rows: List[str] = []
    bad: List[str] = []
    for line in lines:
        key = normalize_raw(line)
        if key:
            rows.append(key)
        else:
            bad.append(line)
    if bad:
        _log(f"[代理池] text 响应 {len(bad)}/{len(lines)} 行无法解析（样例 {bad[0][:60]!r}）")
    return rows, None


def _dedup(raws) -> List[str]:
    """去重并保序；顺手归一（``ip:port:user:pass`` → ``ip:port`` 并登记账密）、滤掉畸形项。
    ip-pool 会出现「同 IP 多端口」（实测 41 条里唯一 IP 只有 32 个），那是**不同的隧道
    端口**，按 ip:port 去重即可。"""
    out: List[str] = []
    seen: Set[str] = set()
    for raw in raws or []:
        key = normalize_raw(raw)
        if key and key not in seen:
            seen.add(key)
            out.append(key)
    return out


def _fetch_ippool(want: int) -> List[str]:
    """从 ip-pool 取数。接口**不接受数量参数**，单次固定返回整批（实测 40~41 个）。

    ★ 实测（_exp_ippool.py）：批次每 20s 只滚动 0~7 个，所以要「多取」只能靠
      **重复调用累积并集**，而不是调大 num —— 由 :meth:`ProxyPool.refill` 负责。
    """
    cli = _ippool_client()
    if cli is None:
        return []
    t0 = time.perf_counter()
    try:
        raws = cli.get_proxies()
    except Exception as e:
        _log(f"[代理池] ip-pool 取数异常: {type(e).__name__}: {e}")
        return []
    out = _dedup(raws)
    _log(f"[代理池] ip-pool 取数 {len(out)} 个（{time.perf_counter() - t0:.2f}s）")
    return out


def _juliang_is_429(body: str) -> bool:
    """该响应是否是巨量的「请求频率超出限制」(``code=429``)。429 是瞬时限频，重试即可。"""
    t = str(body or "").strip()
    if not t.startswith("{"):
        return False
    try:
        return int(json.loads(t).get("code")) == 429
    except Exception:
        return False


def _fetch_juliang(want: int) -> List[str]:
    """主供应商取数（2026-10-24 起是「不限提取」接口：**单次 50 个 / 0.05s**）。

    ★ 单次就给 50 个，所以正常情况下 ``calls == 1``；只有 want 超过单次量（或仍配着
      旧的 ``{num}`` 占位 URL，单次 2 个）才会并发发多次签名请求。每次调用都给**全新** IP
      （连续 3 次 150 个里重叠仅 0~3 个），配合 IP_TTL 主动淘汰刚好对上。
    ★ 只保留前 ``want`` 个：多取的 IP 与留下的**同批同龄**，到点会一起死（锯齿），
      涓流补拉（每 2s 补缺口）才是让出生时刻错开的正确做法，不是把 50 个全塞进池。
    """
    per_call = max(1, JULIANG_PER_CALL)
    calls = max(1, (want + per_call - 1) // per_call)
    url = JULIANG_API_URL.format(num=per_call) if JULIANG_LEGACY_TEMPLATE else JULIANG_API_URL
    surplus: List[int] = []

    def one(_i: int) -> List[str]:
        attempt = 0
        while True:
            try:
                with urllib.request.urlopen(url, timeout=JULIANG_TIMEOUT) as resp:
                    body = resp.read().decode("utf-8", "replace")
            except Exception as e:
                _log(f"[代理池] 拉取异常: {type(e).__name__}: {e}")
                return []
            # ★ 429 = 瞬时限频：等 JULIANG_429_RETRY_WAIT(0.5s) 直接重取一批，无需冷却。
            if _juliang_is_429(body):
                attempt += 1
                if attempt <= JULIANG_429_MAX_RETRY:
                    _log(f"[代理池] 巨量 429 限频，{JULIANG_429_RETRY_WAIT}s 后重取"
                         f"（{attempt}/{JULIANG_429_MAX_RETRY}，无需冷却）")
                    time.sleep(JULIANG_429_RETRY_WAIT)
                    continue
                _log("[代理池] 巨量 429 连续重试仍未缓解，本次放弃")
                return []
            raws, sur = _parse_juliang_body(body)
            if sur is not None:
                surplus.append(sur)
            return raws

    if calls == 1:
        batches = [one(0)]
    else:
        with ThreadPoolExecutor(max_workers=min(calls, 12)) as ex:
            batches = list(ex.map(one, range(calls)))
    out = _dedup([raw for batch in batches for raw in batch])
    # surplus_quantity 只有 JSON 模式才有：新「不限提取」接口恒为 0（不按余额计量），
    # 仅用于日志；是否耗尽靠「取数为空」判定。
    _log(f"[代理池] API {calls} 次调用 → 去重后 {len(out)} 个 IP"
         + (f"（surplus={min(surplus)}）" if surplus else ""))
    if not out:
        return []
    now = time.time()
    # ① 记录真实取数时刻：暂存复用的 IP 之后入池要按这个年龄算 TTL（否则误判新鲜）。
    #    顺手清掉过期簿记，避免长跑无限增长。
    with _STASH_LOCK:
        for stale in [r for r, t in _JULIANG_BORN.items() if (now - t) >= IP_TTL * 4]:
            _JULIANG_BORN.pop(stale, None)
        for raw in out:
            _JULIANG_BORN[raw] = now
    # ② 2026-10-24 接口去掉 auth_info → proxy_list 只回 ip:port；账密认证比白名单稳，
    #    给无内联账密的巨量 IP 补登记固定账密（只影响生产路径，单测直连解析器不受影响）。
    if JULIANG_PROXY_USER and JULIANG_PROXY_PASS:
        for raw in out:
            if proxy_auth(raw) is None:
                _register_auth(raw, JULIANG_PROXY_USER, JULIANG_PROXY_PASS)
    # ③ 富余进暂存（同批同龄，TTL 内复用 → 不必频繁打接口）；旧实现直接丢弃 → 每 ~2s 重取 → 429。
    keep = out[:want]
    extra = out[want:]
    if extra and not JULIANG_LEGACY_TEMPLATE:
        with _STASH_LOCK:
            for raw in extra:
                _JULIANG_STASH.append((raw, now))
            if len(_JULIANG_STASH) > JULIANG_STASH_MAX:
                del _JULIANG_STASH[: len(_JULIANG_STASH) - JULIANG_STASH_MAX]
    return keep


def _juliang_born(raw: str, default: float) -> float:
    """该 raw 的真实取数时刻；暂存复用的 IP 入池时用它，保证 TTL 按真实年龄算。"""
    with _STASH_LOCK:
        return _JULIANG_BORN.get(raw, default)


def _drain_juliang_stash(need: int) -> List[str]:
    """取出暂存里仍新鲜（TTL 内）的富余 IP，最多 ``need`` 个；过期的顺手丢弃。

    命中暂存就**不必打巨量接口** → 把「每 ~2s 重取」压成「每 ~TTL 取一次」，根治 429。
    """
    if need <= 0:
        return []
    now = time.time()
    # ★ 复用闸门 = min(IP_TTL, STASH_MAX_AGE)：见 JULIANG_STASH_MAX_AGE 的复盘。
    max_age = min(IP_TTL, JULIANG_STASH_MAX_AGE) if JULIANG_STASH_MAX_AGE > 0 else IP_TTL
    drained: List[str] = []
    dropped = 0
    with _STASH_LOCK:
        keep: List[Tuple[str, float]] = []
        for raw, ts in _JULIANG_STASH:
            if (now - ts) >= max_age:
                _JULIANG_BORN.pop(raw, None)
                dropped += 1
                continue
            if len(drained) < need and raw not in drained:
                drained.append(raw)
            else:
                keep.append((raw, ts))
        _JULIANG_STASH[:] = keep
        remaining = len(_JULIANG_STASH)
    if drained:
        _log(f"[代理池] 巨量暂存复用 {len(drained)} 个低龄 IP（剩余 {remaining}，未打接口）")
    if dropped:
        _log(f"[代理池] 巨量暂存丢弃 {dropped} 个超龄 IP（>{max_age:.0f}s，宁缺毋滥）")
    return drained


def _throttle_juliang() -> None:
    """跨进程节流：把两次**真实**巨量 API 调用的间隔拉到 >= ``JULIANG_MIN_INTERVAL``。

    用 /tmp 锁文件记「上次调用时刻」，爬虫与铸票两进程共享 → 合计频率受限，杜绝旧实现
    「每进程每 2s 各打一次 → 429」。best-effort：任何异常都不阻断取数。
    """
    if JULIANG_MIN_INTERVAL <= 0:
        return
    now = time.time()
    slot = now
    try:
        with open(JULIANG_THROTTLE_FILE, "a+") as f:
            if fcntl is not None:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX)
                except Exception:
                    pass
            try:
                f.seek(0)
                txt = f.read().strip()
                last = float(txt) if txt else 0.0
            except (ValueError, OSError):
                last = 0.0
            slot = max(now, last + JULIANG_MIN_INTERVAL)
            try:
                f.seek(0)
                f.truncate()
                f.write(repr(slot))
                f.flush()
            except OSError:
                pass
            if fcntl is not None:
                try:
                    fcntl.flock(f, fcntl.LOCK_UN)
                except Exception:
                    pass
    except OSError:
        return
    delay = slot - time.time()
    if delay > 0:
        time.sleep(min(delay, JULIANG_MIN_INTERVAL + 2.0))


def fetch_proxies_tagged(num: Optional[int] = None) -> List[tuple]:
    """取数总入口，返回 ``[(raw, provider), ...]``，provider ∈ ``{"juliang","ippool"}``。

    带上来源是因为**两家失效模型不同**（见配置区 IP_TTL_APPLIES_TO 的实测曲线）：
    juliangip 有 66~69s 年龄悬崖、瞬时失败即永久死；ip-pool 无悬崖、瞬时失败会复活。
    池子必须知道每个 raw 是谁给的才能分别处置。

    ``num`` 只对 juliangip 有意义（它按 num 发 ceil(num/2) 次签名请求）；ip-pool 的接口
    不收数量参数，单次固定返回整批（实测 40~41 个）。
    """
    want = max(1, int(num or FETCH_NUM))
    order = {"ippool": ("ippool", "juliang"),
             "both": ("juliang", "ippool")}.get(PROXY_PROVIDER, ("juliang", "ippool"))
    out: List[tuple] = []
    seen: Set[str] = set()
    for i, prov in enumerate(order):
        need = want - len(out) if PROXY_PROVIDER == "both" else want
        if need <= 0:
            break
        if prov == "ippool":
            if not IPPOOL_READY:
                continue
            got = _fetch_ippool(need)
        else:
            # 先吃暂存（不打接口、不节流）；不够才节流后真打一次巨量接口补差额。
            got = _drain_juliang_stash(need)
            if len(got) < need:
                _throttle_juliang()
                got = got + _fetch_juliang(need - len(got))
        for raw in got:
            if raw not in seen:
                seen.add(raw)
                out.append((raw, prov))
        # 主供应商拿到了就收工；只有取空（配额耗尽/接口挂了）才兜底到下一家
        if got and PROXY_PROVIDER != "both":
            break
        if not got and i == 0:
            _log(f"[代理池] 主供应商 {prov} 取数为空，兜底到 {order[1]}")
    return out


def fetch_proxies(num: Optional[int] = None) -> List[str]:
    """``fetch_proxies_tagged`` 的薄封装，只要 raw 列表（CLI 自检与 _exp_* 脚本用）。"""
    return [raw for raw, _prov in fetch_proxies_tagged(num)]


def validate_raw(raw: str, timeout: Optional[float] = None) -> bool:
    """单个代理连通性校验：能拿到任意 HTTP 状态码即视为通路（403/404 也算通）。

    ``timeout`` 可覆盖默认的 ``VALIDATE_TIMEOUT``（浅校验用更短的 ``SHALLOW_TIMEOUT``）。
    ★ 407/460 = 代理鉴权失败（账密不对 / IP 未白名单），必须判**不可用**：旧实现
      ``return e.code < 500`` 会把 407 当成「通路」放进池子，派出去全是鉴权失败。
    """
    import urllib.error
    p_url = proxy_url(raw)          # 需要账密的出口（巨量 auth_info=1）在这里自动带上
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({"http": p_url, "https": p_url})
    )
    try:
        with opener.open(VALIDATE_URL,
                         timeout=VALIDATE_TIMEOUT if timeout is None else timeout) as r:
            return 200 <= r.status < 500
    except urllib.error.HTTPError as e:
        if e.code in (407, 460):     # 代理鉴权失败 → 判死，别放进池子
            return False
        return e.code < 500          # 403/404 等仍算「网络层通路」
    except Exception:
        return False


def validate_shallow(raw: str) -> bool:
    """浅校验：只看网络层通不通（更短超时 ``SHALLOW_TIMEOUT``），用于大批量预过滤秒拨死 IP。"""
    return validate_raw(raw, SHALLOW_TIMEOUT)


def validate_many(raws: List[str], max_workers: int = VALIDATE_WORKERS,
                  fn: Optional[Callable[[str], bool]] = None,
                  should_stop: Optional[Callable[[], bool]] = None) -> List[str]:
    """并行校验，返回可用的子集（保持原顺序）。

    ``fn`` 可显式指定校验函数（浅校验传 ``validate_shallow``）；缺省时走深校验器
    ``_VALIDATOR``（爬虫注入的「真票 + 黄金请求形态」）或退回 ``validate_raw``。

    ``should_stop`` 是收尾探针：返回 True 时**立刻**放弃剩余结果返回已收集的部分，
    让 SIGTERM 能打断正在跑的批量探测（见下面的 ★）。

    ★ 为什么不再用 ``with ThreadPoolExecutor(...)``：``__exit__`` 等价于
      ``shutdown(wait=True)``，会 join **全部** worker。一批 50 个探测里只要几个卡在
      HTTP 超时上，调用方就要白等；更糟的是解释器退出时 ``concurrent.futures`` 的
      atexit 钩子 ``_python_exit`` 还会再 join 一遍（daemon 线程也照 join 不误），
      于是「优雅退出完成」都打印了进程却不消失，最后被爬虫侧升级 SIGKILL。
      改成 ``shutdown(wait=False, cancel_futures=True)``：没开工的任务直接取消，
      已在途的交给调用方收尾兜底（:func:`reap_stray_threads`）限时处理。
    ★ 结果收集用 ``fut.done()`` + ``sleep(_STOP_POLL_INTERVAL)`` 轮询而非阻塞 ``result()``：
      否则 ``should_stop`` 在某个慢 future 期间置位时，仍要等它跑完
      （最长 ``VALIDATE_TIMEOUT=5s``）才有机会检查，中断就名存实亡。
      没传 ``should_stop`` 时完全不轮询，行为与开销与改造前一致。
    """
    if not raws or not VALIDATE_ENABLED:
        return list(raws)
    fn = fn or _VALIDATOR or validate_raw
    ok: Dict[str, bool] = {}
    ex = ThreadPoolExecutor(max_workers=min(max_workers, len(raws)))
    try:
        futs = {ex.submit(fn, r): r for r in raws}
        for fut, r in futs.items():
            while should_stop is not None and not fut.done():
                if should_stop():
                    return [x for x in raws if ok.get(x)]
                time.sleep(_STOP_POLL_INTERVAL)
            try:
                ok[r] = bool(fut.result())
            except Exception:
                ok[r] = False
    finally:
        ex.shutdown(wait=False, cancel_futures=True)
    return [r for r in raws if ok.get(r)]


# 可插拔校验器：默认 favicon 浅校验（只看网络层通不通）；
# 调用方（如爬虫）可注入「黄金请求形态 + 真票」的深度校验，筛掉
# 「favicon 能通但业务接口半途 reset」的秒拨 IP。签名：fn(raw) -> bool
_VALIDATOR: Optional[Callable[[str], bool]] = None


def set_validator(fn: Optional[Callable[[str], bool]]) -> None:
    global _VALIDATOR
    _VALIDATOR = fn


def make_proxy(raw: str) -> Dict[str, str]:
    """``"ip:port"`` → curl_cffi / requests 通用的 proxies dict（需账密时自动带上）。"""
    u = proxy_url(raw)
    return {"http": u, "https": u}


# ---------------------------------------------------------------- 池
class ProxyPool:
    """线程安全的出口 IP 轮转池（带年龄 TTL 与按供应商分流的淘汰策略）。

    - :meth:`acquire`  取一个「新鲜 + 未冷却 + 在途 < MAX_INFLIGHT_PER_IP」的 IP，占一个槽位
    - :meth:`release`  归还槽位；``ok=False`` 时按 ``status`` **和 ``elapsed``** 自动冷却/摘除
    - :meth:`penalize` 显式冷却（例如同一 IP 连续 541）
    - 后台线程每 ``REFILL_LOOP_INTERVAL`` 秒：收割到期 IP → 按**新鲜缺口**涓流补拉

    ★ 池子里每个 raw 都记 ``_born``（= 从供应商取到的时刻）与 ``_src``（供应商），
      这是本类与旧版最本质的区别：旧版没有年龄概念，``available()`` 把已到期僵尸也算成
      可用，于是 e2e8 实测单轮 200 率只有 42~46%、「其它(reset)」占 30~58%。
    """

    def __init__(self, enabled: bool = ENABLED) -> None:
        self.enabled = bool(enabled)
        self._lock = threading.RLock()
        self._avail: List[str] = []                  # 轮转顺序
        self._idx = 0
        self._cooldown: Dict[str, float] = {}        # raw -> 解除冷却的 unix 时间
        self._inflight: Dict[str, int] = {}
        self._flaky: Dict[str, int] = {}             # raw -> 连续「慢失败」次数（成功即清零）
        self._born: Dict[str, float] = {}            # raw -> 取数时刻（年龄 0 点）
        self._src: Dict[str, str] = {}               # raw -> "juliang" | "ippool"
        self._fails: Dict[str, int] = {}             # raw -> 累计「瞬时失败」次数（成功即清零）
        self._probed: Dict[str, float] = {}          # raw -> 上次校验尝试时刻（复探节流）
        self._pending = 0                            # 正在取数/校验途中的 IP 数（算缺口时要扣掉）
        self._validating: Set[str] = set()           # 正在深校验的 IP（簿记清理时必须保住它们的 _born）
        self._last_fetch = 0.0
        self._stats = {"fetched": 0, "validated": 0, "rejected": 0, "acquired": 0,
                       "acquire_timeout": 0, "cooldown_541": 0, "cooldown_err": 0,
                       "cooldown_transient": 0, "flaky_evicted": 0, "refills": 0,
                       "ttl_evicted": 0, "dead_instant": 0}
        self._stop = threading.Event()
        # 调用方（铸票进程）接进来的外部停止标志，见 :meth:`start`。
        self._ext_stop: Optional[threading.Event] = None
        self._thread: Optional[threading.Thread] = None

    def _stopping(self) -> bool:
        """池自身被 stop，或调用方（铸票进程）已要求停止。

        ★ 为什么要支持外部标志：铸票进程的信号处理器里只置自己的 ``_stop``
          （:meth:`CookieMinter.request_stop` 刻意不做任何可能阻塞/取锁的动作）。
          若只认池自己的 ``_stop``，SIGTERM 到达时池毫不知情，会把启动期那批
          50 路探测（实测 16.84s）跑完才返回，爬虫侧 12s 死线早就过了 → 升级 SIGKILL。
          把外部 Event 接进来，信号处理器一行都不用改，池就能在 0.2s 内中断。
        """
        return self._stop.is_set() or (self._ext_stop is not None and self._ext_stop.is_set())

    # ---- 年龄 / 新鲜度 ----
    def _is_fresh_locked(self, raw: str, now: float) -> bool:
        """该 IP 是否还在保质期内。

        ★ 按供应商分流：juliangip 有 66~69s 的**死亡悬崖**且此后永不恢复，必须按年龄摘；
          ip-pool 实测**无悬崖**（136s 龄仍能 200，失败后会复活），按年龄摘是白扔。
        """
        if self._src.get(raw, "juliang") not in IP_TTL_APPLIES_TO:
            return True
        return (now - self._born.get(raw, now)) < IP_TTL

    def _age_locked(self, raw: str, now: float) -> float:
        return now - self._born.get(raw, now)

    def _drop_locked(self, raw: str) -> None:
        """从轮转队列摘掉（不清 ``_born``/``_src``，可能还有在途请求要靠它判策略）。"""
        if raw in self._avail:
            self._avail.remove(raw)
        self._flaky.pop(raw, None)
        self._fails.pop(raw, None)

    def _reap_locked(self, now: Optional[float] = None) -> int:
        """收割：① 年龄到 ``IP_TTL`` 的主动摘除；② 清理已离开池子的簿记（防长跑无界增长）。"""
        now = now if now is not None else time.time()
        reaped = 0
        for raw in list(self._avail):
            if not self._is_fresh_locked(raw, now):
                self._drop_locked(raw)
                reaped += 1
        if reaped:
            self._stats["ttl_evicted"] += reaped
            _log(f"[代理池] TTL 到期摘除 {reaped} 个（IP_TTL={IP_TTL:.0f}s，"
                 f"供应商={','.join(sorted(IP_TTL_APPLIES_TO))}），"
                 f"剩余新鲜 {self._fresh_count_locked(now)}")
        # ★ 必须把「正在深校验途中」的 IP 也算进来。校验要 5~10s 且全程不持锁，期间任何
        #   一次 _pick/available/snapshot/refill 都会走到这里；若漏掉它们，其 _born 会被当
        #   成孤儿簿记删掉，等校验通过入池时就丢了出生时刻 → _is_fresh_locked 算出年龄 0
        #   → 永不被 TTL 收割 → 活到 60s/200s 才派出去，必然瞬时 reset 被判死。
        #   实测症状：snapshot 的 avg_age 恒为 0.0，且「瞬时判死」每轮 +25 持续攀升。
        keep = set(self._avail) | set(self._inflight) | self._validating | {
            r for r, v in self._cooldown.items() if v > now}
        for d in (self._born, self._src, self._fails, self._flaky):
            for r in [k for k in d if k not in keep]:
                del d[r]
        memory = max(REPROBE_INTERVAL * 4, 120.0)
        for r in [k for k, v in self._probed.items() if now - v > memory]:
            del self._probed[r]
        return reaped

    def _fresh_count_locked(self, now: Optional[float] = None) -> int:
        now = now if now is not None else time.time()
        return len([r for r in self._avail
                    if self._cooldown.get(r, 0.0) <= now and self._is_fresh_locked(r, now)])

    # ---- 补拉 ----
    def refill(self, force: bool = False, num: Optional[int] = None) -> int:
        """按「新鲜缺口」两级校验涓流补拉，返回本次新增入池数量。

        受 ``REFILL_MIN_INTERVAL`` 节流；缺口 <= 0 直接返回（不浪费供应商配额，
        也不浪费深校验用的真票请求）。``num`` 只给 CLI 自检用，正常路径按缺口算。

        ★ 2026-10-24 结合 list_正式 反封控改造（一次多取 → 浅校验大批量过滤 →
          深校验少量幸存者 → 限流入池）：
          - **oversample**：秒拨 IP 约 1/4~1/2 连不通，按 ``缺口×REFILL_OVERSAMPLE``
            取数，保证过滤后仍够填缺口；单次取数上限 ``SHALLOW_PREFILTER_MAX``（=50，
            即巨量单次量），不多打接口。
          - **两级校验**：先用 ``SHALLOW_TIMEOUT`` 的浅校验（纯网络层，64 并发）大批量
            刷掉死 IP，再对少量幸存者做深校验（真票黄金请求）——把昂贵的真票请求量
            压到 1/REFILL_OVERSAMPLE，同时避免「favicon 能通但业务接口半途 reset」的 IP 入池。
          - **入池限流**（add_cap）：单次最多入 ``ADD_MAX_PER_REFILL`` 个，并把「本批之后
            仍在途的量」折算进来，绝不一次涌入一大批同龄 IP（同 born 必同时死 → 锯齿）。
        """
        if not self.enabled:
            return 0
        if self._stopping():
            return 0                    # 收尾中：别再打供应商接口烧配额
        with self._lock:
            now = time.time()
            self._reap_locked(now)
            self._prune_cooldown_locked()
            if not force and (now - self._last_fetch) < REFILL_MIN_INTERVAL:
                return 0
            self._last_fetch = now
            have = self._fresh_count_locked(now)
            # ★ 在途 IP 只有一部分能通过校验 → 折算成「预期入池量」再算缺口，避免并发
            #   refill 各自看到同一个过期缺口而超拉（旧实现直接减 self._pending 会低估缺口）。
            inflight_expect = self._pending / max(REFILL_OVERSAMPLE, 1.0)
            deficit = int(round(SPARE_TARGET - have - inflight_expect))
            room = POOL_MAX - len(self._avail) - self._pending
            if room <= 0:
                return 0
            if deficit <= 0 and not force:
                return 0
            deep = _VALIDATOR is not None
            if num is None:
                want = max(int(math.ceil(deficit * REFILL_OVERSAMPLE)),
                           REFILL_MIN_BATCH, JULIANG_PER_CALL)
                want = min(want, SHALLOW_PREFILTER_MAX)
            else:
                want = int(num)
            want = min(room, want)

        tagged = fetch_proxies_tagged(want)
        if not tagged:
            return 0
        if self._stopping():
            return 0                    # 取数期间收到停止 → 别再去校验（校验才是耗时大头）
        seen_at = time.time()
        with self._lock:
            todo: List[str] = []
            for raw, prov in tagged:
                # ★ 年龄 0 点 = 真实取数时刻（暂存复用的 IP 用 _JULIANG_BORN，别按入池时刻算）
                self._born.setdefault(raw, _juliang_born(raw, seen_at))
                self._src.setdefault(raw, prov)
                if raw in self._avail or raw in self._inflight:
                    continue                              # 已在池/在用，不必再校验
                if self._cooldown.get(raw, 0.0) > seen_at:
                    continue
                if (seen_at - self._probed.get(raw, 0.0)) < REPROBE_INTERVAL:
                    continue                              # 刚探过，别浪费一次真票请求
                todo.append(raw)
            batch = todo[:SHALLOW_PREFILTER_MAX]
            for raw in batch:
                self._probed[raw] = seen_at
            self._pending += len(batch)
            self._validating.update(batch)
        if not batch:
            return 0

        prefiltered = False
        deep_todo: List[str] = batch
        added = 0
        add_cap = 0
        fresh = 0
        stop_probe = self._stopping
        try:
            if deep and len(batch) > 1:
                # 一级：浅校验（SHALLOW_TIMEOUT，纯网络层）大批量刷掉秒拨死 IP
                survivors = validate_many(batch, max_workers=SHALLOW_WORKERS,
                                          fn=validate_shallow, should_stop=stop_probe)
                # 二级：只对少量幸存者做深校验（真票黄金请求），把昂贵请求量压下来
                keep = min(VALIDATE_MAX_PER_REFILL, ADD_MAX_PER_REFILL,
                           max(deficit, REFILL_MIN_BATCH))
                deep_todo = survivors[:keep]
                valid = validate_many(deep_todo, should_stop=stop_probe) if deep_todo else []
                prefiltered = True
            else:
                # 无深校验器（CLI 自检 / 铸票进程）：浅校验即可入池；deep 但 batch<=1 时走深校验
                valid = validate_many(batch, max_workers=SHALLOW_WORKERS,
                                      fn=None if deep else validate_shallow,
                                      should_stop=stop_probe)
                deep_todo = batch

            with self._lock:
                self._stats["fetched"] += len(tagged)
                self._stats["validated"] += len(valid)
                self._stats["rejected"] += len(batch) - len(valid)
                self._stats["refills"] += 1
                now2 = time.time()
                # ★ 入池限流：把「本批之后仍在途的量」折算进来，按 add_cap 卡住，
                #   绝不一次涌入一大批同龄 IP。
                still_pending = max(self._pending - len(batch), 0) / max(REFILL_OVERSAMPLE, 1.0)
                add_cap = min(
                    ADD_MAX_PER_REFILL,
                    max(int(round(SPARE_TARGET + ADD_MAX_PER_REFILL
                                  - self._fresh_count_locked(now2) - still_pending)), 0),
                )
                for raw in valid:
                    if added >= add_cap or len(self._avail) >= POOL_MAX:
                        break
                    if raw in self._avail or self._cooldown.get(raw, 0.0) > now2:
                        continue
                    self._avail.append(raw)
                    added += 1
                fresh = self._fresh_count_locked(now2)
        finally:
            # 减到「入池之后」再放，否则校验完成与入池之间有个空窗，并发的 refill 会
            # 把同一批 IP 的缺口再算一遍 → 又超拉。
            with self._lock:
                self._pending -= len(batch)
                self._validating.difference_update(batch)
        if stop_probe():
            return 0        # 收尾中途中断：不打统计行，否则会误导成「探了 N 个却通过 0」
        cut = f"/cap{add_cap}" if len(valid) > added else ""
        deep_seg = f" 深探{len(deep_todo)}" if prefiltered else ""
        _log(f"[代理池] 缺口{deficit} 取{len(tagged)} 探{len(batch)}{deep_seg} "
             f"通过{len(valid)} 入池{added}{cut} → 新鲜可用 {fresh}/{SPARE_TARGET}")
        return added

    def _prune_cooldown_locked(self) -> None:
        now = time.time()
        for raw in [k for k, v in self._cooldown.items() if v <= now]:
            del self._cooldown[raw]

    # ---- 取用 ----
    def acquire(self, exclude: Optional[Set[str]] = None,
                timeout: float = ACQUIRE_TIMEOUT) -> Optional[str]:
        """取一个可用 IP 并占用一个在途槽位；池空则边等边补拉，超时返回 None。"""
        if not self.enabled:
            return None
        exclude = exclude or set()
        deadline = time.time() + max(0.0, timeout)
        asked_refill = False
        while True:
            if self._stopping():
                # 收尾中：refill 已不再补拉，继续空等只会把 worker 卡满 ACQUIRE_TIMEOUT=6s，
                # 直接放手让调用方走无代理/失败路径。
                return None
            raw = self._pick(exclude)
            if raw is not None:
                return raw
            # 没有可用槽位：先尝试补拉（节流由 refill 内部保证），再短等
            if not asked_refill or self.available() < SPARE_LOW:
                self.refill()
                asked_refill = True
            if time.time() >= deadline:
                with self._lock:
                    self._stats["acquire_timeout"] += 1
                return None
            time.sleep(0.05)

    def _pick(self, exclude: Set[str]) -> Optional[str]:
        with self._lock:
            now = time.time()
            self._prune_cooldown_locked()
            self._reap_locked(now)          # ★ 派单前先收割，绝不把到期僵尸交给 worker
            if not self._avail:
                return None
            elig = [
                r for r in self._avail
                if r not in exclude
                and self._cooldown.get(r, 0.0) <= now
                and self._inflight.get(r, 0) < MAX_INFLIGHT_PER_IP
            ]
            if not elig:
                return None
            # ★ 低龄优先（见 DISPATCH_MAX_AGE 的复盘）：大响应必须有足够剩余寿命才跑得完。
            if DISPATCH_MAX_AGE > 0:
                young = [r for r in elig
                         if (now - self._born.get(r, now)) <= DISPATCH_MAX_AGE]
                if young:
                    elig = young
            n = len(elig)
            raw = elig[self._idx % n]            # 子集内轮转，摊薄每 IP 并发
            self._idx = (self._idx + 1) % n
            self._inflight[raw] = self._inflight.get(raw, 0) + 1
            self._stats["acquired"] += 1
            return raw

    def release(self, raw: Optional[str], ok: bool = True, status: int = 0,
                elapsed: float = -1.0) -> None:
        """归还在途槽位。``ok=False`` 时按 ``status`` **和 ``elapsed``** 冷却或摘除该 IP。

        status 约定：``>0`` = HTTP 状态码；``-1`` = 连接层失败（连不通/SSL 握手失败）；
        ``-2`` = 传输中途失败（已收到部分字节后 reset / 超时）。
        ``elapsed`` = 本次请求耗时（秒）；``<0`` = 调用方没传 → 退回旧行为（不判瞬时）。

        ★★ 瞬时零字节失败（``elapsed < DEAD_RESET_MAX_SECONDS`` 且 ``status<=0``）按供应商分流，
          因为两家的失效模型完全相反（实测数据见配置区 IP_TTL_APPLIES_TO）：
          juliangip = 秒拨 IP 撞上 66~69s 死亡悬崖，**永不恢复** → 一次即判死摘除，
                      不浪费 FLAKY_MAX 的抖动名额（旧版对它只短冷却，于是同一个死 IP 被
                      反复派出去，e2e8「其它(reset)」占到 30~58%）。
          ip-pool   = 隧道端口随机瞬死又**会复活**（Q4 里 IP#01 死一轮后连活 5 轮）→ 只短
                      冷却保留在队列，累计 ``INSTANT_FAIL_MAX`` 次才摘除。
        """
        if not raw:
            return
        with self._lock:
            c = self._inflight.get(raw, 0) - 1
            if c > 0:
                self._inflight[raw] = c
            else:
                self._inflight.pop(raw, None)
        if ok:
            with self._lock:
                self._flaky.pop(raw, None)   # 一次成功即清零，只惩罚「持续烂」的 IP
                self._fails.pop(raw, None)
            return
        if status == 541:
            self.penalize(raw, COOLDOWN_541, "HTTP 541")
            return
        if status <= 0 and 0.0 <= elapsed < DEAD_RESET_MAX_SECONDS:
            src = self._src.get(raw, "juliang")
            if src in IP_TTL_APPLIES_TO:
                with self._lock:
                    self._stats["dead_instant"] += 1
                self.penalize(raw, COOLDOWN_ERR,
                              f"status={status} 瞬时{elapsed:.2f}s 判死（{src} 已到期）")
                return
            with self._lock:
                n = self._fails.get(raw, 0) + 1
                self._fails[raw] = n
            if n >= INSTANT_FAIL_MAX:
                with self._lock:
                    self._stats["dead_instant"] += 1
                self.penalize(raw, COOLDOWN_ERR,
                              f"status={status} 累计瞬时失败{n}次（{src}）")
            else:
                self.penalize(raw, COOLDOWN_TRANSIENT,
                              f"status={status} 瞬时{elapsed:.2f}s {n}/{INSTANT_FAIL_MAX}（{src}）")
            return
        if status == -2:
            with self._lock:
                n = self._flaky.get(raw, 0) + 1
                self._flaky[raw] = n
                if n >= FLAKY_MAX:
                    self._stats["flaky_evicted"] += 1
            if n >= FLAKY_MAX:
                self.penalize(raw, COOLDOWN_ERR, f"连续抖动{n}次")
            else:
                self.penalize(raw, COOLDOWN_TRANSIENT, "传输中断")
        elif status in (407, 460) or status <= 0:
            self.penalize(raw, COOLDOWN_ERR, f"status={status}")

    def penalize(self, raw: str, seconds: float, reason: str = "") -> None:
        """把 IP 打入冷却。

        ★ 长冷却（541 / 连不通）= 这个秒拨 IP 已废，直接从轮转队列摘掉，靠 refill 换新 IP；
          短冷却（传输中断）= 只是带宽抖动，**保留在队列里**，冷却到期由
          :meth:`_prune_cooldown_locked` 自动恢复可用 —— 否则每次抖动都永久损失一个 IP，
          长跑下池子必然被磨光（实测 24 → 1）。
        """
        if not raw:
            return
        recoverable = seconds <= COOLDOWN_TRANSIENT
        with self._lock:
            self._cooldown[raw] = time.time() + max(0.0, seconds)
            if not recoverable:
                self._flaky.pop(raw, None)
                if raw in self._avail:
                    self._avail.remove(raw)
            if seconds >= COOLDOWN_541:
                key = "cooldown_541"
            elif recoverable:
                key = "cooldown_transient"
            else:
                key = "cooldown_err"
            self._stats[key] += 1
        _log(f"[代理池] 冷却 {raw} {seconds:.0f}s（{reason}"
             f"{'，可自动恢复' if recoverable else '，已摘除'}），剩余可用 {self.available()}")

    # ---- 观测 ----
    def available(self) -> int:
        """「新鲜 + 未冷却」的 IP 数（即真正能派出去的数量）。

        ★ 必须把已到期的算作不可用：旧实现只看 cooldown，于是年龄过了 IP_TTL 却仍躺在
          ``_avail`` 里的僵尸被当成可用 —— 后台巡检永远觉得池子够满而不补拉，worker 拿到
          的却全是必死 IP。e2e8 单轮 200 率只有 42~46% 就是这么来的。
        """
        with self._lock:
            now = time.time()
            self._prune_cooldown_locked()
            self._reap_locked(now)
            return self._fresh_count_locked(now)

    def snapshot(self) -> dict:
        with self._lock:
            now = time.time()
            self._prune_cooldown_locked()
            self._reap_locked(now)
            ages = [now - self._born.get(r, now) for r in self._avail]
            by_prov: Dict[str, int] = {}
            for r in self._avail:
                p = self._src.get(r, "juliang")
                by_prov[p] = by_prov.get(p, 0) + 1
            return {
                "enabled": self.enabled,
                "provider": PROXY_PROVIDER,
                "ip_ttl": IP_TTL,
                "ip_ttl_providers": sorted(IP_TTL_APPLIES_TO),
                "available": self._fresh_count_locked(now),
                "queued": len(self._avail),
                "by_provider": by_prov,
                "avg_age": round(sum(ages) / len(ages), 1) if ages else 0.0,
                "oldest_age": round(max(ages), 1) if ages else 0.0,
                "inflight": sum(self._inflight.values()),
                "cooling": len([1 for v in self._cooldown.values() if v > now]),
                "max_inflight_per_ip": MAX_INFLIGHT_PER_IP,
                "stats": dict(self._stats),
            }

    # ---- 后台补拉 ----
    def start(self, stop_event: Optional[threading.Event] = None) -> None:
        """预热并拉起后台补拉线程。

        :param stop_event: 调用方的停止标志（铸票进程传自己的 ``_stop``）。接进来后
            :meth:`_stopping` 会一并认它，于是 SIGTERM 能在 0.2s 内打断启动期预热，
            而不必等那批 50 路探测跑完（实测 16.84s，直接把爬虫侧 12s 死线吃穿）。
        """
        if not self.enabled or self._thread is not None:
            return
        if _SHUTDOWN:
            # 进程已进入收尾（见模块顶部 ★ 闩锁说明）：绝不再预热、不再拉起补拉线程。
            return
        self._ext_stop = stop_event
        self._stop.clear()
        if self._stopping():
            return                  # 停止请求抢在预热之前到达 → 一个探测都不发
        self.refill(force=True)
        if self._stopping():
            return
        self._thread = threading.Thread(target=self._loop, name="proxy-refill", daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        while not self._stopping():
            try:
                # ★ 无条件交给 refill 判断：缺口 <= 0 时它自己会立刻返回 0（不取数、不校验），
                #   而 available() 现在只算新鲜 IP，所以 TTL 摘除造成的缺口在这一轮就会暴露，
                #   不必等 worker acquire 空手才发现（那要白等 ACQUIRE_TIMEOUT=6s）。
                self.refill()
            except Exception as e:
                _log(f"[代理池] 巡检异常: {type(e).__name__}: {e}")
            self._stop.wait(REFILL_LOOP_INTERVAL)

    def stop(self) -> None:
        """置停止标志 + 静音日志，并限时等补拉线程退出。

        ``join`` 只给 2s：``_loop`` 每轮最多阻塞 ``REFILL_LOOP_INTERVAL=3s``，
        但 ``_stop.wait`` 会被 ``set()`` 立刻唤醒，而 ``refill`` 里的批量探测已被
        ``should_stop`` 变成 0.2s 粒度可中断，正常情况远早于 2s 就退出了。
        真没退干净也不继续等 —— 剩下的在途 HTTP worker 由 :func:`reap_stray_threads`
        在进程退出前限时兜底，绝不把它们留到解释器 finalizing（那会 SIGABRT）。
        """
        self._stop.set()
        _enter_shutdown()
        t, self._thread = self._thread, None
        if t is not None and t.is_alive():
            t.join(timeout=2.0)


# ---------------------------------------------------------------- 进程收尾
def stray_threads() -> List[str]:
    """除主线程外仍活着的线程名（收尾做完后这些都属于「残留」）。"""
    main = threading.main_thread()
    return [t.name for t in threading.enumerate()
            if t is not main and t is not threading.current_thread()]


def reap_stray_threads(code: int, grace: float = 2.0,
                       warn: Optional[Callable[[str], None]] = None) -> None:
    """收尾已做完但解释器退不出去时，跳过 atexit 直接终止进程。

    ★ 为什么需要：``concurrent.futures`` 注册了 atexit 钩子 ``_python_exit``，它会
      ``join()`` **所有** ThreadPoolExecutor 工作线程（daemon 也照 join 不误）。
      本模块的 :func:`validate_many` 为了不被慢探测拖住，刻意用
      ``shutdown(wait=False, cancel_futures=True)`` 放手在途 worker —— 代价就是这些
      worker（最多 ``SHALLOW_WORKERS=64`` 个，各自卡在 ``SHALLOW_TIMEOUT``/``VALIDATE_TIMEOUT``
      的 HTTP 上）会活到解释器退出，把 ``_python_exit`` 顶住几十秒。
      更糟的是它们若在 finalizing 阶段 ``print``，会触发 CPython 的
      ``Fatal Python error: _enter_buffered_busy`` → 进程被 SIGABRT（退出码 -6），
      把本该干净的 143 冲掉。实测两条都踩过。

    调用方在收尾链路（等在途任务、写最后一次心跳、``executor.shutdown``、打印退出统计）
    跑完之后调用本函数：先给残留线程 ``grace`` 秒自行收敛，收敛不了就 flush + ``os._exit``。
    进程立刻消失，退出码仍是干净的 ``code``，且不经过 atexit —— 此处已没有任何需要
    atexit 保护的资源。

    :param code: 期望的退出码（SIGTERM=143 / SIGINT=130 / 正常 0）。
    :param grace: 等残留线程收敛的上限秒数。
    :param warn: 告警输出函数（铸票进程传 ``_warn``，爬虫侧缺省走 stderr）。
    """
    if not stray_threads():
        return
    deadline = time.monotonic() + grace
    while time.monotonic() < deadline:
        if not stray_threads():
            return
        time.sleep(0.1)
    left = stray_threads()
    if not left:
        return
    shown = ",".join(left[:5]) + ("..." if len(left) > 5 else "")
    msg = ("[代理池] %d 个残留线程未在 %.1fs 内收敛（%s），跳过 atexit 直接终止进程"
           % (len(left), grace, shown))
    if warn is not None:
        warn(msg)
    else:
        print(msg, file=sys.stderr, flush=True)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


# ---------------------------------------------------------------- 单例
_POOL: Optional[ProxyPool] = None
_POOL_LOCK = threading.Lock()


def get_pool(enabled: Optional[bool] = None) -> ProxyPool:
    """进程内单例（铸票进程与爬虫进程各自持有一份，互不共享内存）。"""
    global _POOL
    with _POOL_LOCK:
        if _POOL is None:
            _POOL = ProxyPool(ENABLED if enabled is None else enabled)
        return _POOL


def acquire(exclude: Optional[Set[str]] = None, timeout: float = ACQUIRE_TIMEOUT) -> Optional[str]:
    return get_pool().acquire(exclude=exclude, timeout=timeout)


def release(raw: Optional[str], ok: bool = True, status: int = 0,
            elapsed: float = -1.0) -> None:
    get_pool().release(raw, ok=ok, status=status, elapsed=elapsed)


def penalize(raw: str, seconds: float, reason: str = "") -> None:
    get_pool().penalize(raw, seconds, reason)


def snapshot() -> dict:
    return get_pool().snapshot()


# ---------------------------------------------------------------- CLI 自检
def main(argv: Optional[List[str]] = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="代理池自检")
    ap.add_argument("--num", type=int, default=SPARE_TARGET, help="拉取数量")
    ap.add_argument("--no-validate", action="store_true", help="跳过连通性预验证")
    ap.add_argument("--mint", action="store_true",
                    help="顺带用代理铸一张票并 verify（端到端确认 IP 干净）")
    args = ap.parse_args(argv)

    global VALIDATE_ENABLED
    if args.no_validate:
        VALIDATE_ENABLED = False

    t0 = time.perf_counter()
    raws = fetch_proxies(args.num)
    valid = validate_many(raws)
    print(f"\n拉取 {len(raws)} 个，校验通过 {len(valid)} 个，用时 {time.perf_counter()-t0:.2f}s")
    print(f"可用: {valid}")

    if args.mint:
        from . import shield_mint as sm
        ok_n = 0
        for raw in valid[:3]:
            px = proxy_url(raw)
            tk = sm.mint_one(storefront="CN", proxy=px)
            if not tk:
                print(f"  {raw:24s} 铸票失败")
                continue
            v_ok, vst, _ = sm.verify_ticket(tk, proxy=px)
            ok_n += 1 if v_ok else 0
            print(f"  {raw:24s} risk={tk.get('risk_score')} ck={tk['id'][:8]} "
                  f"mint={tk.get('mint_seconds', 0):.2f}s verify={vst} ok={v_ok}")
        print(f"\n铸票+重放通过 {ok_n}/{min(3, len(valid))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
