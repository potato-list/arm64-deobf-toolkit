from __future__ import annotations

from datetime import datetime, timezone

from iphone_duo_stock.models import PairFetch, RegionCollection
from iphone_duo_stock.runner import (
    _build_location_docs,
    _build_metric_docs,
    _build_stock_docs,
    _stock_preview,
)


COLLECTED_AT = datetime(2026, 10, 20, 17, 52, 10)


def _store(*, supply_status: str, store_no: str = "R409") -> dict:
    return {
        "storeNo": store_no,
        "storeName": "Apple Causeway Bay",
        "address": "希慎廣場 銅鑼灣軒尼詩道 500 號",
        "supplyStatus": supply_status,
        "pickupTip": "今天" if supply_status == "available" else "",
        "businessHours": "週一-週日: 10:00 上午-10:00 下午",
        "phone": "39793100",
    }


def _item(part_number: str, *, series: str, query_address: str, stores: list[dict]) -> dict:
    return {
        "series": series,
        "partNumber": part_number,
        "title": f"iPhone {part_number}",
        "screen": "6_9inch",
        "color": "black",
        "storage": "2TB",
        "imgUrl": "https://cdn/example.jpg",
        "onSale": True,
        "queryAddress": query_address,
        "stores": stores,
    }


def _hk_collection() -> RegionCollection:
    return RegionCollection(
        region="HK",
        skus=("MJY24ZA/A", "MJY04ZA/A"),
        items_by_location={
            "銅鑼灣": [
                _item("MJY24ZA/A", series="iphone-18-pro", query_address="香港 銅鑼灣",
                      stores=[_store(supply_status="available")]),
                _item("MJY04ZA/A", series="iphone-18-pro", query_address="香港 銅鑼灣",
                      stores=[_store(supply_status="unavailable", store_no="R410")]),
            ],
        },
        fetches=[
            PairFetch(region="HK", location="銅鑼灣", batch_index=0, status=200,
                      elapsed_ms=120.5, store_count=2, proxy="http://1.2.3.4:8000", attempt=1),
        ],
    )


def _cn_collection_with_empty_store_location() -> RegionCollection:
    """碑林区：Apple 恒返回 0 家门店，但 (商圈 × SKU) 仍是合法组合，必须落库。"""
    return RegionCollection(
        region="CN",
        skus=("MK2M4CH/A",),
        items_by_location={
            "陕西 西安 碑林区": [
                _item("MK2M4CH/A", series="iphone-duo", query_address="陕西 西安 碑林区", stores=[]),
            ],
        },
        fetches=[
            PairFetch(region="CN", location="陕西 西安 碑林区", batch_index=0, status=200,
                      elapsed_ms=80.0, store_count=0, attempt=1),
        ],
    )


def test_build_stock_docs_from_region_collection() -> None:
    docs = _build_stock_docs(
        run_id="run-1",
        collections={"HK": _hk_collection()},
        collected_at=COLLECTED_AT,
    )
    by_sku = {doc["partNumber"]: doc for doc in docs}

    assert set(by_sku) == {"MJY24ZA/A", "MJY04ZA/A"}
    top = by_sku["MJY24ZA/A"]
    assert top["runId"] == "run-1"
    assert top["region"] == "HK"
    assert top["location"] == "銅鑼灣"
    assert top["queryAddress"] == "香港 銅鑼灣"
    assert top["series"] == "iphone-18-pro"
    assert top["available"] is True
    assert top["availableStoreCount"] == 1
    assert top["storeCount"] == 1
    assert top["source"] == "apple-official"
    assert top["collectedAt"] is COLLECTED_AT
    # 无现货的 item 同样落库，只是 available=False。
    assert by_sku["MJY04ZA/A"]["available"] is False
    assert by_sku["MJY04ZA/A"]["availableStoreCount"] == 0


def test_build_stock_docs_includes_empty_store_items() -> None:
    docs = _build_stock_docs(
        run_id="run-1",
        collections={"CN": _cn_collection_with_empty_store_location()},
        collected_at=COLLECTED_AT,
    )
    assert len(docs) == 1
    doc = docs[0]
    assert doc["queryAddress"] == "陕西 西安 碑林区"
    assert doc["stores"] == []
    assert doc["storeCount"] == 0
    assert doc["available"] is False


def test_build_stock_docs_skips_write_protected_region() -> None:
    collection = _hk_collection()
    collection.write_protected = True
    collection.write_protect_reason = "疑似票池故障"

    docs = _build_stock_docs(
        run_id="run-1", collections={"HK": collection}, collected_at=COLLECTED_AT
    )
    assert docs == []


def test_build_location_docs_aggregates_batches() -> None:
    collection = _hk_collection()
    collection.fetches.append(
        PairFetch(region="HK", location="銅鑼灣", batch_index=1, status=200,
                  elapsed_ms=90.0, store_count=2, attempt=1),
    )
    docs = _build_location_docs(
        run_id="run-1", collections={"HK": collection}, collected_at=COLLECTED_AT
    )
    assert len(docs) == 1
    doc = docs[0]
    assert doc["region"] == "HK"
    assert doc["location"] == "銅鑼灣"
    assert doc["queryAddress"] == "香港 銅鑼灣"
    assert doc["batchCount"] == 2
    assert doc["statusCode"] == 200
    assert doc["complete"] is True   # 2 items >= 2 skus
    assert doc["usable"] is True
    assert doc["skuCount"] == 2
    assert doc["latencyMs"] == 210.5


def test_build_metric_docs_one_per_pair_fetch() -> None:
    docs = _build_metric_docs(
        run_id="run-1", collections={"HK": _hk_collection()}, collected_at=COLLECTED_AT
    )
    assert len(docs) == 1
    doc = docs[0]
    assert doc["runId"] == "run-1"
    assert doc["region"] == "HK"
    assert doc["location"] == "銅鑼灣"
    assert doc["batchIndex"] == 0
    assert doc["statusCode"] == 200
    assert doc["latencyMs"] == 120.5
    assert doc["proxy"] == "http://1.2.3.4:8000"
    assert doc["attempt"] == 1
    assert doc["storeCount"] == 2


def test_stock_preview_samples_each_region() -> None:
    docs = [
        {
            "region": region,
            "location": f"{region}-{index}",
            "partNumber": f"SKU-{index}",
            "available": False,
            "availableStoreCount": 0,
            "storeCount": 1,
            "stores": [{"storeNo": "R1", "storeName": "Store", "supplyStatus": "unavailable"}],
        }
        for region in ("CN", "HK")
        for index in range(6)
    ]

    preview = _stock_preview(docs, per_region=4)

    assert [item["region"] for item in preview].count("CN") == 4
    assert [item["region"] for item in preview].count("HK") == 4


def test_partial_location_is_not_complete() -> None:
    """批次不全的商圈不得计入 complete/usable：那 20 个 SKU 的 stores 是静默缺口。"""
    collection = _hk_collection()
    collection.partial_locations = ("銅鑼灣",)

    assert collection.complete_locations == []

    docs = _build_location_docs(
        run_id="run-1", collections={"HK": collection}, collected_at=COLLECTED_AT
    )
    assert docs[0]["complete"] is False
    assert docs[0]["usable"] is False


def test_empty_store_location_still_counts_complete() -> None:
    """Apple 恒返回 0 家门店的商圈（碑林区/青秀区/南明区）仍是完整可用商圈。"""
    collection = _cn_collection_with_empty_store_location()

    assert collection.complete_locations == ["陕西 西安 碑林区"]

    docs = _build_location_docs(
        run_id="run-1", collections={"CN": collection}, collected_at=COLLECTED_AT
    )
    assert docs[0]["complete"] is True
    assert docs[0]["storeCount"] == 0
