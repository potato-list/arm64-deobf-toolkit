from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class PairFetch:
    """阶段2 的最小请求单元 = (地区, 商圈, 批次) 的一次抓取结果。"""

    region: str
    location: str
    batch_index: int
    status: int
    elapsed_ms: float
    store_count: int = 0
    error: str = ""
    proxy: str = ""
    attempt: int = 0

    @property
    def ok(self) -> bool:
        return self.status == 200


@dataclass
class RegionCollection:
    """单地区一整轮的采集结果（阶段1 概要 + 阶段2 库存 + 打点）。"""

    region: str
    skus: tuple[str, ...] = ()
    summary_map: dict[str, dict[str, Any]] = field(default_factory=dict)
    items_by_location: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    fetches: list[PairFetch] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    rounds: int = 0
    total_pairs: int = 0
    done_pairs: int = 0
    retried_pairs: int = 0
    # 批次不全的商圈（>=1 批成功但 < 全部批）：这些商圈的 stores 有静默缺口，
    # 绝不能计入 complete_locations（参考实现 Task 13.8「静默丢批盲区」的可见化）。
    partial_locations: tuple[str, ...] = ()
    # 阶段1 未取到概要的 SKU：会从该地区所有商圈的 items 里消失（真丢数据，必须可见）
    missing_summary_skus: tuple[str, ...] = ()
    write_protected: bool = False
    write_protect_reason: str = ""
    stats: dict[str, int] = field(default_factory=dict)
    elapsed_ms: float = 0.0

    @property
    def items(self) -> list[dict[str, Any]]:
        """按商圈顺序展开的全部 items（Kafka / CSV 的唯一数据源）。"""
        return [item for items in self.items_by_location.values() for item in items]

    @property
    def complete_locations(self) -> list[str]:
        """真正完整可用的商圈 = 概要齐全 **且** 全部批次都拿到 200。

        两个条件缺一不可：
        1. ``len(items) >= len(skus)``：阶段1 概要齐全（items 由 summary_map 展开）。
        2. ``location not in partial_locations``：阶段2 该商圈的每一批都成功回报。
           只看条件 1 会把「丢了 1/3 批」的商圈误判成完整 —— 那 20 个 SKU 的
           ``stores`` 会是空数组，与「Apple 恒返回 0 家门店」的合法空结果无法区分。

        注意：**不要求有门店**。CN 的「陕西 西安 碑林区 / 广西 南宁 青秀区 /
        贵州 贵阳 南明区」三个商圈 Apple 恒返回 0 家门店，仍算完整可用。
        """
        expected = len(self.skus)
        partial = set(self.partial_locations)
        return [
            location
            for location, items in self.items_by_location.items()
            if expected and len(items) >= expected and location not in partial
        ]

    @property
    def summary_coverage(self) -> float:
        """阶段1 概要覆盖率 = 拿到概要的 SKU / 发现的目标 SKU（满轮应为 1.0）。"""
        if not self.skus:
            return 0.0
        return len(self.summary_map) / len(self.skus)

    @property
    def available_items(self) -> int:
        return sum(
            1
            for item in self.items
            for store in (item.get("stores") or [])
            if store.get("supplyStatus") == "available"
        )


@dataclass(frozen=True)
class RunSummary:
    run_id: str
    started_at: datetime
    finished_at: datetime
    budget_seconds: float
    crawl_elapsed_ms: float
    total_elapsed_ms: float
    planned_locations: int
    complete_locations: int
    usable_locations: int
    sku_counts: dict[str, int]
    request_count: int
    status_counts: dict[str, int]
    response_kinds: dict[str, int]
    latency_ms: dict[str, float]
    slowest_locations: list[dict[str, Any]]
    workers_ready: dict[str, int]
    stock_document_count: int
    within_budget: bool
    errors: list[str]
    # 每地区阶段1 概要覆盖率（40/40 = 1.0）；< 1.0 说明有机型从全部商圈消失
    summary_coverage: dict[str, float] = field(default_factory=dict)
    # 每地区未取到概要的 SKU 清单（空 = 无缺口）
    missing_summary_skus: dict[str, list[str]] = field(default_factory=dict)

    @property
    def coverage_rate(self) -> float:
        if not self.planned_locations:
            return 0.0
        return self.complete_locations / self.planned_locations

    @property
    def usable_coverage_rate(self) -> float:
        if not self.planned_locations:
            return 0.0
        return self.usable_locations / self.planned_locations

    @property
    def ban_count(self) -> int:
        return sum(self.status_counts.get(str(code), 0) for code in (403, 429, 541))

    @property
    def ban_rate(self) -> float:
        if not self.request_count:
            return 0.0
        return self.ban_count / self.request_count

    @property
    def challenge_count(self) -> int:
        return sum(
            count for kind, count in self.response_kinds.items()
            if kind == "html_challenge"
        )

    def to_doc(self) -> dict[str, Any]:
        return {
            "runId": self.run_id,
            "startedAt": self.started_at,
            "finishedAt": self.finished_at,
            "budgetSeconds": self.budget_seconds,
            "crawlElapsedMs": round(self.crawl_elapsed_ms, 2),
            "totalElapsedMs": round(self.total_elapsed_ms, 2),
            "withinBudget": self.within_budget,
            "plannedLocations": self.planned_locations,
            "completeLocations": self.complete_locations,
            "coverageRate": round(self.coverage_rate, 4),
            "usableLocations": self.usable_locations,
            "usableCoverageRate": round(self.usable_coverage_rate, 4),
            "skuCounts": self.sku_counts,
            "requestCount": self.request_count,
            "statusCounts": self.status_counts,
            "responseKinds": self.response_kinds,
            "latencyMs": self.latency_ms,
            "slowestLocations": self.slowest_locations,
            "banCount": self.ban_count,
            "banRate": round(self.ban_rate, 4),
            "challengeCount": self.challenge_count,
            "workersReady": self.workers_ready,
            "stockDocumentCount": self.stock_document_count,
            "summaryCoverage": {k: round(v, 4) for k, v in self.summary_coverage.items()},
            "missingSummarySkus": self.missing_summary_skus,
            "errors": self.errors[:50],
            "targetSeries": "iphone-duo",
        }
