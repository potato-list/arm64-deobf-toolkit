from __future__ import annotations

from iphone_duo_stock.feishu import build_message


def _run_doc() -> dict:
    return {
        "runId": "run-1",
        "startedAt": "2026-10-23 13:00:00",
        "plannedLocations": 46,
        "usableLocations": 45,
        "usableCoverageRate": 0.9783,
        "requestCount": 46,
        "statusCounts": {"200": 45, "541": 1},
        "crawlElapsedMs": 12345.6,
        "totalElapsedMs": 12500.0,
        "csvWritten": True,
        "stockDocumentCount": 360,
        "kafkaPushed": True,
        "kafkaMessageCount": 46,
        "kafkaSentCount": 46,
        "kafkaTopic": "stock-report",
        "errors": [],
    }


def _stock_doc(*, available: bool) -> dict:
    return {
        "region": "CN",
        "location": "上海 上海 浦东新区",
        "partNumber": "MK2M4CH/A",
        "title": "iPhone Duo 256GB 星光白色",
        "available": available,
        "stores": [
            {
                "storeNo": "R389",
                "storeName": "浦东",
                "supplyStatus": "available" if available else "unavailable",
                "pickupTip": "今天",
            }
        ],
    }


def test_build_message_includes_summary_and_available_stock() -> None:
    message = build_message(_run_doc(), [_stock_doc(available=True)])

    assert "iPhone Duo 到店库存巡检" in message
    assert "45/46" in message
    assert "541:1" in message
    assert "可购 SKU：1" in message
    assert "MK2M4CH/A" in message
    assert "浦东(今天)" in message


def test_build_message_reports_csv_and_kafka_together() -> None:
    message = build_message(_run_doc(), [_stock_doc(available=True)])

    assert "CSV：已写入  库存文档：360" in message
    assert "Kafka：已推送  消息：46/46  Topic：stock-report" in message


def test_build_message_reports_kafka_disabled() -> None:
    run_doc = _run_doc()
    run_doc.update(
        {
            "kafkaPushed": False,
            "kafkaMessageCount": 0,
            "kafkaSentCount": 0,
            "kafkaTopic": "",
        }
    )

    message = build_message(run_doc, [_stock_doc(available=False)])

    assert "Kafka：未推送  消息：0/0  Topic：-" in message


def test_build_message_reports_no_stock() -> None:
    message = build_message(_run_doc(), [_stock_doc(available=False)])

    assert "可购 SKU：0" in message
    assert "本轮暂无现货" in message
