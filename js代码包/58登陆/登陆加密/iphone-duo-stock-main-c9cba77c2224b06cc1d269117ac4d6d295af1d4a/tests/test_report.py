from __future__ import annotations

from iphone_duo_stock.report import (
    build_envelopes,
    color_slug,
    contract_item,
    detect_series,
    envelope_item_count,
    product_image_url,
    screen_for_series,
)


# 新契约（对齐参考实现 push_items_to_kafka）：每个 item 一条 envelope，
# key = partNumber，envelope 只有下面五个键（无 round / 无 region）。
ENVELOPE_KEYS = [
    "dataSource",
    "collectTime",
    "reportTime",
    "ttlSeconds",
    "items",
]
ITEM_KEYS = [
    "series",
    "partNumber",
    "title",
    "screen",
    "color",
    "storage",
    "imgUrl",
    "onSale",
    "queryAddress",
    "stores",
]
STORE_KEYS = [
    "storeNo",
    "storeName",
    "address",
    "supplyStatus",
    "pickupTip",
    "businessHours",
    "phone",
]

COLLECT_TIME = "2026-10-20T17:52:10+08:00"
REPORT_TIME = "2026-10-20T17:52:34+08:00"


def _store(**overrides: object) -> dict:
    """门店原始形态：含契约外的 city/state/distance 等字段，应被裁剪掉。"""
    store = {
        "storeNo": "R409",
        "storeName": "Apple Causeway Bay",
        "address": "希慎廣場 銅鑼灣軒尼詩道 500 號",
        "city": "Hong Kong",
        "state": "",
        "distance": "1.2 km",
        "supplyStatus": "unavailable",
        "storeSelectionEnabled": False,
        "pickupTip": "",
        "businessHours": "週一-週日: 10:00 上午-10:00 下午",
        "phone": "39793100",
        "storePickEligible": True,
    }
    store.update(overrides)
    return store


def _item(**overrides: object) -> dict:
    """引擎 fetch_sku_detail + 阶段2 合成后的 item 形态（键序即消息契约）。"""
    item = {
        # ★ pro-max 的 SKU 挂在 iphone-18-pro 页面上，series 恒为 pro（靠 screen 区分）。
        "series": "iphone-18-pro",
        "partNumber": "MJY24ZA/A",
        "title": "iPhone\xa018\xa0Pro\xa0Max 2TB 黑色",
        "screen": "6_9inch",
        "color": "black",
        "storage": "2TB",
        "imgUrl": None,
        "onSale": True,
        "queryAddress": "香港 銅鑼灣",
        "stores": [_store()],
    }
    item.update(overrides)
    return item


def test_detect_series_from_title() -> None:
    assert detect_series("iPhone\xa018\xa0Pro\xa0Max 2TB 黑色", "iphone-duo") == "iphone-18-pro-max"
    assert detect_series("iPhone\xa018\xa0Pro 256GB 銀色", "iphone-duo") == "iphone-18-pro"
    assert detect_series("iPhone 18 256GB 黑色", "iphone-duo") == "iphone-18"
    assert detect_series("iPhone Duo 512GB 星光白色", "iphone-18-pro") == "iphone-duo"
    assert detect_series("", "iphone-duo") == "iphone-duo"
    assert detect_series("未知商品", "iphone-duo") == "iphone-duo"


def test_screen_and_color_slug() -> None:
    assert screen_for_series("iphone-18-pro-max") == "6_9inch"
    assert screen_for_series("iphone-18-pro") == "6_3inch"
    assert screen_for_series("iphone-duo") is None
    assert color_slug("黑色") == "black"
    assert color_slug("冰川色") == "glacier"
    assert color_slug("布根地紅色") == "burgundy"
    assert color_slug("銀色") == "silver"
    assert color_slug("星光白色") == "starwhite"
    assert color_slug("夜空色") == "nightsky"
    # Apple dimensionColor 本身就是 slug，color_slug 对英文 slug 幂等。
    assert color_slug("black") == "black"
    assert color_slug("glacier") == "glacier"
    assert color_slug("") == ""


def test_product_image_url_uses_hyphenated_slug() -> None:
    base = "https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/"
    query = "?wid=2048&hei=2048&fmt=jpeg&qlt=90"
    assert product_image_url("iphone-duo", "starwhite") == f"{base}iphone-duo-finish-select-star-white-202609{query}"
    assert product_image_url("iphone-duo", "nightsky") == f"{base}iphone-duo-finish-select-night-sky-202609{query}"
    assert product_image_url("iphone-18-pro-max", "black") == f"{base}iphone-18-pro-max-finish-select-black-202609{query}"
    assert product_image_url("", "black") is None
    assert product_image_url("iphone-duo", "") is None


def test_build_envelopes_one_per_item_keyed_by_part_number() -> None:
    keyed = build_envelopes(
        items=[
            _item(),
            _item(
                partNumber="MJY04ZA/A",
                title="iPhone\xa018\xa0Pro 256GB 銀色",
                series="iphone-18-pro",
                screen="6_3inch",
                color="silver",
                storage="256GB",
            ),
            _item(partNumber="MK2M4CH/A", queryAddress="广东 深圳 南山区"),
        ],
        collect_time=COLLECT_TIME,
        report_time=REPORT_TIME,
        ttl_seconds=180,
    )

    # 每个 item 一条 envelope，key = partNumber。
    assert [key for key, _ in keyed] == ["MJY24ZA/A", "MJY04ZA/A", "MK2M4CH/A"]
    assert envelope_item_count(keyed) == 3
    for _, envelope in keyed:
        assert list(envelope) == ENVELOPE_KEYS
        assert envelope["dataSource"] == "apple-official"
        assert envelope["collectTime"] == COLLECT_TIME
        assert envelope["reportTime"] == REPORT_TIME
        assert envelope["ttlSeconds"] == 180
        assert len(envelope["items"]) == 1


def test_item_fields_match_contract() -> None:
    (_, envelope), = build_envelopes(
        items=[_item()],
        collect_time=COLLECT_TIME,
        report_time=REPORT_TIME,
        ttl_seconds=180,
    )
    item = envelope["items"][0]

    assert list(item) == ITEM_KEYS
    # ★ series 保留引擎给的 iphone-18-pro（pro-max 折进 pro 页），绝不按标题重推成 pro-max。
    assert item["series"] == "iphone-18-pro"
    assert item["partNumber"] == "MJY24ZA/A"
    assert item["title"] == "iPhone\xa018\xa0Pro\xa0Max 2TB 黑色"
    assert item["screen"] == "6_9inch"
    assert item["color"] == "black"
    assert item["storage"] == "2tb"
    # imgUrl 缺失时按「标题推断的系列 + 色名」兜底（标题是 pro-max → 图用 pro-max），
    # 且契约要求值用反引号包裹。
    assert item["imgUrl"] == (
        "`https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/"
        "iphone-18-pro-max-finish-select-black-202609"
        "?wid=2048&hei=2048&fmt=jpeg&qlt=90`"
    )
    assert item["onSale"] is True
    assert item["queryAddress"] == "香港 銅鑼灣"

    store = item["stores"][0]
    assert list(store) == STORE_KEYS
    assert store["storeNo"] == "R409"
    assert store["supplyStatus"] == "unavailable"
    assert store["businessHours"] == "週一-週日: 10:00 上午-10:00 下午"


def test_series_is_never_rederived_from_title() -> None:
    # 参考实现的关键约束：pro-max SKU 的 series 字段恒为 iphone-18-pro。
    item = contract_item(_item(series="iphone-18-pro", title="iPhone\xa018\xa0Pro\xa0Max 2TB 黑色"))
    assert item["series"] == "iphone-18-pro"
    assert item["screen"] == "6_9inch"


def test_existing_img_url_is_wrapped_in_backticks() -> None:
    # 引擎已给出 imgUrl 时不再兜底重推，但契约要求值用反引号包裹。
    url = "https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/iphone-18-pro-finish-select-black-202609?wid=2048"
    item = contract_item(_item(imgUrl=url))
    assert item["imgUrl"] == f"`{url}`"


def test_empty_img_url_stays_empty() -> None:
    # series / color 都缺失时兜底推不出 URL，绝不能包出一对空反引号。
    assert contract_item(_item(imgUrl=None, series="", color="", title=""))["imgUrl"] is None


def test_storage_falls_back_to_title() -> None:
    (_, envelope), = build_envelopes(
        items=[_item(storage="")],
        collect_time=COLLECT_TIME,
        report_time=REPORT_TIME,
        ttl_seconds=180,
    )
    assert envelope["items"][0]["storage"] == "2tb"


def test_empty_items_produce_no_envelope() -> None:
    assert build_envelopes(
        items=[],
        collect_time=COLLECT_TIME,
        report_time=REPORT_TIME,
        ttl_seconds=180,
    ) == []
