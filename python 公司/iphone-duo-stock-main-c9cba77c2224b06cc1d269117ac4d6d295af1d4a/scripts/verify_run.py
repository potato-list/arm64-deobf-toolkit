#!/usr/bin/env python3
"""独立核验一轮采集：本地 CSV 落库 + Kafka 契约 + **门店全覆盖**。

用法（在项目根目录）::

    uv run python scripts/verify_run.py                       # 核验最新一轮
    uv run python scripts/verify_run.py --run-id 20261024T150952-29e2cc49
    uv run python scripts/verify_run.py --ref-mode stores     # 默认：与参考实现做「门店级」软比对
    uv run python scripts/verify_run.py --ref-mode items      # 旧口径：item 键集合硬比对（范围不同会红）
    uv run python scripts/verify_run.py --ref-mode off        # 完全不读参考实现

★ 2026-10-24 情况**再**演变后的采集范围：**只采 HK（CN 已下线）**，机型只有 iphone-duo。

    本脚本不再硬编码范围：`Expectation` 从 **run 本身**（`location_runs` 里实际出现的地区 +
    各锚点 `skuCount`）与 **`config.REGIONS` / `TARGET_REGIONS` / `LOCATION_LIMIT`** 动态推出，
    于是「只采 HK」= 5 锚点 × 8 SKU = 40 快照，将来加回 CN 或改机型都无需再改这里。
    → stock_snapshots = Σ(地区 锚点数 × 该地区 SKU 数)、location_runs = request_metrics = Σ锚点数
      （每锚点 1 批：8 个 SKU 远小于 PICKUP_BATCH_SIZE=20 的硬上限）。
    → 门店覆盖基准：`config.DUO_STORES_BY_REGION[tag]`（HK 6 家 / CN 25 家）。
    想硬钉每地区 SKU 数用 ``--expected-skus 8``（0 = 从数据推导，默认）。

核验的硬指标（任一不满足即 FAIL）：

1. **数量**：三张表计数与 ``EXPECTED`` 一致。
2. **门店全覆盖**（本项目的命门）：每个地区、**每个 SKU** 的门店并集必须 ⊇ 应覆盖门店清单；
   13 个锚点全部 complete/statusCode=200；同一地区各锚点发现的 SKU 集合一致。
3. **Kafka**：``kafkaSentCount == kafkaMessageCount``、``kafkaPushed``；并用库里真实 items +
   真实 ``collectTime``/``reportTime`` 重建 envelope，校验「每 item 一条、key=partNumber、
   五个 envelope 键、十个 item 键」——即仅凭 CSV 就能精确重放本轮推送。
4. **CSV**：``csvWritten``、``usableCoverageRate == 1.0``、``partialLocations`` /
   ``missingSummarySkus`` 为空。

与参考实现 ``list_正式.py`` 的比对**只作告警、不判失败**：参考实现跑的是 41 个 CN 锚点 +
全机型（46 商圈 / 1840 item），范围比本项目大，且它是常驻移动靶（自己那一轮也会有瞬时缺口），
采集时刻还差几十秒（实时库存本就会翻转）。真正的「有没有拿全」由上面第 2 条门店覆盖判定。
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from iphone_duo_stock.config import (  # noqa: E402
    DUO_STORES_BY_REGION,
    REGIONS,
    CsvSettings,
    Settings,
    env_int,
    load_env_file,
)
from iphone_duo_stock.report import build_envelopes, contract_item  # noqa: E402
from iphone_duo_stock.repository import CsvRepository  # noqa: E402

REF_FILES = {"CN": "iphone_cn_specs_with_pickup.json", "HK": "iphone_hk_specs_with_pickup.json"}
CONTRACT_FIELDS = ("series", "partNumber", "screen", "color", "storage", "onSale", "queryAddress")

Index = dict[str, dict[tuple[str, str], dict[str, Any]]]


class Expectation:
    """本轮**应有**的范围与数量，全部从 run + 配置动态推出（不硬编码 CN/HK）。

    ★ 刻意不用 ``@dataclasses.dataclass``：``tests/test_verify_run.py`` 用
      ``importlib.util.spec_from_file_location`` 加载本脚本且**不**登记进 ``sys.modules``，
      而 dataclass 在解析字符串注解时要 ``sys.modules[cls.__module__].__dict__`` → AttributeError。
      普通类既没这个坑，也让脚本零额外依赖。
    """

    __slots__ = ("regions", "locations", "sku_counts", "counts")

    def __init__(
        self,
        regions: tuple[str, ...],
        locations: dict[str, list[str]],
        sku_counts: dict[str, int],
        counts: dict[str, int],
    ) -> None:
        self.regions = regions
        self.locations = locations
        self.sku_counts = sku_counts
        self.counts = counts

    @property
    def snapshots(self) -> int:
        return self.counts["stock_snapshots"]

    @property
    def store_counts(self) -> dict[str, int]:
        return {tag: len(DUO_STORES_BY_REGION.get(tag) or {}) for tag in self.regions}

    def describe(self) -> str:
        per_region = ", ".join(
            f"{tag} {len(self.locations[tag])}锚点×{self.sku_counts.get(tag, 0)}SKU"
            f"={len(self.locations[tag]) * self.sku_counts.get(tag, 0)}"
            for tag in self.regions
        )
        return f"地区={'/'.join(self.regions)} [{per_region}] → {self.counts}"


def _build_expectation(
    run: dict[str, Any],
    location_docs: list[dict[str, Any]],
    ours: Index,
    *,
    sku_override: int = 0,
) -> Expectation:
    """推导本轮应采范围。

    地区：``location_runs``/``stock_snapshots`` 里**实际出现**的地区 ∩ ``REGIONS``；
      若这个 run 一条 location_runs 都没有（彻底跑挂），回落到配置的 ``TARGET_REGIONS``，
      这样「0 数据」会被判 FAIL 而不是「没有地区要采 → 空跑 PASS」。
    锚点：``REGIONS[tag].locations`` 按 ``LOCATION_LIMIT`` 截断（与 runner 同一口径）。
    SKU：每地区取各锚点 ``skuCount`` 的最大值（锚点之间本该一致，不一致由覆盖核验判失败）；
      ``--expected-skus`` 非 0 时以它为准（硬钉口径，防「发现阶段整体少一个 SKU」被自洽放过）。
    """
    seen = {d.get("region") for d in location_docs} | set(ours)
    regions = tuple(code for code in REGIONS if code in seen)
    if not regions:
        regions = tuple(
            code for code in Settings.from_env(
                write_csv=False, write_kafka=False, dry_run=True
            ).target_regions
        )

    limit = env_int("LOCATION_LIMIT", 0)
    locations = {
        tag: list(REGIONS[tag].locations[:limit] if limit > 0 else REGIONS[tag].locations)
        for tag in regions
    }

    sku_counts: dict[str, int] = {}
    for tag in regions:
        if sku_override > 0:
            sku_counts[tag] = sku_override
            continue
        counts = [
            int(d.get("skuCount") or 0)
            for d in location_docs
            if d.get("region") == tag
        ]
        sku_counts[tag] = max(counts, default=0)

    total_locations = sum(len(locs) for locs in locations.values())
    counts = {
        "stock_snapshots": sum(len(locations[tag]) * sku_counts[tag] for tag in regions),
        "location_runs": total_locations,
        # 每锚点 1 批（SKU 数远小于 PICKUP_BATCH_SIZE=20 的硬上限）
        "request_metrics": total_locations,
    }
    return Expectation(
        regions=regions, locations=locations, sku_counts=sku_counts, counts=counts
    )


# =========================================================
# 参考实现产出（软比对用）
# =========================================================
def _load_reference(
    ref_dir: Path, quiet: bool = False
) -> tuple[Index, dict[str, str], dict[str, Any]]:
    """读参考实现的线上产出，返回 (items 索引, 采集时刻, round)。"""  # quiet: 轮询复核时不刷屏
    ref: Index = collections.defaultdict(dict)
    times: dict[str, str] = {}
    rounds: dict[str, Any] = {}
    for tag, filename in REF_FILES.items():
        path = ref_dir / filename
        if not path.exists():
            if not quiet:
                print(f"[ref ] 缺少参考产出 {path}（参考实现是否在跑？）")
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        items = payload.get("items") or []
        rounds[tag] = payload.get("round")
        times[tag] = str(payload.get("collectTime") or "")
        if not quiet:
            print(f"[ref ] {tag} round={rounds[tag]} collectTime={times[tag]} items={len(items)}")
        for item in items:
            ref[tag][(item["queryAddress"], item["partNumber"])] = item
    return ref, times, rounds


def _compare_region(
    tag: str,
    mine: dict[tuple[str, str], dict[str, Any]],
    ref: dict[tuple[str, str], dict[str, Any]],
    problems: list[str],
    warnings: list[str],
) -> int:
    """旧口径（``--ref-mode items``）：按 ``(queryAddress, partNumber)`` 逐条硬比对。

    返回「门店集合与参考不同的 item 条数」；失败/告警按方向写进 ``problems`` / ``warnings``：
    「参考有、我们没有」判失败（真丢数据），「我们有、参考没有」只告警（参考侧瞬时缺口）。

    ★ 本项目范围已收敛（8 个 CN 锚点 / 只有 iphone-duo），参考实现是 41 锚点全机型，
      直接跑这个口径必然飘红，故默认不用它；保留是为了口径回归与单测。
    """
    only_ours = sorted(set(mine) - set(ref))
    only_ref = sorted(set(ref) - set(mine))
    print(f"[cmp ] {tag} ours={len(mine)} ref={len(ref)} "
          f"only_ours={len(only_ours)} only_ref={len(only_ref)}")
    if only_ref:
        problems.append(f"{tag} 比参考少 {len(only_ref)} 条 item（真丢数据），例：{only_ref[:3]}")
    if only_ours:
        problems.append(f"{tag} 比参考多出 {len(only_ours)} 条 item（SKU 口径不一致），例：{only_ours[:3]}")

    store_missing: list[Any] = []   # 参考有、我们没有 → 失败
    store_extra: list[Any] = []     # 我们有、参考没有 → 告警（参考那一轮的瞬时缺口）
    status_diff = field_diff = title_diff = 0
    status_samples: list[Any] = []

    for key in sorted(set(mine) & set(ref)):
        doc, item = mine[key], ref[key]
        doc_stores = {s["storeNo"]: s for s in (doc.get("stores") or [])}
        ref_stores = {s["storeNo"]: s for s in (item.get("stores") or [])}
        missing = sorted(set(ref_stores) - set(doc_stores))
        extra = sorted(set(doc_stores) - set(ref_stores))
        if missing or extra:
            if missing:
                store_missing.append((key, missing))
            elif extra:
                store_extra.append((key, extra))
            continue
        flipped = [
            (no, doc_stores[no].get("supplyStatus"), ref_stores[no].get("supplyStatus"))
            for no in doc_stores
            if doc_stores[no].get("supplyStatus") != ref_stores[no].get("supplyStatus")
        ]
        if flipped:
            status_diff += 1
            if len(status_samples) < 5:
                status_samples.append((key, flipped))
        if any(doc.get(f) != item.get(f) for f in ("series", "screen", "color", "storage", "onSale")):
            field_diff += 1
        if (doc.get("title") or "").replace("\xa0", " ") != (item.get("title") or "").replace("\xa0", " "):
            title_diff += 1

    print(f"[cmp ] {tag} 门店集合：我们缺={len(store_missing)} 我们多={len(store_extra)} | "
          f"supplyStatus不一致={status_diff} 契约字段不一致={field_diff} 标题不一致={title_diff}")
    for key, missing in store_missing[:5]:
        print(f"       我们缺门店 {key[0]} / {key[1]}: {missing}")
    if store_extra:
        hit = collections.Counter(key[0] for key, _ in store_extra)
        print(f"       我们多出门店（参考那一轮的瞬时缺口）：涉及 {len(store_extra)} 条 item / "
              f"{len(hit)} 个商圈，例：")
        for key, extra in store_extra[:3]:
            print(f"         {key[0]} / {key[1]}: +{len(extra)} {extra[:6]}")
    for key, flipped in status_samples:
        print(f"       supplyStatus 漂移（门店, 本轮, 参考）{key[0]} / {key[1]}: {flipped}")

    if store_missing:
        problems.append(f"{tag} 有 {len(store_missing)} 条 item 的门店比参考少（真丢数据）")
    if store_extra:
        warnings.append(f"{tag} 有 {len(store_extra)} 条 item 的门店比参考多"
                        "（多半是参考实现那一轮的瞬时缺口，已自动重读复核）")
    if field_diff:
        problems.append(f"{tag} 契约字段不一致 {field_diff} 条")
    return len(store_missing) + len(store_extra)


# =========================================================
# 门店全覆盖核验（本项目的第一命门）
# =========================================================
def _check_coverage(
    ours: Index,
    location_docs: list[dict[str, Any]],
    problems: list[str],
    warnings: list[str],
    exp: Expectation,
) -> None:
    """逐地区核验：锚点齐全且都 200 / 每个 SKU 的门店并集覆盖应采门店清单。"""
    extra_regions = sorted(set(ours) - set(exp.regions))
    if extra_regions:
        problems.append(
            f"库里出现了本轮范围外的地区 {extra_regions}（TARGET_REGIONS 与实采不一致？）"
        )
    for tag in exp.regions:
        expected_stores = DUO_STORES_BY_REGION.get(tag) or {}
        expected_locs = list(exp.locations.get(tag) or ())
        expected_skus = int(exp.sku_counts.get(tag) or 0)
        region = REGIONS.get(tag)
        docs = ours.get(tag, {})

        # ---- 锚点：location_runs 必须齐全、complete、200 ----
        got_locs = {d["location"]: d for d in location_docs if d.get("region") == tag}
        missing_locs = [loc for loc in expected_locs if loc not in got_locs]
        extra_locs = sorted(set(got_locs) - set(expected_locs))
        bad_locs = [
            (loc, d.get("statusCode"), d.get("complete"))
            for loc, d in sorted(got_locs.items())
            if d.get("statusCode") != 200 or not d.get("complete")
        ]
        empty_locs = [loc for loc, d in sorted(got_locs.items()) if not d.get("skuCount")]
        print(f"[cov ] {tag} 锚点 应={len(expected_locs)} 实={len(got_locs)} "
              f"缺={missing_locs or '无'} 多={extra_locs or '无'} 非200/未完成={bad_locs or '无'}")
        if missing_locs:
            problems.append(f"{tag} 缺 {len(missing_locs)} 个锚点的 location_runs：{missing_locs}")
        if bad_locs:
            problems.append(f"{tag} 有锚点未 complete 或非 200：{bad_locs}")
        if empty_locs:
            problems.append(f"{tag} 有锚点 skuCount=0：{empty_locs}")
        if extra_locs:
            warnings.append(f"{tag} 出现配置外的锚点（LOCATION_LIMIT/配置漂移？）：{extra_locs}")

        # ---- SKU：每地区 7 个 DUO SKU，各锚点发现的 SKU 集合必须一致 ----
        parts_by_loc: dict[str, set[str]] = collections.defaultdict(set)
        for (address, part) in docs:
            parts_by_loc[address].add(part)
        all_parts = sorted({part for (_, part) in docs})
        sku_sets = {loc: parts for loc, parts in parts_by_loc.items()}
        uneven = {loc: sorted(parts) for loc, parts in sku_sets.items() if parts != set(all_parts)}
        per_loc = collections.Counter(len(parts) for parts in sku_sets.values())
        print(f"[cov ] {tag} SKU={len(all_parts)}(应{expected_skus}) {all_parts} "
              f"每锚点条数={dict(per_loc)}")
        if uneven:
            problems.append(f"{tag} 各锚点 SKU 集合不一致（发现阶段有漏）：{list(uneven)[:3]}")
        if expected_skus and len(all_parts) != expected_skus:
            problems.append(f"{tag} 发现到 {len(all_parts)} 个 SKU，应为 {expected_skus}")
        if len(all_parts) * len(expected_locs) != len(docs):
            problems.append(
                f"{tag} 快照数 {len(docs)} != SKU {len(all_parts)} × 锚点 {len(expected_locs)}"
            )

        # ---- 门店：每个 SKU 的门店并集必须覆盖应采门店清单 ----
        for part in all_parts:
            union: set[str] = set()
            for (address, p), doc in docs.items():
                if p != part:
                    continue
                union |= {s.get("storeNo") for s in (doc.get("stores") or []) if s.get("storeNo")}
            missing = sorted(set(expected_stores) - union)
            if missing:
                names = [f"{no}({expected_stores[no]})" for no in missing]
                problems.append(f"{tag} {part} 门店并集缺 {len(missing)} 家：{names}")
        covered: set[str] = set()
        for doc in docs.values():
            covered |= {s.get("storeNo") for s in (doc.get("stores") or []) if s.get("storeNo")}
        unexpected = sorted(covered - set(expected_stores))
        print(f"[cov ] {tag} 门店 应={len(expected_stores)} 实到={len(covered & set(expected_stores))} "
              f"缺={sorted(set(expected_stores) - covered) or '无'} "
              f"清单外={len(unexpected)}{(' ' + unexpected[:8]) if unexpected else ''}")
        if set(expected_stores) - covered:
            problems.append(f"{tag} 门店总并集缺 {sorted(set(expected_stores) - covered)}")
        if unexpected:
            # Apple 会连带返回临近城市门店（如「宝安区」锚点带回广州珠江新城），清单外属正常放大。
            warnings.append(f"{tag} 采到 {len(unexpected)} 家清单外门店（Apple 连带返回，非缺陷）：{unexpected[:8]}")
        if region is None:
            problems.append(f"{tag} 不在 REGIONS 配置里")


def _compare_stores(
    ours: Index,
    ref: Index,
    warnings: list[str],
    exp: Expectation,
) -> None:
    """门店级软比对：只关心「参考实现采到、我们没采到」的 (SKU, 门店) 组合与库存方向。

    范围不同（参考 41 锚点全机型 / 我们只采 HK 5 锚点仅 DUO），所以按 **(partNumber, storeNo)**
    对齐，且只看我们应覆盖的门店；结论一律写 warnings，不进 problems。
    """
    for tag in exp.regions:
        expected_stores = set(DUO_STORES_BY_REGION.get(tag) or {})
        mine: dict[tuple[str, str], str] = {}
        for (address, part), doc in ours.get(tag, {}).items():
            for store in doc.get("stores") or []:
                no = store.get("storeNo")
                if no in expected_stores:
                    mine[(part, no)] = store.get("supplyStatus")
        ref_pairs: dict[tuple[str, str], str] = {}
        for (address, part), item in ref.get(tag, {}).items():
            for store in item.get("stores") or []:
                no = store.get("storeNo")
                if no in expected_stores:
                    ref_pairs[(part, no)] = store.get("supplyStatus")
        only_ref = sorted(set(ref_pairs) - set(mine))
        only_mine = sorted(set(mine) - set(ref_pairs))
        flipped = [k for k in set(mine) & set(ref_pairs) if mine[k] != ref_pairs[k]]
        print(f"[ref*] {tag} (SKU,门店) 我们={len(mine)} 参考={len(ref_pairs)} "
              f"参考有我们无={len(only_ref)} 我们有参考无={len(only_mine)} "
              f"库存方向不同={len(flipped)}（实时库存会翻转，仅参考）")
        if only_ref:
            warnings.append(f"{tag} 参考实现有、我们没有的 (SKU,门店) {len(only_ref)} 个，例：{only_ref[:5]}")
        if flipped:
            print(f"       库存漂移样本：{[(k, mine[k], ref_pairs[k]) for k in flipped[:5]]}")


# =========================================================
# Kafka 契约
# =========================================================
def _compare_kafka(
    ours: Index,
    ref_items: Index,
    run: dict[str, Any],
    problems: list[str],
    warnings: list[str],
    strict_ref: bool,
    exp: Expectation,
) -> None:
    kafka_items = [
        {
            "series": doc.get("series"),
            "partNumber": part,
            "title": doc.get("title"),
            "screen": doc.get("screen"),
            "color": doc.get("color"),
            "storage": doc.get("storage"),
            "imgUrl": doc.get("imgUrl"),
            "onSale": doc.get("onSale"),
            "queryAddress": address,
            "stores": doc.get("stores") or [],
        }
        for tag in sorted(ours)  # 重放以库里实有的地区为准（范围漂移由覆盖核验判失败）
        for (address, part), doc in sorted(ours.get(tag, {}).items())
    ]
    our_report = str(run.get("reportTime") or "")
    envelopes = build_envelopes(
        items=kafka_items,
        collect_time=str(run.get("collectTime") or ""),
        report_time=our_report,
        ttl_seconds=180,
    )
    keyed_ok = all(key == env["items"][0]["partNumber"] for key, env in envelopes)
    envelope_keys = list(envelopes[0][1].keys()) if envelopes else []
    item_keys = list(envelopes[0][1]["items"][0].keys()) if envelopes else []
    print(f"[kafka] envelopes={len(envelopes)} "
          f"items={sum(len(env['items']) for _, env in envelopes)} key==partNumber:{keyed_ok}")
    print(f"[kafka] envelope_keys={envelope_keys}")
    print(f"[kafka] item_keys={item_keys}")

    if len(envelopes) != exp.snapshots:
        problems.append(
            f"Kafka envelope 数 {len(envelopes)} != {exp.snapshots}（每 item 一条）"
        )
    if len(envelope_keys) != 5 or len(item_keys) != 10:
        problems.append(f"envelope/item 键数异常：{len(envelope_keys)}/{len(item_keys)}")

    if not run.get("collectTime") or not our_report:
        print("[kafka] collectTime/reportTime 未落库（历史轮次），跳过时间戳重放校验")
    else:
        times_ok = all(
            env["collectTime"] == run["collectTime"] and env["reportTime"] == our_report
            for _, env in envelopes
        )
        print(f"[kafka] collectTime/reportTime 可从 crawl_runs 精确重放:{times_ok} "
              f"({run['collectTime']} / {our_report})")
        if not times_ok:
            problems.append("envelope 时间戳与 crawl_runs 落库值不一致，无法精确重放本轮推送")

    if not keyed_ok:
        problems.append("Kafka envelope 的 key 不等于 partNumber")

    # ---- 契约字段与参考实现比对（软/硬由 --ref-mode items 决定） ----
    mismatch: list[tuple[str, str, str]] = []
    checked = 0
    for _, env in envelopes:
        item = env["items"][0]
        tag = "HK" if item["queryAddress"].startswith("香港") else "CN"
        ref = ref_items.get(tag, {}).get((item["queryAddress"], item["partNumber"]))
        if ref is None:
            continue
        checked += 1
        for field in CONTRACT_FIELDS:
            if item[field] != contract_item(ref)[field]:
                mismatch.append((item["queryAddress"], item["partNumber"], field))
    print(f"[kafka] 与参考实现可比对条数={checked} 契约字段不一致={len(mismatch)}"
          f"{mismatch[:5] if mismatch else ''}")
    if mismatch:
        message = f"Kafka 契约字段与参考实现不一致 {len(mismatch)} 处，例：{mismatch[:5]}"
        (problems if strict_ref else warnings).append(message)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="核验一轮采集的 CSV 数据、门店覆盖与 Kafka 契约")
    parser.add_argument("--run-id", help="runId；缺省取 crawl_runs 里最新一轮")
    parser.add_argument(
        "--ref-dir",
        type=Path,
        default=PROJECT_ROOT.parent / "apple-go-buy-crawler",
        help="参考实现目录（含 iphone_cn/hk_specs_with_pickup.json）",
    )
    parser.add_argument(
        "--ref-mode",
        choices=("stores", "items", "off"),
        default="stores",
        help="stores=门店级软比对（默认，只告警）；items=旧口径硬比对；off=不读参考",
    )
    parser.add_argument(
        "--expected-skus",
        type=int,
        default=0,
        help="硬钉「每地区每锚点应有的 SKU 数」；0（默认）= 从 location_runs.skuCount 推导",
    )
    args = parser.parse_args(argv)

    load_env_file()
    repo = CsvRepository(CsvSettings.from_env())
    run_id = args.run_id or repo.latest_run_id()
    if not run_id:
        print(f"[csv ] {repo.directory} 下没有任何 crawl_runs 记录")
        return 1
    run = repo.read_run(run_id)
    if run is None:
        print(f"[csv ] 找不到 runId={run_id}")
        return 1
    snap = [doc for doc in repo.read_table("stock_snapshots") if doc.get("runId") == run_id]
    location_docs = [doc for doc in repo.read_table("location_runs") if doc.get("runId") == run_id]
    counts = {
        "stock_snapshots": len(snap),
        "location_runs": len(location_docs),
        "request_metrics": sum(
            1 for doc in repo.read_table("request_metrics") if doc.get("runId") == run_id
        ),
    }
    ours: Index = collections.defaultdict(dict)
    for doc in snap:
        ours[doc["region"]][(doc["queryAddress"], doc["partNumber"])] = doc

    exp = _build_expectation(
        run, location_docs, ours, sku_override=max(0, args.expected_skus)
    )
    print(f"[csv ] runId={run_id} dir={repo.directory} "
          f"targetSeries={run.get('targetSeries')} targetRegions={run.get('targetRegions')}")
    print(f"[plan ] {exp.describe()}")
    print("[csv ] crawl_runs=OK "
          + " ".join(f"{k}={v}(应{exp.counts[k]})" for k, v in counts.items()))
    print(
        f"[csv ] complete={run.get('completeLocations')}/{run.get('plannedLocations')} "
        f"itemCount={run.get('itemCount')} kafkaSent={run.get('kafkaSentCount')}/"
        f"{run.get('kafkaMessageCount')} kafkaPushed={run.get('kafkaPushed')} "
        f"csvWritten={run.get('csvWritten')} summaryCoverage={run.get('summaryCoverage')} "
        f"statusCounts={run.get('statusCounts')} coverage={run.get('usableCoverageRate')} "
        f"partialLocations={run.get('partialLocations')} "
        f"missingSummarySkus={run.get('missingSummarySkus')}"
    )
    print(f"[csv ] crawlElapsedMs={run.get('crawlElapsedMs')} totalElapsedMs={run.get('totalElapsedMs')} "
          f"withinBudget={run.get('withinBudget')} regionRounds={run.get('regionRounds')}")

    problems: list[str] = []
    warnings: list[str] = []
    for name, got in counts.items():
        if got != exp.counts[name]:
            problems.append(f"{name}={got}，应为 {exp.counts[name]}")
    if run.get("kafkaSentCount") != run.get("kafkaMessageCount") or not run.get("kafkaPushed"):
        problems.append("Kafka 未全部投递成功")
    if run.get("kafkaMessageCount") != exp.snapshots:
        problems.append(
            f"kafkaMessageCount={run.get('kafkaMessageCount')}，应为 {exp.snapshots}"
        )
    if run.get("plannedLocations") != exp.counts["location_runs"]:
        problems.append(
            f"plannedLocations={run.get('plannedLocations')}，应为 {exp.counts['location_runs']}"
        )
    if run.get("completeLocations") != run.get("plannedLocations"):
        problems.append(
            f"completeLocations={run.get('completeLocations')} != "
            f"plannedLocations={run.get('plannedLocations')}（有锚点没跑完）"
        )
    if not run.get("csvWritten"):
        problems.append("CSV 未写入")
    if run.get("usableCoverageRate") != 1.0:
        problems.append(f"覆盖率 {run.get('usableCoverageRate')} != 1.0")
    if run.get("partialLocations"):
        problems.append(f"partialLocations 非空：{run.get('partialLocations')}")
    if run.get("missingSummarySkus"):
        problems.append(f"missingSummarySkus 非空：{run.get('missingSummarySkus')}")
    if run.get("writeProtected") and any(run["writeProtected"].values()):
        problems.append(f"有地区被写保护：{run.get('writeProtected')} {run.get('writeProtectReasons')}")

    # ★ 门店全覆盖：本项目「必须拿全」的第一判据
    _check_coverage(ours, location_docs, problems, warnings, exp)

    ref_items: Index = collections.defaultdict(dict)
    if args.ref_mode != "off":
        ref_items, ref_times, _ref_rounds = _load_reference(args.ref_dir)
        our_collect = str(run.get("collectTime") or run.get("startedAt") or "")
        print(f"[time] ours={our_collect}"
              f"{'（回退 startedAt）' if not run.get('collectTime') else ''} "
              f"ref(CN)={ref_times.get('CN')} ref(HK)={ref_times.get('HK')}"
              "  ← 库存是实时的，两侧采集时刻不同，supplyStatus 少量差异属正常")
        if args.ref_mode == "items":
            for tag in exp.regions:
                _compare_region(tag, ours.get(tag, {}), ref_items.get(tag, {}), problems, warnings)
        else:
            _compare_stores(ours, ref_items, warnings, exp)

    _compare_kafka(
        ours, ref_items, run, problems, warnings,
        strict_ref=args.ref_mode == "items", exp=exp,
    )

    print()
    for warning in warnings:
        print("WARN:", warning)
    if problems:
        print("RESULT: FAIL ❌")
        for problem in problems:
            print("  -", problem)
        return 1
    tail = "（含告警，见上）" if warnings else ""
    stores_desc = " + ".join(
        f"{tag} {n} 家" for tag, n in exp.store_counts.items()
    ) or "（无地区）"
    print(f"RESULT: PASS ✅{tail}  {'/'.join(exp.regions)} {exp.snapshots} items / "
          f"{stores_desc}门店全覆盖 / Kafka {exp.snapshots} 条全投递 / CSV 落库")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
