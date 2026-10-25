"""同花顺港股、美股行情爬虫。

本脚本只访问港股和美股页面，不请求 A 股接口。
运行后会把数据保存到 hk_us_data.json 和 hk_us_data.csv。
"""

import csv
import json
import re
import time
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urljoin

import requests


BASE_URL = "https://q.10jqka.com.cn"
OUTPUT_JSON = "hk_us_data.json"
OUTPUT_CSV = "hk_us_data.csv"
REQUEST_INTERVAL = 0.3
TIMEOUT = 15

# 只保留这两个市场；不要在这里加入 cn、a、沪深等市场参数。
MARKETS = {
    "港股": {
        "path": "/hk/",
        "page_url": "/hk/index/board/index/page/{page}/",
    },
    "美股": {
        "path": "/usa/",
        "page_url": "/usa/index/board/index/page/{page}/",
    },
}

RANKING_TYPES = {
    "综合排行": "",
    "涨幅排行": "zf",
    "跌幅排行": "df",
    "成交额排行": "cje",
    "换手率排行": "hsl",
    "量比排行": "lb",
    "市盈率排行": "syl",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": f"{BASE_URL}/",
}


class TableParser(HTMLParser):
    """提取页面表格中的文本、链接和每一行数据。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: List[List[Dict[str, str]]] = []
        self._row: Optional[List[Dict[str, str]]] = None
        self._cell: Optional[Dict[str, str]] = None
        self._cell_tag = ""
        self._in_table = False
        self._table_depth = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        attrs_dict = dict(attrs)
        if tag == "table":
            self._in_table = True
            self._table_depth += 1
        elif self._in_table and tag == "tr":
            self._row = []
        elif self._in_table and tag in ("th", "td") and self._row is not None:
            self._cell_tag = tag
            self._cell = {"text": "", "href": ""}
        elif self._cell is not None and tag == "a":
            self._cell["href"] = attrs_dict.get("href", "")

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag in ("th", "td") and self._cell is not None and self._row is not None:
            self._cell["text"] = re.sub(r"\s+", " ", unescape(self._cell["text"])).strip()
            self._row.append(self._cell)
            self._cell = None
            self._cell_tag = ""
        elif tag == "tr" and self._row:
            self.rows.append(self._row)
            self._row = None
        elif tag == "table" and self._table_depth:
            self._table_depth -= 1
            if self._table_depth == 0:
                self._in_table = False


def get_page_url(market: str, rank_type: str, page: int) -> str:
    """生成港股或美股排行页面地址。"""
    market_config = MARKETS[market]
    if rank_type:
        return f"{BASE_URL}{market_config['path']}{rank_type}/"
    if page == 1:
        return f"{BASE_URL}{market_config['path']}"
    return f"{BASE_URL}{market_config['page_url'].format(page=page)}"


def clean_number(value: str):
    """将网页中的数字转换为 int/float，无法转换时保留原文本。"""
    value = value.replace(",", "").replace("%", "").strip()
    if not value or value in {"--", "-", "N/A"}:
        return None
    try:
        number = float(value)
        return int(number) if number.is_integer() else number
    except ValueError:
        return value


def extract_code(cell: Dict[str, str]) -> str:
    """从代码单元格文本或股票详情链接提取证券代码。"""
    text = cell.get("text", "").strip()
    href = cell.get("href", "")
    match = re.search(r"(?:stockpage|HK_|hk_|usa_|us_)[^/]*?([A-Za-z]*\d{3,6}|[A-Za-z]{1,8})", href, re.I)
    if match:
        return match.group(1).upper()
    return text.replace("HK_", "").replace("hk_", "").strip().upper()


def choose_data_rows(rows: List[List[Dict[str, str]]]) -> Optional[tuple]:
    """找到行情主表，并返回表头和数据行。"""
    for index, row in enumerate(rows):
        headers = [cell["text"] for cell in row]
        if "代码" in headers and ("名称" in headers or "股票名称" in headers):
            data_rows = []
            for candidate in rows[index + 1:]:
                if len(candidate) >= len(headers) - 2:
                    data_rows.append(candidate)
            return headers, data_rows
    return None


def parse_market_page(html: str, market: str, rank_name: str, page: int) -> List[dict]:
    parser = TableParser()
    parser.feed(html)
    selected = choose_data_rows(parser.rows)
    if selected is None:
        return []

    headers, rows = selected
    records = []
    for row in rows:
        cells = row[:len(headers)]
        values = [cell["text"] for cell in cells]
        if len(values) < 3:
            continue
        code_index = headers.index("代码")
        name_index = headers.index("名称") if "名称" in headers else headers.index("股票名称")
        code = extract_code(cells[code_index]) if code_index < len(cells) else ""
        name = values[name_index] if name_index < len(values) else ""
        if not code or not name or code in {"代码", "--"}:
            continue

        record = {"市场": market, "排行类型": rank_name, "页码": page}
        for key, value in zip(headers, values):
            if key in {"序号", "代码", "名称", "股票名称"}:
                record[key] = value
            else:
                record[key] = clean_number(value)
        record["代码"] = code
        record["名称"] = name
        records.append(record)
    return records


def fetch_page(session: requests.Session, url: str) -> str:
    response = session.get(url, headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    response.encoding = response.apparent_encoding or "utf-8"
    return response.text


def crawl_market(session: requests.Session, market: str, pages: int) -> List[dict]:
    all_records: List[dict] = []
    seen = set()
    for rank_name, rank_type in RANKING_TYPES.items():
        for page in range(1, pages + 1):
            url = get_page_url(market, rank_type, page)
            try:
                html = fetch_page(session, url)
                records = parse_market_page(html, market, rank_name, page)
            except requests.RequestException as exc:
                print(f"  请求失败：{url}，原因：{exc}")
                continue

            if not records:
                if page > 1:
                    break
                print(f"  未解析到数据：{url}")
                continue

            added = 0
            for record in records:
                key = (record["市场"], record["排行类型"], record["代码"])
                if key not in seen:
                    seen.add(key)
                    all_records.append(record)
                    added += 1
            print(f"  {rank_name} 第 {page} 页：{added} 条")
            time.sleep(REQUEST_INTERVAL)
    return all_records


def save_data(records: List[dict]) -> None:
    Path(OUTPUT_JSON).write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    fieldnames = sorted({key for record in records for key in record})
    with open(OUTPUT_CSV, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)


def main() -> None:
    # 只抓港股和美股；PAGES 可按需要调大，避免请求过多。
    pages = 3
    print("=" * 80)
    print("同花顺港股、美股行情爬虫（不抓 A 股）")
    print("=" * 80)

    records: List[dict] = []
    with requests.Session() as session:
        for market in MARKETS:
            print(f"\n开始获取：{market}")
            records.extend(crawl_market(session, market, pages))

    save_data(records)
    print(f"\n完成，共获取 {len(records)} 条记录")
    print(f"JSON 文件：{Path(OUTPUT_JSON).resolve()}")
    print(f"CSV 文件：{Path(OUTPUT_CSV).resolve()}")


if __name__ == "__main__":
    main()
