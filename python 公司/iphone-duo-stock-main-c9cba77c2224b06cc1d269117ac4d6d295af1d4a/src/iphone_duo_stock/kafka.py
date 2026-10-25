"""Kafka 适配层：把 `stock-report` envelope 投递到公司 MQ 集群。

与 CSV 落库并行，任一目标失败都不阻断另一个目标。
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Sequence

from company_mq_sdk import MqConfig, MqProducer, MqProduceError

from .config import KafkaSettings


LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class KafkaPushResult:
    ok: bool
    message_count: int
    sent_count: int
    elapsed_ms: float
    error: str = ""

    @classmethod
    def disabled(cls, message: str, *, message_count: int = 0) -> "KafkaPushResult":
        return cls(ok=False, message_count=message_count, sent_count=0, elapsed_ms=0.0, error=message)


def build_mq_config(settings: KafkaSettings) -> MqConfig:
    return MqConfig(
        bootstrap_servers=settings.bootstrap_servers,
        username=settings.username or None,
        password=settings.password or None,
        security_protocol=settings.security_protocol or None,
        client_id=settings.client_id or None,
        sasl_mechanism=settings.sasl_mechanism or "PLAIN",
        ssl_ca_location=settings.ssl_ca_location or None,
    )


def create_producer(settings: KafkaSettings) -> MqProducer | None:
    """创建常驻 producer；失败时记录日志并返回 None，让主流程降级为「只写 CSV」。"""
    try:
        producer = MqProducer(build_mq_config(settings))
    except Exception as exc:
        LOGGER.warning("Kafka producer 创建失败，本轮跳过推送: %s: %s", type(exc).__name__, exc)
        return None
    LOGGER.info(
        "Kafka producer 就绪 topic=%s bootstrap=%s",
        settings.topic,
        settings.bootstrap_servers,
    )
    return producer


def push_envelopes(
    producer: MqProducer,
    topic: str,
    keyed_envelopes: Sequence[tuple[str, dict[str, Any]]],
    *,
    flush_timeout: float,
) -> KafkaPushResult:
    """同步发送并 flush；所有异常都收敛成 KafkaPushResult，不向上抛。"""
    if not keyed_envelopes:
        return KafkaPushResult(ok=True, message_count=0, sent_count=0, elapsed_ms=0.0)

    started = time.perf_counter()
    try:
        producer.reset_stats()
        for key, envelope in keyed_envelopes:
            producer.send(topic, envelope, key=key.encode("utf-8"))
        producer.flush(flush_timeout)
    except MqProduceError as exc:
        elapsed_ms = (time.perf_counter() - started) * 1000
        detail = "; ".join(
            f"key={item.key} err={item.error}" for item in exc.failures[:5]
        )
        LOGGER.warning(
            "Kafka 部分投递失败 %d/%d 条: %s", len(exc.failures), len(keyed_envelopes), detail
        )
        return KafkaPushResult(
            ok=False,
            message_count=len(keyed_envelopes),
            sent_count=len(producer.deliveries),
            elapsed_ms=elapsed_ms,
            error=f"{type(exc).__name__}: {exc}",
        )
    except Exception as exc:
        # 含 MqFlushTimeoutError：统一降级，不让推送拖垮采集与 CSV 落库。
        elapsed_ms = (time.perf_counter() - started) * 1000
        LOGGER.warning("Kafka 推送失败: %s: %s", type(exc).__name__, exc)
        return KafkaPushResult(
            ok=False,
            message_count=len(keyed_envelopes),
            sent_count=len(producer.deliveries),
            elapsed_ms=elapsed_ms,
            error=f"{type(exc).__name__}: {exc}",
        )

    elapsed_ms = (time.perf_counter() - started) * 1000
    return KafkaPushResult(
        ok=True,
        message_count=len(keyed_envelopes),
        sent_count=len(producer.deliveries),
        elapsed_ms=elapsed_ms,
    )


def close_producer(producer: MqProducer | None) -> None:
    if producer is None:
        return
    try:
        producer.close()
    except Exception as exc:
        LOGGER.warning("Kafka producer 关闭失败: %s: %s", type(exc).__name__, exc)
