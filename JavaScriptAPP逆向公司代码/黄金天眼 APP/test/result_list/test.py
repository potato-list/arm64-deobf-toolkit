import sys
import json
import time
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import requests
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ============ 接口配置 ============
# 1. 实时行情接口（旧版，需要 authorization 头）
REALTIME_URL = "https://fusiongoldnew.baoangold.com/fusiongoldapp-v1/invoke-v3/fusiongold$market24hr"
REALTIME_HEADERS = {
    "host": "fusiongoldnew.baoangold.com",
    "languagecode": "zh-cn",
    "x-price-delay": "0",
    "wsc": "2",
    "countrycode": "156",
    "routes": "fusiongold$market24hr",
    "content-type": "application/json",
    "environment": "sg",
    "accept": "*/*",
    "basicdata": "777,0,700,114,0,17865984027423559382,0",
}
REALTIME_BODY = {"symbols": ["AUS"]}

# 2. K线接口
KLINE_URL = "https://fusiongoldnew.baoangold.com/widget/api/v1/market/kline"
KLINE_HEADERS = {
    "Content-Type": "application/json; charset=UTF-8",
    "Accept": "application/json",
    "User-Agent": "okhttp/4.10.0",
}

# 3. 新实时行情接口（widget_ticker_24hr，无需授权）
WIDGET_URL = "https://fusiongoldnew.baoangold.com/widget/api/v1/market/widget_ticker_24hr"
WIDGET_HEADERS = {
    "Content-Type": "application/json; charset=UTF-8",
    "Accept": "application/json",
    "User-Agent": "okhttp/4.10.0",
}
WIDGET_BODY = {"categoryId": 0, "widgetType": 1}

# ========================================
#  重要：以下 period 是接口实际支持的值
#  已通过 _test_periods.py 实测验证
# ========================================
VALID_PERIODS = {
    "1m":  ("1分钟",   1440),   # 实测：返回 1440 条
    "5m":  ("5分钟",   576),    # 实测：返回 576 条
    "15m": ("15分钟",  201),    # 实测：返回 201 条
    "30m": ("30分钟",  201),    # 实测：返回 201 条
    "1h":  ("1小时",   201),    # 实测：返回 201 条
    "4h":  ("4小时",   360),    # 实测：返回 360 条
    "1d":  ("日线",    201),    # 实测：返回 201 条
}

OUTPUT_DIR = Path(__file__).parent / "黄金价格数据"
OUTPUT_DIR.mkdir(exist_ok=True)


# ============ 旧实时监控（fusiongold$market24hr） ============
def fetch_realtime() -> dict | None:
    try:
        headers = REALTIME_HEADERS.copy()
        headers["metadata"] = '{"starttime":' + str(int(time.time() * 1000)) + '}'
        resp = requests.post(REALTIME_URL, json=REALTIME_BODY, headers=headers, timeout=5, verify=False)
        data = resp.json()
        lst = (data.get("data", {}).get("fusiongold", {})
               .get("market24hr", {}).get("data", {}).get("list", []))
        if not lst:
            return None
        item = lst[0]
        return {
            "close": float(item.get("close_price", 0)),
            "high": float(item.get("high_price", 0)),
            "low": float(item.get("low_price", 0)),
            "open": float(item.get("open_price", 0)),
            "ask": float(item.get("ask", 0)),
            "bid": float(item.get("bid", 0)),
            "prev_close": float(item.get("prev_close_price", 0)),
        }
    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 获取实时行情失败: {e}")
        return None


def save_realtime_change(quote: dict, prev: dict | None, is_initial: bool, changed_fields: list = None):
    csv_file = OUTPUT_DIR / "aus_realtime_changes.csv"
    if not csv_file.exists():
        csv_file.write_text(
            "时间,类型,变化字段,最新价,卖一ask,买一bid,最高,最低,开盘,前收,涨跌额,涨跌幅,前值\n",
            encoding="utf-8-sig",
        )
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    change_type = "初始" if is_initial else "变化"
    fields = ",".join(changed_fields) if changed_fields else ""
    change_val = quote["close"] - quote["prev_close"]
    change_pct = change_val / quote["prev_close"] * 100 if quote["prev_close"] else 0
    prev_close_str = f"{prev['close']}" if prev else ""
    with open(csv_file, "a", encoding="utf-8-sig") as f:
        f.write(f"{now},{change_type},{fields},{quote['close']},{quote['ask']},"
                f"{quote['bid']},{quote['high']},{quote['low']},{quote['open']},"
                f"{quote['prev_close']},{round(change_val,2)},{round(change_pct,3)}%,"
                f"{prev_close_str}\n")


def run_monitor_old(interval: float = 0.3):
    """旧接口实时监控（fusiongold$market24hr）"""
    print("天眼金价(AUS) 实时监控模式（旧接口）")
    print(f"接口: {REALTIME_URL}")
    print(f"监控: close/ask/bid 变化")
    print(f"检测间隔: {interval}秒（Ctrl+C 停止）")
    print("=" * 60)
    last_quote = None
    print_count = 0
    try:
        while True:
            quote = fetch_realtime()
            if quote is None:
                time.sleep(interval)
                continue
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            change_val = quote["close"] - quote["prev_close"]
            change_pct = change_val / quote["prev_close"] * 100 if quote["prev_close"] else 0
            if last_quote is None:
                print(f"[初始] 时间：{current_time}  最新价：{quote['close']}")
                print(f"         高：{quote['high']}  低：{quote['low']}  开：{quote['open']}")
                print(f"         ask：{quote['ask']}  bid：{quote['bid']}  前收：{quote['prev_close']}")
                print(f"         涨跌额：{round(change_val, 2)}  涨跌幅：{round(change_pct, 3)}%")
                print("-" * 60)
                save_realtime_change(quote, None, is_initial=True)
                last_quote = quote
                print_count = 1
            else:
                changed = []
                if abs(quote["close"] - last_quote["close"]) > 0.001:
                    changed.append(f"收盘价({last_quote['close']}→{quote['close']})")
                if abs(quote["ask"] - last_quote["ask"]) > 0.001:
                    changed.append(f"卖一({last_quote['ask']}→{quote['ask']})")
                if abs(quote["bid"] - last_quote["bid"]) > 0.001:
                    changed.append(f"买一({last_quote['bid']}→{quote['bid']})")
                if changed:
                    print(f"[变化] 时间：{current_time}  {'  '.join(changed)}")
                    print(f"         最新价：{quote['close']}  卖一：{quote['ask']}  买一：{quote['bid']}")
                    print(f"         高：{quote['high']}  低：{quote['low']}  开：{quote['open']}")
                    print(f"         涨跌额：{round(change_val, 2)}  涨跌幅：{round(change_pct, 3)}%")
                    print("-" * 60)
                    save_realtime_change(quote, last_quote, is_initial=False, changed_fields=changed)
                    last_quote = quote
                    print_count += 1
            time.sleep(interval)
    except KeyboardInterrupt:
        print(f"\n已停止，共记录 {print_count} 次价格变化")
        print(f"数据保存: {OUTPUT_DIR / 'aus_realtime_changes.csv'}")


# ============ 新实时监控（widget_ticker_24hr） ============
def fetch_quote_widget() -> dict | None:
    """使用 widget_ticker_24hr 接口获取 AUS 行情"""
    try:
        resp = requests.post(WIDGET_URL, json=WIDGET_BODY, headers=WIDGET_HEADERS, timeout=10, verify=False)
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 200:
            return None
        for item in data.get("data", {}).get("list", []):
            if item.get("symbol") == "AUS":
                trend = item.get("price_trend", [])
                prices = [p["price"] for p in trend if "price" in p]
                close_price = float(item.get("close_price", 0))
                prev_close = float(item.get("prev_close", 0))
                return {
                    "close": close_price,
                    "high": max(prices) if prices else close_price,
                    "low": min(prices) if prices else close_price,
                    "open": prices[-1] if prices else close_price,
                    "prev_close": prev_close,
                    "change_str": item.get("change", ""),
                    "timestamp": item.get("timestamp", 0),
                }
        return None
    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 获取widget行情失败: {e}")
        return None


def save_change_widget(quote: dict, prev_price: float | None, is_initial: bool):
    """保存新接口的价格变化记录到 CSV"""
    csv_file = OUTPUT_DIR / "aus_price_changes.csv"
    if not csv_file.exists():
        csv_file.write_text(
            "时间,类型,最新价,最高,最低,开盘,前收,涨跌额,涨跌幅,前值\n",
            encoding="utf-8-sig",
        )
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    change_type = "初始" if is_initial else "变化"
    change_val = quote["close"] - quote["prev_close"]
    change_pct = change_val / quote["prev_close"] * 100 if quote["prev_close"] else 0
    prev_str = f"{prev_price}" if prev_price is not None else ""
    with open(csv_file, "a", encoding="utf-8-sig") as f:
        f.write(f"{now},{change_type},{quote['close']},{quote['high']},{quote['low']},"
                f"{quote['open']},{quote['prev_close']},{round(change_val,2)},"
                f"{round(change_pct,3)}%,{prev_str}\n")


def print_historical_minute_data(minutes=60):
    """打印最近 N 分钟的 1 分钟 K 线数据（用于历史分时预览）"""
    try:
        data = fetch_kline('1m', count=minutes)
        if not data:
            print("无法获取历史分时数据（返回为空）")
            return
        # 反转顺序，从旧到新
        data_rev = data[::-1]
        print("\n" + "=" * 60)
        print(f"  过去 {len(data_rev)} 分钟的分时数据（从旧到新）")
        print("=" * 60)
        for idx, item in enumerate(data_rev):
            # 时间格式化，只显示 月-日 时:分
            try:
                dt = datetime.strptime(item['time'], "%Y-%m-%d %H:%M")
            except ValueError:
                dt = datetime.strptime(item['time'], "%Y-%m-%d %H:%M:%S")
            time_str = dt.strftime("%m-%d %H:%M")
            price = item['close']
            if idx == 0:
                change = 0.0
                pct = 0.0
            else:
                prev_price = data_rev[idx-1]['close']
                change = price - prev_price
                pct = change / prev_price * 100 if prev_price else 0.0
            print(f"时间：{time_str}  最新价：{price:.2f}  涨跌额：{change:+.2f}  涨跌幅：{pct:+.2f}%")
        print("=" * 60 + "\n")
    except Exception as e:
        print(f"获取历史分时数据失败: {e}")


def run_monitor_widget(interval: float = 3):
    """新接口实时监控（widget_ticker_24hr）"""
    # 先打印过去1小时的历史分时数据（1分钟K线）
    print_historical_minute_data(minutes=60)

    print("天眼金价(AUS) 实时监控（widget接口）")
    print(f"接口: {WIDGET_URL}")
    print(f"监控: close 价格变化（无ask/bid）")
    print(f"检测间隔: {interval}秒（Ctrl+C 停止）")
    print("=" * 60)

    last_close = None
    print_count = 0

    try:
        while True:
            quote = fetch_quote_widget()
            if quote is None:
                time.sleep(interval)
                continue

            current_close = quote["close"]
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            change_val = current_close - quote["prev_close"]
            change_pct = change_val / quote["prev_close"] * 100 if quote["prev_close"] else 0

            if last_close is None:
                print(f"[初始] 时间：{current_time}  最新价：{current_close}")
                print(f"         高：{quote['high']}  低：{quote['low']}  开：{quote['open']}")
                print(f"         涨跌额：{round(change_val, 2)}  涨跌幅：{round(change_pct, 3)}%")
                print("-" * 50)
                save_change_widget(quote, None, is_initial=True)
                last_close = current_close
                print_count = 1
            elif abs(current_close - last_close) > 0.001:
                print(f"[变化] 时间：{current_time}  最新价：{current_close}  (前值：{last_close})")
                print(f"         高：{quote['high']}  低：{quote['low']}  开：{quote['open']}")
                print(f"         涨跌额：{round(change_val, 2)}  涨跌幅：{round(change_pct, 3)}%")
                print("-" * 50)
                save_change_widget(quote, last_close, is_initial=False)
                last_close = current_close
                print_count += 1

            time.sleep(interval)
    except KeyboardInterrupt:
        print(f"\n已停止，共记录 {print_count} 次价格变化")
        print(f"数据保存: {OUTPUT_DIR / 'aus_price_changes.csv'}")


# ============ K线获取部分 ============
def fetch_kline(period: str, count: int | None = None) -> list[dict]:
    """获取指定周期的K线数据（不传limit，让接口返回默认最大）"""
    if period not in VALID_PERIODS:
        raise ValueError(f"不支持的周期 '{period}'，实际支持: {list(VALID_PERIODS.keys())}")

    payload = {"symbol": "AUS", "period": period}
    resp = requests.post(KLINE_URL, json=payload, headers=KLINE_HEADERS, timeout=10, verify=False)
    data = resp.json()
    if data.get("code") != 200:
        raise ValueError(f"接口错误: code={data.get('code')} msg={data.get('msg')}")
    items = data.get("data", {}).get("list", [])

    results = []
    for item in items:
        ts = item.get("timestamp", 0)
        if period == "1d":
            time_str = datetime.fromtimestamp(ts / 1000).strftime("%Y-%m-%d")
        elif period in ("1h", "4h"):
            time_str = datetime.fromtimestamp(ts / 1000).strftime("%Y-%m-%d %H:00")
        else:
            time_str = datetime.fromtimestamp(ts / 1000).strftime("%Y-%m-%d %H:%M")
        o = float(item.get("open_price", 0))
        c = float(item.get("close_price", 0))
        h = float(item.get("high_price", 0))
        l = float(item.get("low_price", 0))
        change = c - o
        pct = change / o * 100 if o else 0
        results.append({
            "period": period,
            "period_cn": VALID_PERIODS[period][0],
            "time": time_str,
            "timestamp": ts,
            "open": o, "close": c, "high": h, "low": l,
            "change": round(change, 4),
            "change_pct": round(pct, 4),
            "direction": "涨" if change > 0 else ("跌" if change < 0 else "平"),
        })

    if count and len(results) > count:
        results = results[:count]

    # ==========新增：过滤掉当前还未走完的1分钟K线，等下一分钟才取上一分钟完整数据==========
    if period == "1m":
        now = datetime.now()
        finished = []
        for row in results:
            # 解析K线时间字符串
            kt = datetime.strptime(row["time"], "%Y-%m-%d %H:%M")
            # K线分钟 < 当前分钟 → 代表这根K已经走完闭合；等于当前分钟就丢弃，等下一轮再来拿
            if kt < now.replace(second=0, microsecond=0):
                finished.append(row)
        results = finished
    # ==================================================================================
    return results


def print_kline_table(kline_data: list[dict]):
    if not kline_data:
        print("无数据")
        return
    period_cn = kline_data[0]["period_cn"]
    print(f"\n{'='*70}")
    print(f"  天眼金价 (AUS) — {period_cn} K线  共 {len(kline_data)} 条")
    print(f"{'='*70}")
    header = f"{'时间':<20s} {'开盘':<10s} {'收盘':<10s} {'最高':<10s} {'最低':<10s} {'涨跌额':<10s} {'涨跌幅':<8s}"
    print(header)
    print("-" * 70)
    for d in kline_data:
        arrow = d["direction"]
        change_str = f"{arrow}{abs(d['change']):.3f}"
        print(f"{d['time']:<20s} {d['open']:<10.3f} {d['close']:<10.3f} "
              f"{d['high']:<10.3f} {d['low']:<10.3f} {change_str:<10s} {d['change_pct']:+.3f}%")
    print(f"{'='*70}\n")


def save_kline_to_csv(kline_data: list[dict], filename: str | None = None):
    if not kline_data:
        return
    period = kline_data[0]["period"]
    if filename is None:
        filename = f"aus_kline_{period}.csv"
    csv_file = OUTPUT_DIR / filename
    csv_file.write_text(
        "周期,周期_中文,时间,开盘,收盘,最高,最低,涨跌额,涨跌幅,方向\n",
        encoding="utf-8-sig",
    )
    with open(csv_file, "a", encoding="utf-8-sig") as f:
        for d in kline_data:
            f.write(f"{d['period']},{d['period_cn']},{d['time']},{d['open']},{d['close']},"
                    f"{d['high']},{d['low']},{d['change']},{d['change_pct']}%,{d['direction']}\n")
    print(f"    [CSV]  {csv_file}")


def save_kline_to_json(kline_data: list[dict], filename: str | None = None):
    if not kline_data:
        return
    period = kline_data[0]["period"]
    if filename is None:
        filename = f"aus_kline_{period}.json"
    json_file = OUTPUT_DIR / filename
    json.dump(kline_data, open(json_file, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"    [JSON] {json_file}")


# ============ 日线预览 ============
def print_kline_preview(period='1d', top=60, bottom=60):
    """打印指定周期K线的前 top 条和后 bottom 条（默认日线）"""
    try:
        data = fetch_kline(period=period, count=None)
        if not data:
            print("无日线数据")
            return
        total = len(data)
        print(f"\n{'='*80}")
        print(f"  {VALID_PERIODS[period][0]}K线预览（共 {total} 条）")
        print(f"{'='*80}")
        # 表头
        print(f"{'日期':<12s} {'开盘':<12s} {'收盘':<12s} {'最高':<12s} {'最低':<12s} {'涨跌额':<12s} {'涨跌幅':<10s}")
        print("-" * 80)

        # 前 top 条（最新）
        for item in data[:top]:
            d = item['time']
            o = item['open']
            c = item['close']
            h = item['high']
            l = item['low']
            change = item['change']
            pct = item['change_pct']
            arrow = item['direction']
            print(f'{d:<12s} {o:<12.2f} {c:<12.2f} {h:<12.2f} {l:<12.2f} {arrow}{abs(change):<10.2f} {pct:+.2f}%')

        if total > top + bottom:
            print("  ... 省略中间 ...")

        # 后 bottom 条（最早）
        for item in data[-bottom:]:
            d = item['time']
            o = item['open']
            c = item['close']
            h = item['high']
            l = item['low']
            change = item['change']
            pct = item['change_pct']
            arrow = item['direction']
            print(f'{d:<12s} {o:<12.2f} {c:<12.2f} {h:<12.2f} {l:<12.2f} {arrow}{abs(change):<10.2f} {pct:+.2f}%')

        print("=" * 80 + "\n")
    except Exception as e:
        print(f"预览日线失败: {e}")


# ============ 批量下载 ============
def run_batch_all():
    print("=" * 60)
    print("批量下载 全部周期 K线数据（AUS）")
    print(f"保存目录: {OUTPUT_DIR}")
    print("=" * 60)

    total = 0
    ok_periods = []
    fail_periods = []

    for period, (period_cn, expected) in VALID_PERIODS.items():
        print(f"\n>>> [{period}] {period_cn} ...")
        try:
            data = fetch_kline(period=period, count=None)
            if not data:
                print(f"    [警告] 返回 0 条，跳过")
                fail_periods.append(f"{period}(空)")
                continue
            print(f"    [OK] {len(data)} 条" + (f" (预期约 {expected})" if expected else ""))
            save_kline_to_csv(data)
            save_kline_to_json(data)
            total += len(data)
            ok_periods.append(f"{period}({len(data)})")
        except Exception as e:
            print(f"    [FAIL] {e}")
            fail_periods.append(f"{period}(ERR)")

    print("\n" + "=" * 60)
    print(f"完成！共 {len(ok_periods)} 个周期成功，{len(fail_periods)} 个失败")
    print(f"成功: {', '.join(ok_periods)}")
    if fail_periods:
        print(f"失败: {', '.join(fail_periods)}")
    print(f"总数据量: {total} 条")
    print(f"保存目录: {OUTPUT_DIR}")
    print("=" * 60)


# ============ 主函数（命令行参数） ============
def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="天眼金价(AUS)分时爬虫 — 实时监控 + 1m/5m/15m/30m/1h/4h/1d K线",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
使用示例:
  # 1. 默认运行：先显示日线预览，再批量下载全部K线，最后启动widget监控（含过去1小时历史分时）
  python 分时爬虫.py

  # 2. 只下载K线，不启动监控（仍会显示日线预览）
  python 分时爬虫.py --no-monitor

  # 3. 只看某个周期（打印表格 + 保存）
  python 分时爬虫.py --period 1m --count 30 --save-csv --save-json

  # 4. 实时监控（使用旧接口 fusiongold$market24hr）
  python 分时爬虫.py --monitor

  # 5. 仅启动widget监控（不下载K线，不预览，但会打印过去1小时分时）
  python 分时爬虫.py --monitor-widget

  接口实际支持的 period 列表 (已实测):
    1m  = 1分钟    (约1440条 / 最近1天)
    5m  = 5分钟    (约576条  / 最近2天)
    15m = 15分钟   (约201条  / 最近2天)
    30m = 30分钟   (约201条  / 最近4天)
    1h  = 1小时    (约201条  / 最近8天)
    4h  = 4小时    (约360条  / 最近2月)
    1d  = 日线     (约201条  / 最近7月)
"""
    )
    # 模式选择
    parser.add_argument("--all", action="store_true", help="批量下载全部7个周期K线（默认行为）")
    parser.add_argument("--monitor", action="store_true", help="使用旧接口实时监控（fusiongold$market24hr）")
    parser.add_argument("--monitor-widget", action="store_true", help="使用widget接口实时监控（默认会打印过去1小时分时）")
    parser.add_argument("--period", type=str, choices=VALID_PERIODS.keys(),
                        help=f"查看单个周期K线: {list(VALID_PERIODS.keys())}")
    parser.add_argument("--no-monitor", action="store_true", help="批量下载后不启动widget监控")
    parser.add_argument("--no-preview", action="store_true", help="不显示日线预览")

    # 实时监控参数
    parser.add_argument("--interval", type=float, default=3, help="监控检测间隔秒数（widget默认3秒，旧接口默认0.3秒）")

    # K线参数
    parser.add_argument("--count", type=int, default=None, help="只显示前N条（最新的N条），默认全部")
    parser.add_argument("--save-csv", action="store_true", help="保存为 CSV")
    parser.add_argument("--save-json", action="store_true", help="保存为 JSON")
    parser.add_argument("--no-print", action="store_true", help="不打印表格（只保存）")

    args = parser.parse_args()

    # —— 执行对应模式 ——
    if args.period:
        # 单个周期查询
        print(f"\n[查询] {VALID_PERIODS[args.period][0]} K线 ...")
        data = fetch_kline(period=args.period, count=args.count)
        if not args.no_print:
            print_kline_table(data)
        if args.save_csv:
            save_kline_to_csv(data)
        if args.save_json:
            save_kline_to_json(data)

    elif args.monitor:
        # 旧接口监控
        run_monitor_old(interval=args.interval if args.interval < 1 else 0.3)

    elif args.monitor_widget:
        # 仅widget监控（自带历史分时打印）
        run_monitor_widget(interval=args.interval)

    else:
        # 默认：先预览日线，再批量下载，最后启动widget监控（除非 --no-monitor）
        if not args.no_preview:
            print_kline_preview(period='1d', top=20, bottom=20)

        run_batch_all()

        if not args.no_monitor:
            print("\n" + "=" * 60)
            print("K线数据下载完成，自动启动实时监控（widget接口）")
            print("按 Ctrl+C 可停止监控\n")
            run_monitor_widget(interval=args.interval)


if __name__ == "__main__":
    main()