"""`scripts/verify_run.py` 的方向性判定。

参考实现 `list_正式.py` 是常驻在跑的移动靶，它自己那一轮也会漏采整个商圈（stores 为空，
下一轮补齐）。所以核验必须分清方向：**「参考有、我们没有」才是真丢数据（判失败）**，
「我们有、参考没有」只是参考侧抖动（告警 + 自动复核）。这里把该语义钉死，
防止后续改动把两者混为一谈而误报 PASS / FAIL。
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify_run.py"


def _load_verify_run() -> Any:
    spec = importlib.util.spec_from_file_location("verify_run_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


verify_run = _load_verify_run()

ADDR = "上海 上海 普陀区"
PART = "MJT74CH/A"
KEY = (ADDR, PART)
SH_STORES = ["R359", "R389", "R390", "R401", "R531", "R532", "R574", "R581", "R678", "R683", "R688", "R705"]


def _item(stores: list[str], status: str = "available", **over: Any) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "series": "iphone-18-pro",
        "partNumber": PART,
        "title": "iPhone 18 Pro 256GB 黑色",
        "screen": "6_3inch",
        "color": "black",
        "storage": "256gb",
        "imgUrl": "https://example.test/p.jpg",
        "onSale": True,
        "queryAddress": ADDR,
        "stores": [{"storeNo": no, "supplyStatus": status} for no in stores],
    }
    doc.update(over)
    return doc


def _cmp(mine: dict[Any, Any], ref: dict[Any, Any]) -> tuple[int, list[str], list[str]]:
    problems: list[str] = []
    warnings: list[str] = []
    diffs = verify_run._compare_region("CN", mine, ref, problems, warnings)
    return diffs, problems, warnings


def test_完全一致_无失败无告警() -> None:
    diffs, problems, warnings = _cmp({KEY: _item(SH_STORES)}, {KEY: _item(SH_STORES)})
    assert (diffs, problems, warnings) == (0, [], [])


def test_参考有我们没有_判失败() -> None:
    """真丢数据：必须判失败，且返回差异数（触发自动复核也无妨，结论不能变绿）。"""
    diffs, problems, warnings = _cmp({KEY: _item(SH_STORES[:-2])}, {KEY: _item(SH_STORES)})
    assert diffs == 1  # 返回值单位是「门店集合有差异的 item 条数」，不是门店个数
    assert any("真丢数据" in p for p in problems)
    assert warnings == []


def test_我们有参考没有_只告警() -> None:
    """参考那一轮的瞬时缺口：绝不能判失败（这正是踩过的误报坑）。"""
    diffs, problems, warnings = _cmp({KEY: _item(SH_STORES)}, {KEY: _item(SH_STORES[:-2])})
    assert diffs == 1
    assert problems == []
    assert any("瞬时缺口" in w for w in warnings)


def test_参考整段stores为空_只告警() -> None:
    """实测场景：参考某一轮把整个商圈采空（0 家门店），我们采到 12 家。"""
    diffs, problems, warnings = _cmp({KEY: _item(SH_STORES)}, {KEY: _item([])})
    assert diffs == 1
    assert problems == []
    assert len(warnings) == 1


def test_门店集合互有出入_判失败() -> None:
    """两边各有对方没有的门店 = 口径不同，按「我们缺」处理，判失败。"""
    mine = {KEY: _item(["R359", "R999"])}
    ref = {KEY: _item(["R359", "R888"])}
    diffs, problems, warnings = _cmp(mine, ref)
    assert diffs == 1
    assert any("真丢数据" in p for p in problems)
    assert warnings == []


def test_supplyStatus漂移_不判失败() -> None:
    """实时库存会翻转：只打印样本，既不失败也不告警。"""
    diffs, problems, warnings = _cmp(
        {KEY: _item(SH_STORES, status="unavailable")}, {KEY: _item(SH_STORES, status="available")}
    )
    assert (diffs, problems, warnings) == (0, [], [])


def test_契约字段不一致_判失败() -> None:
    diffs, problems, warnings = _cmp(
        {KEY: _item(SH_STORES, color="white")}, {KEY: _item(SH_STORES, color="black")}
    )
    assert diffs == 0
    assert any("契约字段不一致" in p for p in problems)
    assert warnings == []


def test_标题不一致_不判失败() -> None:
    """标题只是展示字段（`&nbsp;` 归一后仍不同才计数），不进 problems。"""
    diffs, problems, warnings = _cmp(
        {KEY: _item(SH_STORES, title="iPhone 18 Pro 256GB 黑")}, {KEY: _item(SH_STORES)}
    )
    assert (diffs, problems, warnings) == (0, [], [])


def test_item键集合_两个方向都判失败() -> None:
    """SKU 口径必须完全对齐：多一条少一条都是配置漂移。"""
    other = (ADDR, "MJYA4CH/A")
    _, problems, _ = _cmp({KEY: _item(SH_STORES)}, {KEY: _item(SH_STORES), other: _item(SH_STORES)})
    assert any("比参考少" in p for p in problems)

    _, problems, _ = _cmp({KEY: _item(SH_STORES), other: _item(SH_STORES)}, {KEY: _item(SH_STORES)})
    assert any("多出" in p for p in problems)


def test_合法空结果商圈_两边都空不算差异() -> None:
    """碑林区/青秀区/南明区当地无直营店，两边都应是 0 家门店。"""
    empty = ("陕西 西安 碑林区", PART)
    mine = {empty: _item([], queryAddress=empty[0])}
    ref = {empty: _item([], queryAddress=empty[0])}
    assert _cmp(mine, ref) == (0, [], [])
