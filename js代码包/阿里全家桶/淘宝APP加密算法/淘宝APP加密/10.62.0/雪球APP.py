import csv
import json
import os
import re
import threading
import tkinter as tk
from dataclasses import dataclass
from datetime import datetime, timezone
from tkinter import filedialog, messagebox, ttk

import requests

try:
    from PIL import Image, ImageTk
except Exception:
    Image = None
    ImageTk = None

HEADERS = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
    "cache-control": "no-cache",
    "elastic-apm-traceparent": "00-4580783a214fcca6c9c41fca2a3797ed-503b8e2b2981ab40-01",
    "pragma": "no-cache",
    "priority": "u=1, i",
    "referer": "https://xueqiu.com/S/SH603711",
    "sec-ch-ua": '"Chromium";v="148", "Microsoft Edge";v="148", "Not/A)Brand";v="99"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-site",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36 Edg/148.0.0.0",
    "x-requested-with": "XMLHttpRequest"
}

COOKIES = {
    "cookiesu": "111772012734702",
    "smidV2": "20260225174520df78d3ec4d6f3d6183b2fdd402d4b06400cbad5202930a320",
    "device_id": "8b60fc3ffe83bf17ef0ce73752f22af9",
    "aliyungf_tc": "2a653f357d316348a530dade492157df372911fbfed5efdd7e2abf7b0716a556",
    "Hm_lvt_1db88642e346389874251b5a1eded6e3": "1778307327,1779954284",
    "HMACCOUNT": "C237E23E22266F59",
    "s": "ay11oeecd9",
    "xq_a_token": "0ba76e4033601e7738b35e55b3b529f32d32ee7c",
    "xqat": "0ba76e4033601e7738b35e55b3b529f32d32ee7c",
    "xq_r_token": "79c33d4a0303f841fa2865d4c7eba221f6e3c96b",
    "xq_id_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJ1aWQiOjQxMDUwNTg4NDUsImlzcyI6InVjIiwiZXhwIjoxNzgyNTUwODI4LCJjdG0iOjE3Nzk5NTg4Mjg0NTIsImNpZCI6ImQ5ZDBuNEFadXAifQ.S6V3AmsYnbnhZzUdOyYccgzl8bt9xnPSw3lzGQF6-kkrSwLDogqfd-m5-XWSEhIXXMX8ASQD7CxZiFSBCyy37ZrevwQ0DHhuwOBUXWPs00fEMLz3iMU8e7g01_LDIlAUhYELK12ZcI9u2YqsddVE8mJH4D1w6Rxp8lXpC4ib2aUCW5K60UCGRT6-y48FNLbwB2Aw6e-47pFbemrdcblkPuMtJJaopx5TMuZnkBi7UAK8-wxI5bzCHxMHOTw-xNHJilsgpBsAFNRfb_2CoC0P8_tocL3vNMU5b1Gf8cpA1q62dV5BzgO656cjUDJLW39qwBF1-vDhwRM5FPcAwJaU9Q",
    "xq_is_login": "1",
    "u": "4105058845",
    "bid": "f18721cf043abc58a501ce1785fd8bd6_mppa1lut",
    "Hm_lpvt_1db88642e346389874251b5a1eded6e3": "1779961055",
    ".thumbcache_f24b8bbe5a5934237bbc0eda20c1b6e7": "WTQjlzMuycrstslGUMNkwxtGyCrGcESxCCCPOEPYLvt0obaaSajD8WG/5Z8Rgh0E4RSnrdXU3dTCZhxKKML3Zw%3D%3D",
    "is_overseas": "0"
}

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "xq_output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


@dataclass
class Candle:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float


class XueQiuClient:
    @staticmethod
    def request_json(url: str, params: dict):
        try:
            resp = requests.get(url, headers=HEADERS, cookies=COOKIES, params=params, timeout=20)
            resp.raise_for_status()
            return resp.json()
        except:
            return None

    @classmethod
    def resolve_symbol(cls, name: str):
        name_clean = name.strip()
        if re.match(r'^(?:SH|SZ|HK)?\d{5,6}$', name_clean) or re.match(r'^[A-Z]{3,5}$', name_clean.upper()):
            return name_clean.upper(), None

        url = "https://xueqiu.com/query/v1/suggest_stock.json"
        data = cls.request_json(url, {"q": name_clean})
        if not data or "data" not in data:
            return None, None

        suggestions = data.get("data", [])
        if not suggestions:
            return None, None

        for item in suggestions:
            code = item.get("code", "").upper()
            if "购" in item.get("name", "") or "沽" in item.get("name", ""):
                continue
            if code:
                return code, {"list": suggestions}

        return suggestions[0].get("code", "").upper(), {"list": suggestions}

    @classmethod
    def get_quote(cls, symbol: str):
        return cls.request_json("https://stock.xueqiu.com/v5/stock/batch/quote.json", {"symbol": symbol})

    @classmethod
    def get_detail_quote(cls, symbol: str):
        """新增：个股全参数深度特异性详情接口，专门解决美港股核心高级财务指标缺失问题"""
        url = "https://stock.xueqiu.com/v5/stock/quote.json"
        return cls.request_json(url, {"symbol": symbol, "extend": "detail"})

    @classmethod
    def get_kline(cls, symbol: str, period: str = "day", count: int = 120):
        now = datetime.now(tz=timezone.utc)
        year_start_utc = datetime(now.year, 1, 1, tzinfo=timezone.utc)
        begin = int(year_start_utc.timestamp() * 1000)
        params = {
            "symbol": symbol,
            "begin": begin,
            "period": period,
            "type": "before",
            "count": count,
            "indicator": "kline",
        }
        data = cls.request_json("https://stock.xueqiu.com/v5/stock/chart/kline.json", params)
        if data and data.get("data", {}).get("column") and data.get("data", {}).get("item"):
            return data
        params["begin"] = int(now.timestamp() * 1000)
        return cls.request_json("https://stock.xueqiu.com/v5/stock/chart/kline.json", params)

    @classmethod
    def add_portfolio(cls, symbol: str):
        url = "https://stock.xueqiu.com/v5/stock/portfolio/stock/add.json"
        try:
            resp = requests.post(url, headers=HEADERS, cookies=COOKIES, data={"symbols": symbol}, timeout=15)
            return resp.status_code, resp.text
        except Exception as e:
            return 500, str(e)

    @classmethod
    def get_timeline(cls, symbol: str, count: int = 15, page: int = 1):
        url = "https://xueqiu.com/query/v1/symbol/search/status.json"
        params = {
            "count": str(count),
            "comment": "0",
            "symbol": symbol,
            "hl": "0",
            "source": "all",
            "sort": "",
            "page": str(page),
            "q": "",
            "type": "11"
        }
        return cls.request_json(url, params)

    @classmethod
    def get_user_portfolio(cls, user_id: int):
        list_url = "https://stock.xueqiu.com/v5/stock/portfolio/stock/list.json"
        raw_stocks_map = {}

        for cat in ["1", "2", "3"]:
            list_params = {"pid": "-1", "category": cat, "size": "1000", "uid": str(user_id)}
            res_data = cls.request_json(list_url, list_params)
            if res_data and "data" in res_data:
                stocks_list = res_data.get("data", {}).get("stocks", [])
                for s in stocks_list:
                    if s.get("symbol"):
                        raw_stocks_map[s.get("symbol")] = s.get("name", "--")

        if not raw_stocks_map:
            return []

        symbols = list(raw_stocks_map.keys())
        quote_url = "https://stock.xueqiu.com/v5/stock/batch/quote.json"
        quote_data = cls.request_json(quote_url, {"symbol": ",".join(symbols)})

        quote_items = quote_data.get("data", {}).get("items", []) if quote_data else []
        quote_map = {}
        for item in quote_items:
            q = item.get("quote", {})
            if q.get("symbol"):
                quote_map[q.get("symbol")] = q

        enriched_stocks = []
        for sym, name in raw_stocks_map.items():
            q = quote_map.get(sym, {})
            current_price = q.get("current", "--")
            percent = q.get("percent", "--")
            volume = q.get("volume", "--")
            market_cap = q.get("market_capital", "--")

            formatted_price = f"{current_price:.2f}" if isinstance(current_price, (int, float)) else "--"
            formatted_percent = f"{percent:+.2f}%" if isinstance(percent, (int, float)) else "--"

            if isinstance(volume, (int, float)):
                formatted_volume = f"{volume / 1e4:.2f}万手" if volume < 1e8 else f"{volume / 1e8:.2f}亿手"
            else:
                formatted_volume = "--"

            if isinstance(market_cap, (int, float)):
                formatted_market_cap = f"{market_cap / 1e8:.2f}亿"
            else:
                formatted_market_cap = "--"

            enriched_stocks.append({
                "symbol": sym,
                "name": name,
                "price": formatted_price,
                "percent": formatted_percent,
                "volume": formatted_volume,
                "market_cap": formatted_market_cap,
                "raw_quote": q
            })

        return enriched_stocks


class SnowballUI:
    def __init__(self, root):
        self.root = root
        self.root.title("雪球风格股票分析及社区+用户自选全行情链穿透系统")
        self.root.geometry("1600x980")
        self.root.minsize(1400, 860)
        self.root.configure(bg="#f3f4f6")

        self.name_var = tk.StringVar(value="英伟达")
        self.symbol_var = tk.StringVar(value="")
        self.period_var = tk.StringVar(value="day")
        self.count_var = tk.StringVar(value="120")
        self.status_var = tk.StringVar(value="准备就绪")
        self.price_var = tk.StringVar(value="--")
        self.change_var = tk.StringVar(value="--")
        self.market_var = tk.StringVar(value="--")
        self.subtitle_var = tk.StringVar(value="已成功融合双路由行情引擎（Batch+Detail Detail），全参数清洗装配完毕")
        self.output_var = tk.StringVar(value=OUTPUT_DIR)
        self.ma5_var = tk.StringVar(value="--")
        self.ma10_var = tk.StringVar(value="--")
        self.ma20_var = tk.StringVar(value="--")

        self.add_portfolio_var = tk.BooleanVar(value=False)

        self.candles = []
        self.search_data = None
        self.quote_data = None
        self.detail_quote_data = None  # 个股详情数据容器
        self.kline_data = None
        self.timeline_data = None
        self.chart_items = []

        self.current_page = "公司概况"
        self.pages = {}

        self._build_layout()
        self._bind_events()

    def _build_layout(self):
        self.sidebar = tk.Frame(self.root, bg="#1f2937", width=210)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        tk.Label(self.sidebar, text="雪球", bg="#1f2937", fg="white", font=("Microsoft YaHei", 20, "bold")).pack(
            anchor="w", padx=18, pady=(18, 4))
        tk.Label(self.sidebar, text="跨国资产穿透系统", bg="#1f2937", fg="#cbd5e1", font=("Microsoft YaHei", 10)).pack(
            anchor="w", padx=18, pady=(0, 12))

        menu_items = ["公司概况", "估值分析", "K线图", "社区讨论", "设置"]
        for text in menu_items:
            item = tk.Label(self.sidebar, text=text, bg="#1f2937", fg="#e5e7eb", font=("Microsoft YaHei", 11),
                            anchor="w", padx=18, pady=10)
            item.pack(fill="x", padx=8, pady=2)
            item.bind("<Enter>", lambda e, w=item: w.configure(bg="#374151"))
            item.bind("<Leave>", lambda e, w=item: w.configure(bg="#1f2937"))
            item.bind("<Button-1>", lambda e, page=text: self.switch_page(page))

        self.main = tk.Frame(self.root, bg="#f3f4f6")
        self.main.pack(side="left", fill="both", expand=True)

        top_wrap = tk.Frame(self.main, bg="#f3f4f6", padx=14, pady=10)
        top_wrap.pack(fill="x")
        top = tk.Frame(top_wrap, bg="#ffffff", highlightbackground="#dbe2ea", highlightthickness=1)
        top.pack(fill="x")

        tk.Label(top, text="股票名称", bg="#ffffff", fg="#111827", font=("Microsoft YaHei", 10)).grid(row=0, column=0,
                                                                                                      padx=(14, 6),
                                                                                                      pady=12,
                                                                                                      sticky="w")
        ttk.Entry(top, textvariable=self.name_var, width=14).grid(row=0, column=1, padx=(0, 8), pady=12)
        ttk.Button(top, text="解析代码", command=self.on_resolve_symbol).grid(row=0, column=2, padx=6, pady=12)
        tk.Label(top, text="代码", bg="#ffffff").grid(row=0, column=3, padx=(16, 4), pady=12)
        ttk.Entry(top, textvariable=self.symbol_var, width=10, state="readonly").grid(row=0, column=4, padx=4, pady=12)
        tk.Label(top, text="周期", bg="#ffffff").grid(row=0, column=5, padx=(16, 4), pady=12)
        ttk.Combobox(top, textvariable=self.period_var,
                     values=["day", "week", "month", "1m", "5m", "15m", "30m", "60m"], width=8, state="readonly").grid(
            row=0, column=6, padx=4, pady=12)
        tk.Label(top, text="数量", bg="#ffffff").grid(row=0, column=7, padx=(16, 4), pady=12)
        ttk.Entry(top, textvariable=self.count_var, width=6).grid(row=0, column=8, padx=4, pady=12)

        ttk.Checkbutton(top, text="自动加入自选", variable=self.add_portfolio_var).grid(row=0, column=9, padx=(16, 4),
                                                                                        pady=12)

        ttk.Button(top, text="开始抓取", command=self.on_fetch).grid(row=0, column=10, padx=(12, 6), pady=12)
        ttk.Button(top, text="保存目录", command=self.choose_dir).grid(row=0, column=11, padx=6, pady=12)

        self.page_container = tk.Frame(self.main, bg="#f3f4f6")
        self.page_container.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        self._build_company_overview_page()
        self._build_valuation_page()
        self._build_kline_page()
        self._build_timeline_page()
        self._build_settings_page()

        bottom = tk.Frame(self.main, bg="#f3f4f6")
        bottom.pack(fill="x", padx=14, pady=(0, 10))
        tk.Label(bottom, text="保存目录：", bg="#f3f4f6", fg="#111827").pack(side="left")
        tk.Label(bottom, textvariable=self.output_var, bg="#f3f4f6", fg="#2563eb").pack(side="left")

        self.switch_page("公司概况")

    def _build_company_overview_page(self):
        page = tk.Frame(self.page_container, bg="#f3f4f6")
        self.pages["公司概况"] = page

        card = tk.Frame(page, bg="#ffffff", highlightbackground="#dbe2ea", highlightthickness=1)
        card.pack(fill="both", expand=True)

        header = tk.Frame(card, bg="#ffffff")
        header.pack(fill="x")
        tk.Label(header, text="股票概况", bg="#ffffff", fg="#111827", font=("Microsoft YaHei", 12, "bold")).pack(
            anchor="w", padx=16, pady=(10, 4))
        tk.Label(header, textvariable=self.subtitle_var, bg="#ffffff", fg="#6b7280", font=("Microsoft YaHei", 10)).pack(
            anchor="w", padx=16, pady=(0, 8))

        title_row = tk.Frame(header, bg="#ffffff")
        title_row.pack(fill="x", padx=16, pady=(0, 10))
        tk.Label(title_row, textvariable=self.symbol_var, bg="#ffffff", fg="#111827",
                 font=("Microsoft YaHei", 18, "bold")).pack(side="left")
        tk.Label(title_row, textvariable=self.price_var, bg="#ffffff", fg="#16a34a",
                 font=("Microsoft YaHei", 18, "bold")).pack(side="left", padx=(14, 10))
        tk.Label(title_row, textvariable=self.change_var, bg="#ffffff", fg="#16a34a",
                 font=("Microsoft YaHei", 18, "bold")).pack(side="left")
        self.company_name_label = tk.Label(title_row, text="", bg="#ffffff", fg="#6b7280", font=("Microsoft YaHei", 12))
        self.company_name_label.pack(side="left", padx=(12, 0))

        metrics = tk.Frame(header, bg="#ffffff")
        metrics.pack(fill="x", padx=12, pady=(0, 12))
        self._metric_box(metrics, "现价", self.price_var, 0)
        self._metric_box(metrics, "涨跌幅", self.change_var, 1)
        self._metric_box(metrics, "市值", self.market_var, 2)
        self._metric_box(metrics, "状态", self.status_var, 3)

        ma_row = tk.Frame(header, bg="#ffffff")
        ma_row.pack(fill="x", padx=16, pady=(0, 12))
        tk.Label(ma_row, text="MA5", bg="#ffffff", fg="#ef4444").pack(side="left", padx=(0, 6))
        tk.Label(ma_row, textvariable=self.ma5_var, bg="#ffffff", fg="#111827").pack(side="left", padx=(0, 18))
        tk.Label(ma_row, text="MA10", bg="#ffffff", fg="#3b82f6").pack(side="left", padx=(0, 6))
        tk.Label(ma_row, textvariable=self.ma10_var, bg="#ffffff", fg="#111827").pack(side="left", padx=(0, 18))
        tk.Label(ma_row, text="MA20", bg="#ffffff", fg="#10b981").pack(side="left", padx=(0, 6))
        tk.Label(ma_row, textvariable=self.ma20_var, bg="#ffffff", fg="#111827").pack(side="left", padx=(0, 18))

        body = tk.Frame(card, bg="#f3f4f6")
        body.pack(fill="both", expand=True, pady=(12, 0))

        left = tk.Frame(body, bg="#f3f4f6")
        left.pack(side="left", fill="both", expand=True)
        self.detail_panel = tk.Frame(left, bg="#ffffff", highlightbackground="#dbe2ea", highlightthickness=1)
        self.detail_panel.pack(fill="both", expand=True, padx=(0, 12))

        self.detail_grid = tk.Frame(self.detail_panel, bg="#ffffff")
        self.detail_grid.pack(fill="both", expand=True, padx=14, pady=14)
        self.detail_fields = {}
        detail_titles = [
            ("最高", "high"), ("最低", "low"), ("今开", "open"), ("昨收", "prev_close"),
            ("涨停", "limit_up"), ("跌停", "limit_down"), ("成交量", "volume"), ("成交额", "amount"),
            ("量比", "volume_ratio"), ("换手", "turnover_rate"), ("振幅", "amplitude"), ("委比", "order_ratio"),
            ("每股收益", "eps"), ("每股净资产", "navps"), ("市盈率(TTM)", "pe_ttm"), ("市盈率(静态)", "pe"),
            ("市净率", "pb"), ("市销率", "ps"), ("总股本", "total_shares"), ("流通股", "float_shares"),
            ("注册制", "registration"), ("货币单位", "currency"),
            ("52周最高", "week_high_52"), ("52周最低", "week_low_52"), ("状态", "state"),
        ]
        for i, (title, key) in enumerate(detail_titles):
            r, c = divmod(i, 4)
            cell = tk.Frame(self.detail_grid, bg="#f8fafc", highlightbackground="#e5e7eb", highlightthickness=1)
            cell.grid(row=r, column=c, sticky="nsew", padx=6, pady=6)
            cell.grid_propagate(False)
            cell.configure(height=56)
            tk.Label(cell, text=title, bg="#f8fafc", fg="#6b7280", font=("Microsoft YaHei", 9)).pack(anchor="w",
                                                                                                     padx=10,
                                                                                                     pady=(7, 0))
            var = tk.StringVar(value="--")
            tk.Label(cell, textvariable=var, bg="#f8fafc", fg="#111827", font=("Microsoft YaHei", 11, "bold")).pack(
                anchor="w", padx=10, pady=(1, 0))
            self.detail_fields[key] = var
            self.detail_grid.grid_columnconfigure(c, weight=1)

        self.right_panel = tk.Frame(body, bg="#f3f4f6", width=330)
        self.right_panel.pack(side="right", fill="y")
        self.right_panel.pack_propagate(False)

        profile_card = tk.Frame(self.right_panel, bg="#ffffff", highlightbackground="#dbe2ea", highlightthickness=1)
        profile_card.pack(fill="both", expand=True)

        tk.Label(profile_card, text="公司概况", bg="#ffffff", fg="#111827", font=("Microsoft YaHei", 12, "bold")).pack(
            anchor="w", padx=12, pady=(12, 6))
        self.profile_text = tk.Text(profile_card, height=8, wrap="word", bg="#f9fafb", relief="flat")
        self.profile_text.pack(fill="x", padx=12, pady=(0, 10))

        tk.Label(profile_card, text="业务", bg="#ffffff", fg="#111827", font=("Microsoft YaHei", 12, "bold")).pack(
            anchor="w", padx=12, pady=(0, 6))
        self.business_text = tk.Text(profile_card, height=6, wrap="word", bg="#f9fafb", relief="flat")
        self.business_text.pack(fill="x", padx=12, pady=(0, 10))

        tk.Label(profile_card, text="日志", bg="#ffffff", fg="#111827", font=("Microsoft YaHei", 12, "bold")).pack(
            anchor="w", padx=12, pady=(0, 6))
        self.log_text = tk.Text(profile_card, height=12, wrap="word", bg="#0f172a", fg="#e2e8f0",
                                insertbackground="white", relief="flat")
        self.log_text.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    def _build_valuation_page(self):
        page = tk.Frame(self.page_container, bg="#f3f4f6")
        self.pages["估值分析"] = page
        card = tk.Frame(page, bg="#ffffff", highlightbackground="#dbe2ea", highlightthickness=1)
        card.pack(fill="both", expand=True)
        tk.Label(card, text="估值分析", bg="#ffffff", fg="#111827", font=("Microsoft YaHei", 14, "bold")).pack(
            anchor="w", padx=16, pady=16)
        self.valuation_text = tk.Text(card, wrap="word", bg="#f9fafb", relief="flat")
        self.valuation_text.pack(fill="both", expand=True, padx=16, pady=16)

    def _build_kline_page(self):
        page = tk.Frame(self.page_container, bg="#f3f4f6")
        self.pages["K线图"] = page
        card = tk.Frame(page, bg="#ffffff", highlightbackground="#dbe2ea", highlightthickness=1)
        card.pack(fill="both", expand=True)
        self.chart_canvas = tk.Canvas(card, bg="white", highlightthickness=0)
        self.chart_canvas.pack(fill="both", expand=True)

    def _build_timeline_page(self):
        page = tk.Frame(self.page_container, bg="#f3f4f6")
        self.pages["社区讨论"] = page

        main_card = tk.Frame(page, bg="#ffffff", highlightbackground="#dbe2ea", highlightthickness=1)
        main_card.pack(fill="both", expand=True)

        top_bar = tk.Frame(main_card, bg="#ffffff", padx=16, pady=12)
        top_bar.pack(fill="x")
        tk.Label(top_bar, text="雪球社区流 & 用户公开自选全市场持仓监控", bg="#ffffff", fg="#111827",
                 font=("Microsoft YaHei", 14, "bold")).pack(side="left")
        self.community_status_label = tk.Label(top_bar, text="暂无数据", bg="#ffffff", fg="#6b7280",
                                               font=("Microsoft YaHei", 10))
        self.community_status_label.pack(side="left", padx=15, pady=4)

        horiz_paned = ttk.Panedwindow(main_card, orient="horizontal")
        horiz_paned.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        left_area = tk.Frame(horiz_paned, bg="#ffffff")
        horiz_paned.add(left_area, weight=4)

        vert_paned = ttk.Panedwindow(left_area, orient="vertical")
        vert_paned.pack(fill="both", expand=True)

        list_frame = tk.Frame(vert_paned, bg="#ffffff")
        columns = ("author", "text_summary", "time")
        self.timeline_tree = ttk.Treeview(list_frame, columns=columns, show="headings", selectmode="browse")
        self.timeline_tree.heading("author", text="发帖用户")
        self.timeline_tree.heading("text_summary", text="讨论文本摘要")
        self.timeline_tree.heading("time", text="时间")

        self.timeline_tree.column("author", width=110, anchor="w")
        self.timeline_tree.column("text_summary", width=420, anchor="w")
        self.timeline_tree.column("time", width=100, anchor="center")

        tree_scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.timeline_tree.yview)
        self.timeline_tree.configure(yscrollcommand=tree_scroll.set)
        self.timeline_tree.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="right", fill="y")
        vert_paned.add(list_frame, weight=3)

        post_detail_frame = tk.Frame(vert_paned, bg="#ffffff")
        self.post_detail_text = tk.Text(post_detail_frame, wrap="word", bg="#f8fafc", fg="#1e293b",
                                        font=("Consolas", 10), relief="flat")
        detail_scroll = ttk.Scrollbar(post_detail_frame, orient="vertical", command=self.post_detail_text.yview)
        self.post_detail_text.configure(yscrollcommand=detail_scroll.set)
        self.post_detail_text.pack(side="left", fill="both", expand=True)
        detail_scroll.pack(side="right", fill="y")
        vert_paned.add(post_detail_frame, weight=2)

        right_portfolio_area = tk.Frame(horiz_paned, bg="#ffffff", highlightbackground="#e5e7eb", highlightthickness=1)
        horiz_paned.add(right_portfolio_area, weight=5)

        tk.Label(right_portfolio_area, text="该用户的自选股实时持仓全行情", bg="#f1f5f9", fg="#0f172a",
                 font=("Microsoft YaHei", 10, "bold"), pady=6).pack(fill="x")

        p_columns = ("p_name_symbol", "p_price", "p_percent", "p_volume", "p_market_cap")
        self.portfolio_tree = ttk.Treeview(right_portfolio_area, columns=p_columns, show="headings", selectmode="none")

        self.portfolio_tree.heading("p_name_symbol", text="名称 / 代码")
        self.portfolio_tree.heading("p_price", text="最新价/净值")
        self.portfolio_tree.heading("p_percent", text="涨跌幅")
        self.portfolio_tree.heading("p_volume", text="成交量")
        self.portfolio_tree.heading("p_market_cap", text="总市值")

        self.portfolio_tree.column("p_name_symbol", width=140, anchor="w")
        self.portfolio_tree.column("p_price", width=95, anchor="e")
        self.portfolio_tree.column("p_percent", width=95, anchor="e")
        self.portfolio_tree.column("p_volume", width=105, anchor="e")
        self.portfolio_tree.column("p_market_cap", width=115, anchor="e")

        self.portfolio_tree.tag_configure("red", foreground="#dc2626")
        self.portfolio_tree.tag_configure("green", foreground="#16a34a")
        self.portfolio_tree.tag_configure("normal", foreground="#111827")

        p_scroll = ttk.Scrollbar(right_portfolio_area, orient="vertical", command=self.portfolio_tree.yview)
        self.portfolio_tree.configure(yscrollcommand=p_scroll.set)
        self.portfolio_tree.pack(side="left", fill="both", expand=True)
        p_scroll.pack(side="right", fill="y")

        self.timeline_tree.bind("<<TreeviewSelect>>", self.on_timeline_select)

    def _build_settings_page(self):
        page = tk.Frame(self.page_container, bg="#f3f4f6")
        self.pages["设置"] = page
        card = tk.Frame(page, bg="#ffffff", highlightbackground="#dbe2ea", highlightthickness=1)
        card.pack(fill="both", expand=True)
        tk.Label(card, text="设置", bg="#ffffff", fg="#111827", font=("Microsoft YaHei", 14, "bold")).pack(anchor="w",
                                                                                                           padx=16,
                                                                                                           pady=16)
        tk.Label(card, text="保存目录:", bg="#ffffff").pack(anchor="w", padx=16, pady=4)
        tk.Label(card, textvariable=self.output_var, bg="#ffffff", fg="#2563eb").pack(anchor="w", padx=16, pady=4)
        ttk.Button(card, text="更改保存目录", command=self.choose_dir).pack(anchor="w", padx=16, pady=10)
        tk.Label(card, text="Cookies设置:", bg="#ffffff").pack(anchor="w", padx=16, pady=10)
        self.cookies_text = tk.Text(card, height=10, wrap="word", bg="#f9fafb", relief="flat")
        self.cookies_text.pack(fill="x", padx=16, pady=4)
        self.cookies_text.insert("end", json.dumps(COOKIES, indent=2))

    def switch_page(self, page_name):
        self.current_page = page_name
        for page in self.pages.values():
            page.pack_forget()
        if page_name in self.pages:
            self.pages[page_name].pack(fill="both", expand=True)

    def _metric_box(self, parent, title, var, col):
        box = tk.Frame(parent, bg="#f8fafc", highlightbackground="#e5e7eb", highlightthickness=1, height=64)
        box.grid(row=0, column=col, padx=8, sticky="nsew")
        box.grid_propagate(False)
        tk.Label(box, text=title, bg="#f8fafc", fg="#6b7280", font=("Microsoft YaHei", 9)).pack(anchor="w", padx=12,
                                                                                                pady=(8, 0))
        tk.Label(box, textvariable=var, bg="#f8fafc", fg="#111827", font=("Microsoft YaHei", 14, "bold")).pack(
            anchor="w", padx=12, pady=(2, 0))
        parent.grid_columnconfigure(col, weight=1)

    def _bind_events(self):
        self.chart_canvas.bind("<Motion>", self.on_chart_motion)
        self.chart_canvas.bind("<Leave>", self.on_chart_leave)

    def log(self, text):
        self.log_text.insert("end", text + "\n")
        self.log_text.see("end")
        self.root.update_idletasks()

    def set_text(self, widget, text):
        widget.delete("1.0", "end")
        widget.insert("end", text or "")

    def choose_dir(self):
        global OUTPUT_DIR
        d = filedialog.askdirectory(initialdir=OUTPUT_DIR)
        if d:
            OUTPUT_DIR = d
            os.makedirs(OUTPUT_DIR, exist_ok=True)
            self.output_var.set(OUTPUT_DIR)

    def on_resolve_symbol(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showerror("错误", "请输入股票名称")
            return
        try:
            symbol, _ = XueQiuClient.resolve_symbol(name)
            if not symbol:
                messagebox.showwarning("提示", f"没有找到 {name} 对应的股票代码")
                return
            self.symbol_var.set(symbol)
            self.status_var.set("已解析")
            self.log(f"名称 {name} -> {symbol}")
        except Exception as e:
            messagebox.showerror("错误", f"解析失败: {e}")

    def on_fetch(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showerror("错误", "请输入股票名称")
            return
        try:
            count = int(self.count_var.get())
        except ValueError:
            messagebox.showerror("错误", "数量必须是整数")
            return
        self.status_var.set("解析中...")
        self.log(f"开始全面抓取 {name} 数据及社区用户链...")

        should_add = self.add_portfolio_var.get()
        threading.Thread(target=self.fetch_worker, args=(name, count, should_add), daemon=True).start()

    def fetch_worker(self, name, count, should_add):
        try:
            symbol, search_data = XueQiuClient.resolve_symbol(name)
            if not symbol:
                self.root.after(0, self.finish_err, f"没有找到 {name} 对应的股票代码")
                return

            if should_add:
                self.log(f"正在将 {symbol} 加进自选股...")
                status_code, resp_text = XueQiuClient.add_portfolio(symbol)
                self.log(f"自选响应: {status_code}")

            # 核心改进：双通道接口链式并发调取
            quote_data = XueQiuClient.get_quote(symbol)
            detail_quote_data = XueQiuClient.get_detail_quote(symbol)  # 专门补完美港股深度核心指标

            kline_data = XueQiuClient.get_kline(symbol, period=self.period_var.get(), count=count)
            timeline_data = XueQiuClient.get_timeline(symbol, count=30, page=1)

            self.search_data = search_data
            self.quote_data = quote_data
            self.detail_quote_data = detail_quote_data
            self.timeline_data = timeline_data
            self.candles = self.parse_kline(kline_data)

            self.save_json(f"{symbol}_quote.json", quote_data)
            self.save_json(f"{symbol}_detail_quote.json", detail_quote_data)
            self.save_json(f"{symbol}_timeline.json", timeline_data)
            self.save_kline_csv(symbol, kline_data)

            self.root.after(0, self.symbol_var.set, symbol)
            self.root.after(0, self.apply_quote)
            self.root.after(0, self.apply_profile)
            self.root.after(0, self.redraw_chart)
            self.root.after(0, self.apply_valuation)
            self.root.after(0, self.apply_timeline)

            self.root.after(0, self.finish_ok, symbol, "", "", "")
        except Exception as e:
            self.root.after(0, self.finish_err, str(e))

    def save_json(self, filename, data):
        if not data:
            return ""
        path = os.path.join(OUTPUT_DIR, filename)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return path

    def save_kline_csv(self, symbol, data):
        if not data:
            return None
        columns = data.get("data", {}).get("column", [])
        items = data.get("data", {}).get("item", [])
        if not columns or not items:
            return None
        path = os.path.join(OUTPUT_DIR, f"{symbol}_kline.csv")
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(columns)
            writer.writerows(items)
        return path

    def apply_quote(self):
        items = self.quote_data.get("data", {}).get("items", []) if self.quote_data else []
        raw_data = items[0] if items else {}
        quote = raw_data.get("quote", {})

        name = quote.get("name", self.name_var.get())
        symbol = quote.get("symbol", self.symbol_var.get())
        self.symbol_var.set(symbol)
        self.name_var.set(name)
        if hasattr(self, "company_name_label"):
            self.company_name_label.config(text=f"{name}({symbol})")

        current = quote.get("current")
        self.price_var.set(f"{current:.2f}" if isinstance(current, (int, float)) else "--")
        percent = quote.get("percent")
        self.change_var.set(f"{percent:+.2f}%" if isinstance(percent, (int, float)) else "--")
        mv = quote.get("market_capital")
        self.market_var.set(f"{mv / 1e8:.2f}亿" if isinstance(mv, (int, float)) else "--")
        self.subtitle_var.set(
            f"开盘 {quote.get('open', '--')}  最高 {quote.get('high', '--')}  最低 {quote.get('low', '--')}  成交量 {quote.get('volume', '--')}"
        )

        # 将基础盘口包和全功能深度包混合组装在一起，传入数据分流清洗器
        merged_raw = {"quote": quote, "market": raw_data.get("market", {}), "others": raw_data.get("others", {})}
        if self.detail_quote_data and "data" in self.detail_quote_data:
            d_quote = self.detail_quote_data.get("data", {}).get("quote", {})
            d_others = self.detail_quote_data.get("data", {}).get("others", {})
            merged_raw["quote"].update(d_quote)
            merged_raw["others"].update(d_others)

        self._fill_detail_fields(merged_raw)
        self._update_ma_labels()

    def _fill_detail_fields(self, merged_raw):
        """核心重构：无线跨节点深度探针清洗引擎"""
        quote = merged_raw.get("quote", {})
        market = merged_raw.get("market", {})
        others = merged_raw.get("others", {})

        # 直接配置多路由字典搜寻探针（完美覆盖雪球 A股/港股/美股/衍生品 的全部不规则键值）
        probe_map = {
            "high": [quote.get("high"), market.get("high")],
            "low": [quote.get("low"), market.get("low")],
            "open": [quote.get("open"), market.get("open")],
            "prev_close": [quote.get("prev_close"), market.get("prev_close")],
            "limit_up": [quote.get("limit_up")],
            "limit_down": [quote.get("limit_down")],
            "volume": [quote.get("volume"), market.get("volume")],
            "amount": [quote.get("amount"), market.get("amount")],
            "volume_ratio": [quote.get("volume_ratio"), others.get("volume_ratio")],
            "turnover_rate": [quote.get("turnover_rate"), others.get("turnover_rate")],
            "amplitude": [quote.get("amplitude"), others.get("amplitude")],
            "order_ratio": [quote.get("order_ratio")],
            "eps": [quote.get("net_profit_per_share"), others.get("net_profit_per_share"), quote.get("eps"),
                    others.get("eps")],
            "navps": [quote.get("net_asset_per_share"), others.get("net_asset_per_share"), quote.get("navps"),
                      others.get("navps")],
            "pe_ttm": [quote.get("pe_ttm"), others.get("pe_ttm")],
            "pe": [quote.get("pe"), others.get("pe_static"), others.get("pe_lyr")],
            "pb": [quote.get("pb"), others.get("pb")],
            "ps": [quote.get("ps"), others.get("ps")],
            "total_shares": [quote.get("total_shares"), others.get("total_shares")],
            "float_shares": [quote.get("float_shares"), others.get("float_shares")],
            "registration": [quote.get("registration")],
            "currency": [quote.get("currency"), quote.get("currency_unit")],
            "week_high_52": [quote.get("high52week"), others.get("high52week"), quote.get("week_high_52")],
            "week_low_52": [quote.get("low52week"), others.get("low52week"), quote.get("week_low_52")],
            "state": [quote.get("state")]
        }

        cleaned_metrics = {}
        for target_key, probe_list in probe_map.items():
            final_val = "--"
            for val in probe_list:
                if val is not None and val != "" and val != "--":
                    final_val = val
                    break
            cleaned_metrics[target_key] = final_val

        # 如果部分特殊的海外企业缺失 pe_ttm，启用基于动态 EPS 强力除法补完
        p_ttm = cleaned_metrics.get("pe_ttm")
        if (p_ttm == "--" or p_ttm is None) or p_ttm == 0:
            curr = quote.get("current")
            eps_val = cleaned_metrics.get("eps")
            if isinstance(curr, (int, float)) and isinstance(eps_val, (int, float)) and eps_val > 0:
                cleaned_metrics["pe_ttm"] = curr / eps_val

        # 正式驱动 UI 表格批量渲染
        for key, var in self.detail_fields.items():
            val = cleaned_metrics.get(key, "--")
            if isinstance(val, (int, float)):
                if key in ["amount", "volume"]:
                    var.set(f"{val / 1e4:.2f}万" if val < 1e8 else f"{val / 1e8:.2f}亿")
                elif key in ["total_shares", "float_shares"]:
                    var.set(f"{val / 1e8:.2f}亿")
                elif "pe" in key or "pb" in key or "ps" in key:
                    var.set(f"{val:.2f}")
                elif "turnover_rate" in key or "amplitude" in key:
                    var.set(f"{val:.2f}%")
                else:
                    var.set(f"{val:.2f}")
            else:
                var.set(str(val) if val is not None else "--")

    def apply_profile(self):
        if not self.detail_quote_data:
            return
        # 个股深度详情接口自带了简洁的行业和公司简介
        try:
            extra = self.detail_quote_data.get("data", {}).get("extra", {})
            busi = extra.get("business_scope", "美股资产暂无细分境内范围说明")
            self.set_text(self.profile_text, f"个股代码: {self.symbol_var.get()}\n当前市场交易单位已全清格式化渲染。")
            self.set_text(self.business_text, busi)
        except:
            pass

    def apply_timeline(self):
        for item in self.timeline_tree.get_children():
            self.timeline_tree.delete(item)
        for item in self.portfolio_tree.get_children():
            self.portfolio_tree.delete(item)
        self.set_text(self.post_detail_text, "")

        if not self.timeline_data or "list" not in self.timeline_data:
            self.community_status_label.config(text="未抓取到社区流内容", fg="#ef4444")
            return

        posts = self.timeline_data.get("list", [])
        symbol = self.timeline_data.get("symbol", self.symbol_var.get())
        self.community_status_label.config(
            text=f"已载入 {symbol} 的 {len(posts)} 条讨论。点击任意行即可直接抓取发帖人的全行情持仓", fg="#16a34a")

        for p in posts:
            p_id = p.get("id", "")
            u = p.get("user", {})
            screen_name = u.get("screen_name", f"用户_{p.get('user_id')}")
            raw_text = p.get("text", "") or p.get("description", "")
            clean_text = re.sub(r"<[^>]+>", "", raw_text).strip().replace("\n", " ")
            time_str = p.get("timeBefore", "未知时间")

            self.timeline_tree.insert("", "end", iid=str(p_id), values=(screen_name, clean_text, time_str))

    def on_timeline_select(self, event):
        selected_items = self.timeline_tree.selection()
        if not selected_items:
            return
        post_id = int(selected_items[0])

        posts = self.timeline_data.get("list", []) if self.timeline_data else []
        target_post = None
        for p in posts:
            if p.get("id") == post_id:
                target_post = p
                break

        if target_post:
            u = target_post.get("user", {})
            user_id = target_post.get("user_id")
            screen_name = u.get("screen_name")

            for item in self.portfolio_tree.get_children():
                self.portfolio_tree.delete(item)

            # 清理HTML标签，只保留纯文本
            raw_text = target_post.get('text', '')
            pure_text = re.sub(r'<[^>]+>', '', raw_text).strip()

            details = [
                f"【发帖人】: {screen_name} (UID: {user_id})",
                f"【主页简介】: {u.get('description', '无')}",
                f"【统计数据】: 粉丝数 {u.get('followers_count')} | 关注数 {u.get('friends_count')} | 总动态 {u.get('status_count')}",
                f"{'-' * 60}",
                f"【帖子正文】:\n{pure_text}"
            ]
            self.set_text(self.post_detail_text, "\n".join(details))

            threading.Thread(target=self.fetch_user_portfolio_worker, args=(user_id, screen_name), daemon=True).start()

    def fetch_user_portfolio_worker(self, user_id, screen_name):
        try:
            stocks = XueQiuClient.get_user_portfolio(user_id)
            if stocks:
                self.save_json(f"user_{user_id}_{screen_name}_portfolio.json", stocks)

            self.root.after(0, self.apply_user_portfolio_to_tree, stocks)
        except Exception as e:
            print(f"获取持仓行情失败: {e}")

    def apply_user_portfolio_to_tree(self, stocks):
        for item in self.portfolio_tree.get_children():
            self.portfolio_tree.delete(item)
        if not stocks:
            self.portfolio_tree.insert("", "end", values=("（该用户未公开自选或持仓空空如也）", "--", "--", "--", "--"))
            return

        for s in stocks:
            name_sym = f"{s.get('name')}\n({s.get('symbol')})"
            pct = s.get('percent', '--')

            row_tag = "normal"
            if "-" in pct:
                row_tag = "green"
            elif "+" in pct or (pct != "--" and pct != "0.00%"):
                row_tag = "red"

            self.portfolio_tree.insert(
                "", "end",
                values=(name_sym, s.get("price"), pct, s.get("volume"), s.get("market_cap")),
                tags=(row_tag,)
            )

    def apply_valuation(self):
        if not self.quote_data:
            return
        items = self.quote_data.get("data", {}).get("items", [])
        raw_data = items[0] if items else {}
        quote = raw_data.get("quote", {})
        others = raw_data.get("others", {})

        # 兼容深度个股包
        if self.detail_quote_data and "data" in self.detail_quote_data:
            d_quote = self.detail_quote_data.get("data", {}).get("quote", {})
            d_others = self.detail_quote_data.get("data", {}).get("others", {})
            quote.update(d_quote)
            others.update(d_others)

        eps = quote.get("net_profit_per_share", others.get("net_profit_per_share", quote.get("eps", "--")))
        navps = quote.get("net_asset_per_share", others.get("net_asset_per_share", quote.get("navps", "--")))
        pe_ttm = quote.get("pe_ttm", others.get("pe_ttm"))
        if (pe_ttm is None or pe_ttm == "" or pe_ttm == "--") and isinstance(quote.get("current"),
                                                                             (int, float)) and isinstance(eps, (int,
                                                                                                                float)) and eps > 0:
            pe_ttm = quote.get("current") / eps

        txt = [
            f"市盈率(TTM): {f'{pe_ttm:.2f}' if isinstance(pe_ttm, (int, float)) else pe_ttm}",
            f"市盈率(静态): {quote.get('pe', others.get('pe_static', '--'))}",
            f"市净率: {quote.get('pb', others.get('pb', '--'))}",
            f"市销率: {quote.get('ps', others.get('ps', '--'))}",
            f"每股收益: {f'{eps:.2f}' if isinstance(eps, (int, float)) else eps}",
            f"每股净资产: {f'{navps:.2f}' if isinstance(navps, (int, float)) else navps}"
        ]
        self.set_text(self.valuation_text, "\n".join(txt))

    def parse_kline(self, data):
        if not data:
            return []
        d = data.get("data", {})
        columns = d.get("column", [])
        items = d.get("item", [])
        if not columns or not items:
            return []
        idx = {name: i for i, name in enumerate(columns)}
        time_idx = idx.get("timestamp", idx.get("time", idx.get("date", 0)))
        open_idx = idx.get("open")
        high_idx = idx.get("high")
        low_idx = idx.get("low")
        close_idx = idx.get("close")
        vol_idx = idx.get("volume")
        if None in (open_idx, high_idx, low_idx, close_idx):
            return []
        candles = []
        for row in items:
            ts = row[time_idx]
            ts = ts / 1000 if ts > 10_000_000_000 else ts
            candles.append(
                Candle(
                    ts=int(ts),
                    open=float(row[open_idx]),
                    high=float(row[high_idx]),
                    low=float(row[low_idx]),
                    close=float(row[close_idx]),
                    volume=float(row[vol_idx]) if vol_idx is not None and vol_idx < len(row) and row[
                        vol_idx] is not None else 0.0,
                )
            )
        return candles

    def _update_ma_labels(self):
        if not self.candles:
            self.ma5_var.set("--")
            self.ma10_var.set("--")
            self.ma20_var.set("--")
            return
        closes = [c.close for c in self.candles]
        self.ma5_var.set(self._calc_ma(closes, 5))
        self.ma10_var.set(self._calc_ma(closes, 10))
        self.ma20_var.set(self._calc_ma(closes, 20))

    def redraw_chart(self):
        self.chart_canvas.delete("all")
        w = max(self.chart_canvas.winfo_width(), 1000)
        h = max(self.chart_canvas.winfo_height(), 560)
        if not self.candles:
            return

        pad_l, pad_r, pad_t = 70, 30, 24
        price_h = int(h * 0.58)
        vol_h = int(h * 0.16)
        gap = 42
        plot_w = w - pad_l - pad_r
        price_bottom = pad_t + price_h
        vol_top = price_bottom + gap
        vol_bottom = vol_top + vol_h

        closes = [c.close for c in self.candles]
        highs = [c.high for c in self.candles]
        lows = [c.low for c in self.candles]
        vols = [c.volume for c in self.candles]
        pmin, pmax = min(lows), max(highs)
        if len(self.candles) < 2 or pmax <= pmin:
            base = pmin if pmin > 0 else 1.0
            pmin = base * 0.95
            pmax = base * 1.05
        elif pmin <= 0:
            pmin = min(v for v in lows if v > 0) if any(v > 0 for v in lows) else 0.01
            if pmax <= pmin:
                pmax = pmin * 1.05
        vmax = max(vols) or 1
        n = len(self.candles)
        step = max(10, plot_w // max(n, 1))
        body_w = max(4, int(step * 0.55))
        wick_w = max(1, step // 12)
        vol_w = max(3, int(step * 0.68))

        def y_price(v):
            return pad_t + (pmax - v) / (pmax - pmin) * price_h

        def y_vol(v):
            return vol_top + (vmax - v) / vmax * vol_h

        for y in range(6):
            yy = pad_t + y * (price_h / 5)
            self.chart_canvas.create_line(pad_l, yy, w - pad_r, yy, fill="#eef2f7")
        self.chart_canvas.create_line(pad_l, price_bottom, w - pad_r, price_bottom, fill="#d1d5db")
        self.chart_canvas.create_line(pad_l, vol_top, w - pad_r, vol_top, fill="#d1d5db")

        self.chart_canvas.create_text(12, 10, text=f"{self.name_var.get().strip()}  {self.symbol_var.get()}",
                                      anchor="nw", fill="#111827", font=("Microsoft YaHei", 13, "bold"))

        self.chart_items = []
        ma5_points, ma10_points, ma20_points = [], [], []
        for i, c in enumerate(self.candles):
            x = pad_l + i * step + step // 2
            color = "#e11d48" if c.close >= c.open else "#16a34a"
            y_high = y_price(c.high)
            y_low = y_price(c.low)
            y_open = y_price(c.open)
            y_close = y_price(c.close)
            top = min(y_open, y_close)
            bottom = max(y_open, y_close)
            if bottom - top < 2:
                bottom = top + 2
            self.chart_canvas.create_line(x, y_high, x, y_low, fill=color, width=wick_w)
            self.chart_canvas.create_rectangle(x - body_w, top, x + body_w, bottom, outline=color, fill=color)
            self.chart_canvas.create_rectangle(x - vol_w, y_vol(c.volume), x + vol_w, vol_bottom, outline="#60a5fa",
                                               fill="#60a5fa")
            self.chart_items.append((x, c))

            if i >= 4:
                ma5_points.append((x, y_price(sum(closes[i - 4:i + 1]) / 5)))
            if i >= 9:
                ma10_points.append((x, y_price(sum(closes[i - 9:i + 1]) / 10)))
            if i >= 19:
                ma20_points.append((x, y_price(sum(closes[i - 19:i + 1]) / 20)))

        def draw_ma(points, color):
            if len(points) >= 2:
                for (x1, y1), (x2, y2) in zip(points[:-1], points[1:]):
                    self.chart_canvas.create_line(x1, y1, x2, y2, fill=color, width=2)

        draw_ma(ma5_points, "#ef4444")
        draw_ma(ma10_points, "#3b82f6")
        draw_ma(ma20_points, "#10b981")

    def on_chart_motion(self, event):
        if not self.chart_items:
            return
        x, candle = min(self.chart_items, key=lambda t: abs(t[0] - event.x))
        if abs(x - event.x) > 24:
            self.on_chart_leave(None)
            return
        self.chart_canvas.delete("hover_vline")
        self.chart_canvas.delete("hover_hline")
        self.chart_canvas.create_line(x, 0, x, self.chart_canvas.winfo_height(), fill="#94a3b8", dash=(4, 3),
                                      tags="hover_vline")
        self.chart_canvas.create_line(0, event.y, self.chart_canvas.winfo_width(), event.y, fill="#94a3b8", dash=(4, 3),
                                      tags="hover_hline")

        info = [
            datetime.fromtimestamp(candle.ts).strftime("%Y-%m-%d %H:%M"),
            f"开盘: {candle.open:.2f}",
            f"最高: {candle.high:.2f}",
            f"最低: {candle.low:.2f}",
            f"收盘: {candle.close:.2f}",
            f"成交量: {candle.volume:.0f}",
        ]
        text = "\n".join(info)
        bx = min(x + 16, self.chart_canvas.winfo_width() - 220)
        by = max(12, event.y - 10)
        self.chart_canvas.delete("hover_box")
        self.chart_canvas.create_rectangle(bx, by, bx + 200, by + 118, fill="#ffffff", outline="#cbd5e1",
                                           tags="hover_box")
        self.chart_canvas.create_text(bx + 10, by + 10, text=text, anchor="nw", fill="#111827", font=("Consolas", 10),
                                      tags="hover_box")

    def on_chart_leave(self, _event):
        self.chart_canvas.delete("hover_vline")
        self.chart_canvas.delete("hover_hline")
        self.chart_canvas.delete("hover_box")

    def finish_ok(self, symbol, quote_path, kline_json_path, kline_csv_path):
        self.status_var.set("完成")
        self.log(f"symbol: {symbol}")
        self.log("深度财务拓展包与基础行情包组合装配完成。")

    def finish_err(self, err):
        self.status_var.set("失败")
        self.log("抓取失败: " + err)
        messagebox.showerror("抓取失败", err)


if __name__ == "__main__":
    root = tk.Tk()
    app = SnowballUI(root)
    root.mainloop()