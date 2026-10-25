"""文本归一化 + 线上采集路径的关键解析规则（AppleCare 剔除 / 概要覆盖可见性）。"""

from __future__ import annotations

from iphone_duo_stock.models import RegionCollection
from iphone_duo_stock.parsing import CAPACITY_RE, normalize_text, strip_html


def test_strip_html_removes_tags_and_compresses_whitespace() -> None:
    assert strip_html("<span>今天</span>；Apple\n  西湖") == "今天；Apple 西湖"
    assert strip_html("") == ""


def test_normalize_text_handles_literal_and_real_nbsp() -> None:
    # HK 标题里既有真实 \xa0，也有页面里字面量的 \\u00a0
    assert normalize_text("iPhone\u00a018\u00a0Pro") == "iPhone 18 Pro"
    assert normalize_text("iPhone\\u00a018 Pro") == "iPhone 18 Pro"


def test_capacity_re_reads_storage_from_title() -> None:
    assert CAPACITY_RE.search("iPhone 18 Pro Max 2TB 黑色").group(1) == "2TB"
    assert CAPACITY_RE.search("iPhone Duo 512GB 星光白色").group(1) == "512GB"
    assert CAPACITY_RE.search("iPhone 18 Pro 黑色") is None


def test_appcare_part_numbers_filters_service_plans() -> None:
    """AppleCare+ 服务计划的 part number 与机型同形，只能用 acpart 标记剔除。

    2026-10-24 CN 实测：iphone-18-pro 页 34 个（含 SHHY3/SHJL3）、iphone-duo 页
    9 个（含 SHK93），43 - 3 = 40 与参考实现线上产出完全一致，且零误杀真机型。
    """
    from iphone_duo_stock.engine.collector import appcare_part_numbers

    html = (
        '{"partNumber":"SHHY3CH/A","isIUPAppleCare":false,'
        '"additionalParams":{"acpart":"SHHY3CH/A"}}'
        '{"partNumber":"MK2P4CH/A","price":{"amount":5999}}'
    )
    assert appcare_part_numbers(html, "CH/A") == {"SHHY3CH/A"}
    # 后缀不匹配（HK 的 ZA/A）时不得误伤 CN 页面
    assert appcare_part_numbers(html, "ZA/A") == set()


def test_parse_pickup_store_business_hours_uses_colon() -> None:
    """businessHours = `{storeDays}: {storeTimings}`，多段用 " | " 连接。

    ★ 回归锁：这里曾漏掉冒号（产出「周五-周六 10:00 - 22:30」），而
      test_report / README 的样例都是手写字典直接喂 contract_item 透传，
      从没流经 parse_pickup_store，所以差异被完全掩盖。
    """
    from iphone_duo_stock.engine.collector import parse_pickup_store

    store = {
        "storeNumber": "R577",
        "storeName": "天环广场 ",
        "address": {"address2": "广州市天河区天河路 218 号", "address3": ""},
        "phoneNumber": "4006139742",
        "storeHours": {"hours": [
            {"storeDays": "周五-周六", "storeTimings": "10:00 - 22:30"},
            {"storeDays": "周一-周四, 周日", "storeTimings": "10:00 - 22:00"},
        ]},
        "partsAvailability": {"MJYE4CH/A": {"pickupDisplay": "unavailable"}},
    }
    parsed = parse_pickup_store(store, "MJYE4CH/A")

    assert parsed["businessHours"] == "周五-周六: 10:00 - 22:30 | 周一-周四, 周日: 10:00 - 22:00"
    # storeName 的尾空格是 Apple 原值，必须透传不 strip。
    assert parsed["storeName"] == "天环广场 "
    assert parsed["address"] == "广州市天河区天河路 218 号"
    # unavailable → pickupTip 清空。
    assert parsed["supplyStatus"] == "unavailable"
    assert parsed["pickupTip"] == ""


def test_parse_pickup_store_business_hours_single_and_degenerate() -> None:
    from iphone_duo_stock.engine.collector import parse_pickup_store

    def _hours(hours: list[dict]) -> str:
        return parse_pickup_store({"storeHours": {"hours": hours}}, "X")["businessHours"]

    assert _hours([{"storeDays": "周一-周日", "storeTimings": "10:00 - 22:00"}]) == "周一-周日: 10:00 - 22:00"
    # 只有半边时不留孤冒号。
    assert _hours([{"storeDays": "", "storeTimings": "10:00 - 22:00"}]) == "10:00 - 22:00"
    assert _hours([{"storeDays": "周一-周日", "storeTimings": ""}]) == "周一-周日"
    assert _hours([]) == ""


def test_region_collection_summary_coverage_and_missing_skus() -> None:
    """概要缺失会让 SKU 从该地区所有商圈消失，必须显式暴露而不是静默少数据。"""
    collection = RegionCollection(
        region="CN",
        skus=("A1CH/A", "A2CH/A", "A3CH/A", "A4CH/A"),
        summary_map={"A1CH/A": {}, "A2CH/A": {}, "A3CH/A": {}},
        items_by_location={"上海 上海 黄浦区": [{}, {}, {}]},
    )
    assert collection.summary_coverage == 0.75
    # items(3) < skus(4) → 该商圈不算完整
    assert collection.complete_locations == []


def test_region_collection_complete_requires_all_batches() -> None:
    """批次不全（stores 有静默缺口）的商圈绝不能算完整。"""
    collection = RegionCollection(
        region="HK",
        skus=("A1ZA/A", "A2ZA/A"),
        summary_map={"A1ZA/A": {}, "A2ZA/A": {}},
        items_by_location={"銅鑼灣": [{}, {}]},
        partial_locations=("銅鑼灣",),
    )
    assert collection.complete_locations == []
