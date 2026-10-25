from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Any

from company_mq_sdk import MqProducer

from .config import REGIONS, Region, Settings
from .engine.collector import CollectorEngine, RegionCollector
from .feishu import build_message, push_message
from .kafka import KafkaPushResult, close_producer, create_producer, push_envelopes
from .models import PairFetch, RegionCollection, RunSummary
from .report import build_envelopes, envelope_item_count
from .repository import CsvRepository


LOGGER = logging.getLogger(__name__)
TZ_SHANGHAI = timezone(timedelta(hours=8))
# 采集顺序对齐参考实现 main() 的 `for r_code in ["CN", "HK"]`：先全国后香港。
# ★ 必须**顺序**执行（不能 gather）：collector 的地区级打点是 stats_snapshot 的前后差分，
#   两个地区并发会互相污染差分；且共享同一份票池/代理池/线程池，顺序跑才与参考实现等价。
REGION_ORDER = ("CN", "HK")


def _iso_now() -> datetime:
    """上海本地时间（naive）。

    CSV 单元格不带时区，落库的时间一律用本地墙上时间（``isoformat(sep=" ")``），
    这样才和 `runId` 里的本地时间对得上；需要显式时区的字符串走 :func:`_iso_now_aware`。
    """
    return datetime.now(TZ_SHANGHAI).replace(tzinfo=None)


def _iso_now_aware() -> datetime:
    """带 +08:00 的当前时间，给 Kafka 这类需要显式时区的字符串用。"""
    return datetime.now(TZ_SHANGHAI)


# =========================================================
# 指标工具（全部基于 PairFetch 列表，粒度 = (地区, 商圈, 批)）
# =========================================================
def _latency_stats(fetches: list[PairFetch]) -> dict[str, float]:
    values = sorted(fetch.elapsed_ms for fetch in fetches if fetch.elapsed_ms > 0)
    if not values:
        return {"avg": 0.0, "p50": 0.0, "p95": 0.0, "max": 0.0}

    def percentile(ratio: float) -> float:
        index = min(len(values) - 1, max(0, int(len(values) * ratio) - 1))
        return values[index]

    return {
        "avg": round(sum(values) / len(values), 2),
        "p50": round(percentile(0.50), 2),
        "p95": round(percentile(0.95), 2),
        "max": round(values[-1], 2),
    }


def _slowest_locations(fetches: list[PairFetch], limit: int = 5) -> list[dict[str, Any]]:
    ordered = sorted(fetches, key=lambda item: item.elapsed_ms, reverse=True)
    return [
        {
            "region": item.region,
            "location": item.location,
            "batchIndex": item.batch_index,
            "status": item.status,
            "latencyMs": round(item.elapsed_ms, 2),
            "proxy": item.proxy,
        }
        for item in ordered[:limit]
    ]


def _response_kinds(fetches: list[PairFetch]) -> dict[str, int]:
    kinds: Counter[str] = Counter()
    for fetch in fetches:
        if fetch.status == 200:
            kinds["ok"] += 1
        elif fetch.status == 0:
            kinds["transport_error"] += 1
        elif fetch.status == 541:
            kinds["rate_limited"] += 1
        else:
            kinds[f"http_{fetch.status}"] += 1
    return dict(kinds)


# =========================================================
# 落库文档构造
# =========================================================
def _build_stock_docs(
    *,
    run_id: str,
    collections: dict[str, RegionCollection],
    collected_at: datetime,
) -> list[dict[str, Any]]:
    """把每个地区的 items 展平成 stock_snapshots 文档。

    ★ **包含 stores 为空的 item**：CN 的「陕西 西安 碑林区 / 广西 南宁 青秀区 /
      贵州 贵阳 南明区」三个商圈 Apple 恒返回 0 家门店，但它们仍是合法的
      (商圈 × SKU) 组合，必须落库并推 Kafka（与参考实现一致）。
    ★ 唯一键 = (runId, region, queryAddress, partNumber) → 满轮 46 商圈 × 40 SKU = 1840 条。
    ★ write_protected 的地区整段跳过（保留上轮完整数据，不写残缺）。
    """
    docs: list[dict[str, Any]] = []
    for code, collection in collections.items():
        if collection.write_protected:
            continue
        region: Region | None = REGIONS.get(code)
        for location, items in collection.items_by_location.items():
            for item in items:
                stores = item.get("stores") or []
                available_count = sum(
                    1 for store in stores if store.get("supplyStatus") == "available"
                )
                query_address = item.get("queryAddress") or (
                    region.query_address(location) if region is not None else location
                )
                docs.append({
                    "runId": run_id,
                    "region": code,
                    "location": location,
                    "queryAddress": query_address,
                    "partNumber": item.get("partNumber") or "",
                    "title": item.get("title") or "",
                    "series": item.get("series") or "",
                    "screen": item.get("screen"),
                    "color": item.get("color") or "",
                    "storage": item.get("storage") or "",
                    "imgUrl": item.get("imgUrl"),
                    "onSale": bool(item.get("onSale", True)),
                    "available": available_count > 0,
                    "availableStoreCount": available_count,
                    "storeCount": len(stores),
                    "stores": stores,
                    "collectedAt": collected_at,
                    "source": "apple-official",
                })
    return docs


def _stock_preview(
    stock_docs: list[dict[str, Any]], per_region: int = 4
) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for doc in stock_docs:
        grouped.setdefault(str(doc.get("region") or ""), []).append(doc)

    selected: list[dict[str, Any]] = []
    for region_code in sorted(grouped):
        selected.extend(grouped[region_code][:per_region])

    preview: list[dict[str, Any]] = []
    for doc in selected:
        stores = doc.get("stores") or []
        interesting = [
            store for store in stores if store.get("supplyStatus") == "available"
        ][:3]
        if not interesting:
            interesting = stores[:1]
        preview.append({
            "region": doc.get("region"),
            "location": doc.get("location"),
            "partNumber": doc.get("partNumber"),
            "title": doc.get("title"),
            "storage": doc.get("storage"),
            "color": doc.get("color"),
            "available": doc.get("available"),
            "availableStoreCount": doc.get("availableStoreCount"),
            "storeCount": doc.get("storeCount"),
            "stores": [
                {
                    "storeNo": store.get("storeNo"),
                    "storeName": store.get("storeName"),
                    "supplyStatus": store.get("supplyStatus"),
                    "pickupTip": store.get("pickupTip"),
                }
                for store in interesting
            ],
        })
    return preview


def _build_location_docs(
    *,
    run_id: str,
    collections: dict[str, RegionCollection],
    collected_at: datetime,
) -> list[dict[str, Any]]:
    """按 (地区, 商圈) 聚合本轮的批次抓取结果 → location_runs 文档（唯一键 runId+region+location）。"""
    docs: list[dict[str, Any]] = []
    for code, collection in collections.items():
        region = REGIONS.get(code)
        by_location: dict[str, list[PairFetch]] = {}
        for fetch in collection.fetches:
            by_location.setdefault(fetch.location, []).append(fetch)
        complete_locs = set(collection.complete_locations)
        all_locations = set(collection.items_by_location) | set(by_location)
        for location in sorted(all_locations):
            fetches = by_location.get(location, [])
            items = collection.items_by_location.get(location, [])
            statuses = [fetch.status for fetch in fetches]
            all_ok = bool(fetches) and all(status == 200 for status in statuses)
            if all_ok:
                status_code = 200
            else:
                status_code = next((s for s in statuses if s != 200), 0)
            complete = location in complete_locs
            docs.append({
                "runId": run_id,
                "region": code,
                "location": location,
                "queryAddress": region.query_address(location) if region else location,
                "complete": complete,
                "usable": complete,
                "statusCode": status_code,
                "latencyMs": round(sum(f.elapsed_ms for f in fetches), 2),
                "batchCount": len(fetches),
                "storeCount": max((len(it.get("stores") or []) for it in items), default=0),
                "skuCount": len(items),
                "writeProtected": collection.write_protected,
                "error": next((f.error for f in fetches if f.error), ""),
                "collectedAt": collected_at,
            })
    return docs


def _build_metric_docs(
    *,
    run_id: str,
    collections: dict[str, RegionCollection],
    collected_at: datetime,
) -> list[dict[str, Any]]:
    """每个 PairFetch 一条 request_metrics 文档（粒度 = 地区 × 商圈 × 批）。"""
    docs: list[dict[str, Any]] = []
    for collection in collections.values():
        for fetch in collection.fetches:
            docs.append({
                "runId": run_id,
                "region": fetch.region,
                "location": fetch.location,
                "batchIndex": fetch.batch_index,
                "statusCode": fetch.status,
                "latencyMs": round(fetch.elapsed_ms, 2),
                "proxy": fetch.proxy,
                "attempt": fetch.attempt,
                "storeCount": fetch.store_count,
                "error": fetch.error,
                "collectedAt": collected_at,
            })
    return docs


# =========================================================
# 目标商圈 / producer
# =========================================================
def _target_locations(settings: Settings) -> dict[str, list[str]]:
    """本轮要采的 ``{地区码: [定位锚点, ...]}``。

    ★ 地区开关是 ``settings.target_regions``（``TARGET_REGIONS``，例如只采 HK）；
      ``REGIONS`` 始终是全量目录，只负责提供地区配置，不代表本轮要跑。
    """
    wanted = set(settings.target_regions)
    return {
        code: list(
            region.locations[:settings.location_limit]
            if settings.location_limit is not None
            else region.locations
        )
        for code, region in REGIONS.items()
        if code in wanted
    }


def _make_producer(settings: Settings) -> MqProducer | None:
    if settings.kafka is None or not settings.write_kafka or settings.dry_run:
        return None
    return create_producer(settings.kafka)


# =========================================================
# Kafka 推送
# =========================================================
async def _push_kafka(
    *,
    settings: Settings,
    producer: MqProducer | None,
    items: list[dict[str, Any]],
    collect_time: str,
    report_time: str,
) -> KafkaPushResult:
    """把本轮全部 items 转成 `stock-report` envelope 并投递 Kafka。

    契约与参考实现 :func:`push_items_to_kafka` 完全一致：**每个 item 一条 envelope，
    key = partNumber**。任何失败都收敛成 KafkaPushResult，不向上抛，保证采集与
    CSV 落库不受影响。
    """
    kafka = settings.kafka
    if kafka is None:
        return KafkaPushResult.disabled(settings.kafka_error or "Kafka 未启用")
    if producer is None:
        return KafkaPushResult.disabled("Kafka producer 不可用")

    keyed_envelopes = build_envelopes(
        items=items,
        collect_time=collect_time,
        report_time=report_time,
        ttl_seconds=kafka.ttl_seconds,
    )
    result = await asyncio.to_thread(
        push_envelopes,
        producer,
        kafka.topic,
        keyed_envelopes,
        flush_timeout=kafka.flush_timeout_seconds,
    )
    LOGGER.info(
        "Kafka topic=%s envelope=%s/%s items=%s ok=%s 耗时=%.2fms",
        kafka.topic,
        result.sent_count,
        result.message_count,
        envelope_item_count(keyed_envelopes),
        result.ok,
        result.elapsed_ms,
    )
    return result


# =========================================================
# 单轮采集
# =========================================================
async def _collect_cycle(
    *,
    settings: Settings,
    repo: CsvRepository | None,
    engine: CollectorEngine,
    executor: ThreadPoolExecutor,
    target_locations: dict[str, list[str]],
    producer: MqProducer | None = None,
    round_index: int = 0,
    base_errors: list[str] | None = None,
) -> dict[str, Any]:
    run_id = f"{_iso_now():%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:8]}"
    started_at = _iso_now()
    collect_time = _iso_now_aware().isoformat(timespec="seconds")
    loop = asyncio.get_running_loop()
    cycle_started = loop.time()
    # deadline 是 time.monotonic() 基准；RegionCollector 内部会再加 hard_deadline_grace。
    deadline = time.monotonic() + settings.budget_seconds

    # ---------- 顺序采集 CN → HK（共享 engine / executor / 票池 / 代理池） ----------
    collections: dict[str, RegionCollection] = {}
    errors = list(base_errors or [])
    for code in REGION_ORDER:
        region = REGIONS.get(code)
        if region is None:
            continue
        # ★ 不在本轮 ``TARGET_REGIONS`` 里的地区**整段跳过**（连 RegionCollector 都不建）：
        #   否则会产出一个 0 锚点的空 collection，把 ``collections`` / ``plannedLocations`` /
        #   ``regionRounds`` / ``writeProtected`` 全染上一个「CN 存在但什么都没采」的假地区。
        if code not in target_locations:
            LOGGER.info("[%s] 不在 TARGET_REGIONS 内，跳过整个地区", code)
            continue
        locations = target_locations.get(code, [])
        collector = RegionCollector(engine, region, locations)
        try:
            # ★ 已知遗留问题（Bug D，2026-10-24 实测留档，暂不修）：``to_thread`` 里的
            #   ``collector.collect`` **不可取消**。SIGTERM/Ctrl+C 到达时主协程在这个 await
            #   上抛 ``CancelledError`` → 走 finally 调 ``engine.stop()``（minter 当秒即被
            #   终止、代理池静音并落闩锁），但底下这个线程还在继续采集，
            #   ``asyncio.run()`` 收尾时的 ``loop.shutdown_default_executor()`` 必须等它跑完。
            #   实测 ``--location-limit 1`` 启动 15s 后 SIGTERM：退出码是干净的 143，
            #   但进程要 47s 才消失，其中
            #     17:49:43 SIGTERM（minter 已终止）→ 17:50:12 阶段1 才结束（29s）
            #     → 17:50:18/24/30 「SKU 发现第 1/2/3 次被限流」重试（18s）
            #   那 3 次重试来自 :meth:`RegionCollector.collect` 的 ``discovery_retries``
            #   循环，它**没有任何 abort/deadline 检查**；而代理池已被 stop，
            #   ``acquire()`` 立刻返回 None，于是每次重试都判定为「代理池耗尽」再退避。
            #   真要修，得给采集链路加一个中断闸门（``engine.stop()`` 置标志，
            #   在 SKU 发现重试循环 / 波次调度 / acquire 空转处检查），属热路径改动。
            collection = await asyncio.to_thread(
                collector.collect, executor, deadline=deadline, round_index=round_index
            )
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - 单地区异常不拖垮另一地区与落库
            LOGGER.exception("[%s] 采集异常，标记写保护后继续", code)
            errors.append(f"{code} 采集异常: {type(exc).__name__}: {exc}")
            collection = RegionCollection(
                region=code,
                write_protected=True,
                write_protect_reason=f"{type(exc).__name__}: {exc}",
                errors=[f"{code}: {type(exc).__name__}: {exc}"],
            )
        collections[code] = collection
        errors.extend(collection.errors)

    crawl_elapsed_ms = (loop.time() - cycle_started) * 1000
    collected_at = _iso_now()

    # ---------- 汇总 items（跳过写保护地区） ----------
    all_items: list[dict[str, Any]] = []
    for code, collection in collections.items():
        if collection.write_protected:
            continue
        all_items.extend(collection.items)

    all_fetches = [fetch for c in collections.values() for fetch in c.fetches]
    stock_docs = _build_stock_docs(
        run_id=run_id, collections=collections, collected_at=collected_at
    )
    stock_preview = _stock_preview(stock_docs)
    location_docs = _build_location_docs(
        run_id=run_id, collections=collections, collected_at=collected_at
    )
    metric_docs = _build_metric_docs(
        run_id=run_id, collections=collections, collected_at=collected_at
    )

    status_counts = Counter(str(fetch.status) for fetch in all_fetches)
    engine_stats: dict[str, int] = {}
    for collection in collections.values():
        for key, value in collection.stats.items():
            engine_stats[key] = engine_stats.get(key, 0) + value

    planned_locations = sum(len(locs) for locs in target_locations.values())
    complete_locations = sum(len(c.complete_locations) for c in collections.values())
    available_items = sum(
        c.available_items for c in collections.values() if not c.write_protected
    )

    summary = RunSummary(
        run_id=run_id,
        started_at=started_at,
        finished_at=_iso_now(),
        budget_seconds=settings.budget_seconds,
        crawl_elapsed_ms=crawl_elapsed_ms,
        total_elapsed_ms=crawl_elapsed_ms,
        planned_locations=planned_locations,
        # complete / usable 都取「所有 SKU 概要齐全的商圈」，**不要求有门店**
        # （碑林区/青秀区/南明区 恒 0 门店仍算可用）→ 满轮 usableCoverageRate == 1.0。
        complete_locations=complete_locations,
        usable_locations=complete_locations,
        sku_counts={code: len(c.skus) for code, c in collections.items()},
        request_count=len(all_fetches),
        status_counts=dict(status_counts),
        response_kinds=_response_kinds(all_fetches),
        latency_ms=_latency_stats(all_fetches),
        slowest_locations=_slowest_locations(all_fetches),
        workers_ready={code: (0 if c.write_protected else 1) for code, c in collections.items()},
        stock_document_count=len(stock_docs),
        within_budget=crawl_elapsed_ms <= settings.budget_seconds * 1000,
        errors=errors,
        summary_coverage={
            code: (0.0 if c.write_protected else c.summary_coverage)
            for code, c in collections.items()
        },
        missing_summary_skus={
            code: list(c.missing_summary_skus)
            for code, c in collections.items()
            if c.missing_summary_skus
        },
    )
    run_doc = summary.to_doc()
    run_doc["round"] = round_index
    run_doc["targetSeries"] = list(settings.target_series)
    # 本轮实际采集的地区（``TARGET_REGIONS``）：核验脚本与事后排查都靠它对齐口径。
    run_doc["targetRegions"] = list(settings.target_regions)
    run_doc["stockPreview"] = stock_preview
    run_doc["engineStats"] = engine_stats
    run_doc["itemCount"] = len(all_items)
    run_doc["availableItems"] = available_items
    run_doc["regionElapsedMs"] = {
        code: round(c.elapsed_ms, 2) for code, c in collections.items()
    }
    run_doc["regionRounds"] = {code: c.rounds for code, c in collections.items()}
    # 批次不全的商圈（stores 有静默缺口）→ 不计入 completeLocations，strict 会因此非零退出
    run_doc["partialLocations"] = {
        code: list(c.partial_locations) for code, c in collections.items() if c.partial_locations
    }
    run_doc["writeProtected"] = {
        code: c.write_protected for code, c in collections.items()
    }
    run_doc["writeProtectReasons"] = {
        code: c.write_protect_reason for code, c in collections.items() if c.write_protect_reason
    }

    # ---------- CSV 落库 ----------
    write_started = loop.time()
    if repo is not None:
        await asyncio.to_thread(
            repo.write_run,
            run_doc=run_doc,
            stock_docs=stock_docs,
            location_docs=location_docs,
            metric_docs=metric_docs,
        )
    csv_write_ms = (loop.time() - write_started) * 1000 if repo is not None else 0.0

    # ---------- Kafka 推送（与 CSV 并行不阻断：任一失败都不影响另一个） ----------
    report_time = _iso_now_aware().isoformat(timespec="seconds")
    kafka_result = await _push_kafka(
        settings=settings,
        producer=producer,
        items=all_items,
        collect_time=collect_time,
        report_time=report_time,
    )

    # ---------- 飞书播报 ----------
    feishu_message = build_message(run_doc, stock_docs)
    feishu_result = await asyncio.to_thread(
        push_message,
        settings.feishu_webhook_url,
        feishu_message,
        timeout_seconds=settings.feishu_timeout_ms / 1000,
    )

    total_elapsed_ms = (loop.time() - cycle_started) * 1000
    final_fields = {
        "round": round_index,
        # Kafka envelope 的两个时间戳一并落库：crawl_runs 单条文档即可精确重放本轮推送内容
        # （带 +08:00 的 ISO 字符串，与 envelope 里的字节完全一致；区别于 naive 的 startedAt）。
        "collectTime": collect_time,
        "reportTime": report_time,
        "totalElapsedMs": round(total_elapsed_ms, 2),
        "csvWriteMs": round(csv_write_ms, 2),
        "csvWritten": repo is not None,
        "kafkaPushed": kafka_result.ok,
        "kafkaMessageCount": kafka_result.message_count,
        "kafkaSentCount": kafka_result.sent_count,
        "kafkaPushMs": round(kafka_result.elapsed_ms, 2),
        "kafkaTopic": settings.kafka.topic if settings.kafka is not None else "",
        "kafkaError": kafka_result.error,
        "crawlWithinBudget": crawl_elapsed_ms <= settings.budget_seconds * 1000,
        "totalWithinBudget": total_elapsed_ms <= settings.budget_seconds * 1000,
        "withinBudget": total_elapsed_ms <= settings.budget_seconds * 1000,
        "feishuPushed": feishu_result.ok,
        "feishuElapsedMs": round(feishu_result.elapsed_ms, 2),
        "feishuError": feishu_result.error,
    }
    run_doc.update(final_fields)
    if repo is not None:
        await asyncio.to_thread(repo.update_run, run_id, final_fields)
    return run_doc


# =========================================================
# 入口：单轮 / 常驻调度
# =========================================================
async def run(settings: Settings) -> dict[str, Any]:
    repo: CsvRepository | None = None
    producer: MqProducer | None = None
    engine = CollectorEngine(settings)
    executor = ThreadPoolExecutor(max_workers=settings.max_workers)
    if settings.csv is not None and settings.write_csv and not settings.dry_run:
        repo = CsvRepository(settings.csv)
        await asyncio.to_thread(repo.prepare)
    producer = await asyncio.to_thread(_make_producer, settings)
    try:
        # 票池 → 铸票进程 → 等首票 → 代理池（阻塞式预热，跑在 to_thread 里）。
        await asyncio.to_thread(engine.start)
        target_locations = _target_locations(settings)
        return await _collect_cycle(
            settings=settings,
            repo=repo,
            engine=engine,
            executor=executor,
            target_locations=target_locations,
            producer=producer,
            round_index=0,
        )
    finally:
        executor.shutdown(wait=False)
        await asyncio.to_thread(engine.stop)
        await asyncio.to_thread(close_producer, producer)


async def run_scheduler(
    settings: Settings,
    *,
    interval_seconds: float,
    max_cycles: int = 0,
) -> dict[str, Any]:
    interval_seconds = max(1.0, interval_seconds)
    repo: CsvRepository | None = None
    producer: MqProducer | None = None
    engine = CollectorEngine(settings)
    executor = ThreadPoolExecutor(max_workers=settings.max_workers)
    if settings.csv is not None and settings.write_csv and not settings.dry_run:
        repo = CsvRepository(settings.csv)
        await asyncio.to_thread(repo.prepare)
    producer = await asyncio.to_thread(_make_producer, settings)
    try:
        await asyncio.to_thread(engine.start)
        target_locations = _target_locations(settings)
        LOGGER.info(
            "常驻轮换采集启动 interval=%ss max_workers=%s planned=%s",
            interval_seconds,
            settings.max_workers,
            sum(len(locs) for locs in target_locations.values()),
        )
        loop = asyncio.get_running_loop()
        next_start = loop.time()
        cycle_index = 0
        last_result: dict[str, Any] = {}
        while max_cycles <= 0 or cycle_index < max_cycles:
            now = loop.time()
            if now < next_start:
                await asyncio.sleep(next_start - now)
            cycle_index += 1
            cycle_started = loop.time()
            try:
                result = await _collect_cycle(
                    settings=settings,
                    repo=repo,
                    engine=engine,
                    executor=executor,
                    target_locations=target_locations,
                    producer=producer,
                    round_index=cycle_index - 1,
                )
                result["scheduleCycle"] = cycle_index
                result["scheduleIntervalSeconds"] = interval_seconds
                last_result = result
                LOGGER.info(
                    "调度轮次=%s 覆盖=%s/%s items=%s 有货=%s kafka=%s 耗时=%.2fs",
                    cycle_index,
                    result.get("usableLocations"),
                    result.get("plannedLocations"),
                    result.get("itemCount"),
                    result.get("availableItems"),
                    result.get("kafkaSentCount"),
                    loop.time() - cycle_started,
                )
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 - 单轮失败不终止常驻调度
                LOGGER.exception("调度轮次=%s 失败，继续下一轮", cycle_index)

            next_start += interval_seconds
            if next_start < loop.time():
                next_start = loop.time()
        return last_result
    finally:
        executor.shutdown(wait=False)
        await asyncio.to_thread(engine.stop)
        await asyncio.to_thread(close_producer, producer)
