"""本地 CSV 落库：四张表 = ``CSV_DATA_DIR`` 下的四个同名 ``.csv`` 文件。

设计取舍：

* **唯一键**：``crawl_runs`` 按 ``runId``、``stock_snapshots`` 按
  ``runId + region + queryAddress + partNumber``、``location_runs`` 按
  ``runId + region + location`` 去重，命中即整行合并（upsert 语义）；
  ``request_metrics`` 是纯追加流水，没有唯一键。
* **追加优先**：``runId`` 每轮都带 uuid 后缀，天然不重复，所以三张明细表走「批内去重 +
  追加」，避免每轮把整张表读出来重写；只有 ``crawl_runs``（一行一轮、且随后还要
  ``update_run`` 补字段）走「读全表 → 合并 → 原子重写」。
* **类型还原**：CSV 只有字符串。写入时容器（dict/list）用紧凑 JSON 序列化，
  ``datetime`` 用 ``isoformat(sep=" ")``，``None`` 与 ``""`` 一律写成空串（**读回不可区分**）；
  读取时对形如 JSON 字面量的单元格做还原，其余保持字符串。
* **原子性**：整表重写先写 ``*.csv.tmp`` 再 ``os.replace``，中途崩溃不会留下半截文件。
"""

from __future__ import annotations

import csv
import json
import logging
import os
import re
import threading
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .config import CsvSettings


LOGGER = logging.getLogger(__name__)

TABLES = ("crawl_runs", "stock_snapshots", "location_runs", "request_metrics")

#: 各表唯一键；空元组表示只追加、不去重。
UNIQUE_KEYS: dict[str, tuple[str, ...]] = {
    "crawl_runs": ("runId",),
    "stock_snapshots": ("runId", "region", "queryAddress", "partNumber"),
    "location_runs": ("runId", "region", "location"),
    "request_metrics": (),
}

#: 只有匹配这个形状的单元格才尝试 JSON 还原，避免把 "007" 这类编码字符串误判成数字。
_JSON_LITERAL = re.compile(
    r"^(?:true|false|null|-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?|\{.*\}|\[.*\])$",
    re.DOTALL,
)


def _encode(value: Any) -> str:
    """把一个字段值写成 CSV 单元格文本。"""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (datetime, date)):
        return value.isoformat(sep=" ")
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=False, default=str, separators=(",", ":"))
    return str(value)


def _decode(text: str) -> Any:
    """把 CSV 单元格文本还原成 Python 值；无法确定类型时原样返回字符串。"""
    if text == "":
        return ""
    if not _JSON_LITERAL.match(text):
        return text
    try:
        value = json.loads(text)
    except ValueError:
        return text
    if isinstance(value, (dict, list, bool, int, float)) or value is None:
        return value
    return text


def _dedupe(docs: list[dict[str, Any]], key_fields: tuple[str, ...]) -> list[dict[str, Any]]:
    """批内按唯一键去重，保留最后一次出现的那条。"""
    if not key_fields:
        return docs
    seen: dict[tuple[str, ...], int] = {}
    for index, doc in enumerate(docs):
        seen[tuple(_encode(doc.get(field)) for field in key_fields)] = index
    keep = set(seen.values())
    return [doc for index, doc in enumerate(docs) if index in keep]


class CsvRepository:
    """把一轮采集结果落到本地 CSV。无需连接、无需关闭，:meth:`prepare` 建目录即可。"""

    def __init__(self, settings: CsvSettings):
        self.settings = settings
        self.directory: Path = settings.directory
        self._lock = threading.Lock()

    # ---------------- 基础设施 ----------------
    def prepare(self) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        LOGGER.info("CSV 落库目录 %s", self.directory)

    def path(self, table: str) -> Path:
        return self.directory / f"{table}.csv"

    def _read_raw(self, path: Path) -> tuple[list[str], list[dict[str, str]]]:
        """读原始文本行（不解码），供整表重写时保持字节一致。"""
        if not path.exists() or path.stat().st_size == 0:
            return [], []
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            columns = list(reader.fieldnames or [])
            rows = [
                {key: (value or "") for key, value in row.items() if key is not None}
                for row in reader
            ]
        return columns, rows

    def _rewrite(self, table: str, rows: list[dict[str, Any]], columns: list[str]) -> None:
        path = self.path(table)
        tmp = path.with_name(f"{path.name}.tmp")
        with tmp.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(
                handle, fieldnames=columns, restval="", extrasaction="ignore"
            )
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
        os.replace(tmp, path)

    def _columns(self, table: str, docs: list[dict[str, Any]]) -> list[str]:
        """列顺序 = 已有表头在前，新出现的键追加在后（不重排历史列）。"""
        existing, _ = self._read_raw(self.path(table))
        fresh = list(dict.fromkeys(key for doc in docs for key in doc))
        if existing:
            return existing + [key for key in fresh if key not in existing]
        return fresh

    def _align_header(self, table: str, columns: list[str]) -> None:
        """文件不存在就建表头；表头落后于本次数据就整表重写一次补齐新列。"""
        path = self.path(table)
        existing, rows = self._read_raw(path)
        if not existing:
            self._rewrite(table, [], columns)
            return
        if existing == columns:
            return
        LOGGER.info("CSV %s 表头扩列：%s -> %s", table, len(existing), len(columns))
        self._rewrite(table, rows, columns)

    def _append(self, table: str, docs: list[dict[str, Any]]) -> int:
        if not docs:
            return 0
        columns = self._columns(table, docs)
        self._align_header(table, columns)
        path = self.path(table)
        # 新建文件才带 BOM（Excel 直接双击可读中文）；追加时用纯 utf-8，避免文件中间插 BOM。
        with path.open("a", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle, fieldnames=columns, restval="", extrasaction="ignore"
            )
            for doc in docs:
                writer.writerow({key: _encode(doc.get(key)) for key in columns})
        return len(docs)

    def _upsert(self, table: str, docs: list[dict[str, Any]]) -> None:
        if not docs:
            return
        columns = self._columns(table, docs)
        _, rows = self._read_raw(self.path(table))
        key_fields = UNIQUE_KEYS.get(table, ())
        index: dict[tuple[str, ...], int] = {}
        if key_fields:
            for position, row in enumerate(rows):
                index[tuple(row.get(field, "") for field in key_fields)] = position
        for doc in docs:
            encoded = {key: _encode(value) for key, value in doc.items()}
            key = tuple(encoded.get(field, "") for field in key_fields) if key_fields else ()
            if key_fields and key in index:
                rows[index[key]].update(encoded)
            else:
                rows.append(encoded)
        self._rewrite(table, rows, columns)

    # ---------------- 写入 ----------------
    def write_run(
        self,
        *,
        run_doc: dict[str, Any],
        stock_docs: list[dict[str, Any]],
        location_docs: list[dict[str, Any]],
        metric_docs: list[dict[str, Any]],
    ) -> None:
        """落一轮的完整产物。三张明细表追加，``crawl_runs`` upsert。"""
        with self._lock:
            self.prepare()
            self._append(
                "stock_snapshots",
                _dedupe(stock_docs, UNIQUE_KEYS["stock_snapshots"]),
            )
            self._append(
                "location_runs", _dedupe(location_docs, UNIQUE_KEYS["location_runs"])
            )
            self._append("request_metrics", metric_docs)
            self._upsert("crawl_runs", [run_doc])

    def update_run(self, run_id: str, fields: dict[str, Any]) -> None:
        """补写 ``crawl_runs`` 的局部字段（只覆盖传入的键，其余保留）。"""
        if not fields:
            return
        with self._lock:
            self.prepare()
            self._upsert("crawl_runs", [{"runId": run_id, **fields}])

    # ---------------- 读取（核验脚本用） ----------------
    def read_table(self, table: str) -> list[dict[str, Any]]:
        """读整张表并做类型还原；文件不存在返回空列表。"""
        _, rows = self._read_raw(self.path(table))
        return [{key: _decode(value) for key, value in row.items()} for row in rows]

    def read_run(self, run_id: str) -> dict[str, Any] | None:
        for row in self.read_table("crawl_runs"):
            if row.get("runId") == run_id:
                return row
        return None

    def latest_run_id(self) -> str:
        """按 ``startedAt`` 取最近一轮的 runId；没有任何记录时返回空串。"""
        started = [
            (str(row.get("startedAt") or ""), str(row.get("runId") or ""))
            for row in self.read_table("crawl_runs")
        ]
        started = [pair for pair in started if pair[1]]
        return max(started)[1] if started else ""
