from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

import requests  # type: ignore[import-untyped]


LOGGER = logging.getLogger(__name__)
MAX_MESSAGE_CHARS = 18_000


@dataclass(frozen=True)
class FeishuPushResult:
    ok: bool
    elapsed_ms: float
    error: str = ""


def _format_status_counts(counts: dict[str, Any]) -> str:
    if not counts:
        return "-"
    return ", ".join(f"{code}:{count}" for code, count in sorted(counts.items()))


def build_message(
    run_doc: dict[str, Any],
    stock_docs: list[dict[str, Any]],
    *,
    max_available_items: int = 20,
) -> str:
    planned = int(run_doc.get("plannedLocations") or 0)
    usable = int(run_doc.get("usableLocations") or 0)
    rate = float(run_doc.get("usableCoverageRate") or 0) * 100
    crawl_seconds = float(run_doc.get("crawlElapsedMs") or 0) / 1000
    total_seconds = float(run_doc.get("totalElapsedMs") or 0) / 1000
    lines = [
        "iPhone Duo 到店库存巡检",
        f"时间：{run_doc.get('startedAt', '')}",
        f"Run：{run_doc.get('runId', '')}",
        f"覆盖：{usable}/{planned} 商圈（{rate:.1f}%）",
        f"请求：{run_doc.get('requestCount', 0)}  "
        f"状态：{_format_status_counts(run_doc.get('statusCounts') or {})}",
        f"耗时：采集 {crawl_seconds:.2f}s / 总计 {total_seconds:.2f}s",
        f"CSV：{'已写入' if run_doc.get('csvWritten') else '未写入'}  "
        f"库存文档：{run_doc.get('stockDocumentCount', 0)}",
        f"Kafka：{'已推送' if run_doc.get('kafkaPushed') else '未推送'}  "
        f"消息：{run_doc.get('kafkaSentCount', 0)}/{run_doc.get('kafkaMessageCount', 0)}  "
        f"Topic：{run_doc.get('kafkaTopic') or '-'}",
    ]

    available_docs = [doc for doc in stock_docs if doc.get("available")]
    lines.append(f"可购 SKU：{len(available_docs)}")
    if not available_docs:
        lines.append("本轮暂无现货")
    else:
        for doc in available_docs[:max_available_items]:
            stores = [
                store for store in (doc.get("stores") or [])
                if store.get("supplyStatus") == "available"
            ]
            store_text = "、".join(
                f"{store.get('storeName') or store.get('storeNo')}"
                f"({store.get('pickupTip') or '可自提'})"
                for store in stores[:3]
            )
            lines.append(
                f"[{doc.get('region')}] {doc.get('location')} "
                f"{doc.get('partNumber')} {doc.get('title')}："
                f"{len(stores)} 家店 {store_text}"
            )
        if len(available_docs) > max_available_items:
            lines.append(
                f"……其余 {len(available_docs) - max_available_items} 条见 CSV"
            )

    errors = run_doc.get("errors") or []
    if errors:
        lines.append(f"最近错误：{str(errors[-1])[:300]}")
    return "\n".join(lines)[:MAX_MESSAGE_CHARS]


def push_message(
    webhook_url: str,
    message: str,
    *,
    timeout_seconds: float = 5.0,
) -> FeishuPushResult:
    if not webhook_url:
        return FeishuPushResult(False, 0.0, "未配置 FEISHU_WEBHOOK_URL")

    started = time.monotonic()
    session = requests.Session()
    session.trust_env = False
    try:
        response = session.post(
            webhook_url,
            json={"msg_type": "text", "content": {"text": message}},
            timeout=timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        code = payload.get("code", payload.get("StatusCode", -1))
        if code != 0:
            error = payload.get("msg") or payload.get("StatusMessage") or str(payload)
            raise RuntimeError(f"飞书返回 {code}: {error}")
        elapsed_ms = (time.monotonic() - started) * 1000
        LOGGER.info("飞书推送成功 elapsed=%.0fms", elapsed_ms)
        return FeishuPushResult(True, elapsed_ms)
    except Exception as exc:
        elapsed_ms = (time.monotonic() - started) * 1000
        LOGGER.warning("飞书推送失败: %s", exc)
        return FeishuPushResult(False, elapsed_ms, str(exc))
    finally:
        session.close()
