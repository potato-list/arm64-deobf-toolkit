"""把采集引擎产出的 items 转换成 `stock-report` Topic 的消息契约。

契约与参考实现 `apple-go-buy-crawler/list_正式.py` 的
:func:`push_items_to_kafka` 完全一致：**每个 item 一条 envelope，key = partNumber**，
envelope 只有 dataSource / collectTime / reportTime / ttlSeconds / items 五个键。
"""

from __future__ import annotations

import re
from typing import Any, Iterable, Sequence

from .parsing import CAPACITY_RE, normalize_text


DATA_SOURCE = "apple-official"
IMG_CDN_BASE = "https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/"
IMG_QUERY = "wid=2048&hei=2048&fmt=jpeg&qlt=90"
IMG_SEASON = "202609"

ITEM_FIELDS = (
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
)

STORE_FIELDS = (
    "storeNo",
    "storeName",
    "address",
    "supplyStatus",
    "pickupTip",
    "businessHours",
    "phone",
)

# 中英文色名统一到消息契约使用的 slug。
COLOR_SLUGS = {
    "黑色": "black",
    "冰川色": "glacier",
    "冰川蓝色": "glacier",
    "布根地红色": "burgundy",
    "布根地紅色": "burgundy",
    "勃艮第酒红色": "burgundy",
    "勃艮第酒紅色": "burgundy",
    "银色": "silver",
    "銀色": "silver",
    "星光白色": "starwhite",
    "夜空色": "nightsky",
    "black": "black",
    "glacier": "glacier",
    "burgundy": "burgundy",
    "silver": "silver",
    "starwhite": "starwhite",
    "star white": "starwhite",
    "nightsky": "nightsky",
    "night sky": "nightsky",
}

# 图片文件名使用的色名写法与 slug 略有差异。
COLOR_IMAGE_SLUGS = {
    "starwhite": "star-white",
    "nightsky": "night-sky",
}

SERIES_MODEL_RE = re.compile(r"iphone\s*(\d+)")


def detect_series(title: str, default: str) -> str:
    """按商品标题推断 series slug，例如 `iPhone 18 Pro Max` → `iphone-18-pro-max`。"""
    text = normalize_text(title).lower()
    if not text:
        return default
    if "duo" in text:
        return "iphone-duo"
    match = SERIES_MODEL_RE.search(text)
    if match is None:
        return default
    base = f"iphone-{match.group(1)}"
    if "pro max" in text or "promax" in text:
        return f"{base}-pro-max"
    if "pro" in text:
        return f"{base}-pro"
    return base


def screen_for_series(series: str) -> str | None:
    if series.endswith("-pro-max"):
        return "6_9inch"
    if series.endswith("-pro"):
        return "6_3inch"
    return None


def color_slug(value: str) -> str:
    text = normalize_text(value).lower()
    if not text:
        return ""
    exact = COLOR_SLUGS.get(text)
    if exact is not None:
        return exact
    for name, slug in COLOR_SLUGS.items():
        if name in text:
            return slug
    return text.replace(" ", "")


def product_image_url(series: str, color: str) -> str | None:
    if not series or not color:
        return None
    image_color = COLOR_IMAGE_SLUGS.get(color, color)
    return f"{IMG_CDN_BASE}{series}-finish-select-{image_color}-{IMG_SEASON}?{IMG_QUERY}"


def _storage_slug(value: str, title: str) -> str:
    storage = (value or "").strip()
    if not storage:
        match = CAPACITY_RE.search(title or "")
        storage = match.group(1) if match else ""
    return storage.lower()


def _trim_store(store: dict[str, Any]) -> dict[str, Any]:
    return {field: store.get(field) or "" for field in STORE_FIELDS}


def wrap_img_url(url: Any) -> Any:
    """消息契约里 `imgUrl` 的值要用反引号包裹（与参考实现逐字节一致）。

    只在契约边界（:func:`contract_item`）包一次：CSV 落库与采集引擎内部
    始终存裸 URL，重放时经 :func:`build_envelopes` 才补上反引号。空值原样返回。
    """
    if not url:
        return url
    return f"`{url}`"


def contract_item(raw: dict[str, Any]) -> dict[str, Any]:
    """把引擎产出的原始 item 规整成消息契约对象（键序与参考实现逐字节一致）。

    ★ series / color / storage / screen / imgUrl 一律取 Apple `updateSummary` 的原始值
      （dimensionColor / dimensionCapacity / dimensionScreensize 本身就是 slug），
      只在字段缺失时才用标题兜底推断。特别是 `series`：**绝不能按标题重推**，
      因为 iPhone 18 Pro Max 的 SKU 挂在 iphone-18-pro 页面上，
      参考实现里它的 series 恒为 `iphone-18-pro`（靠 screen=6_9inch 区分）。
    """
    # 标题保留 Apple 原始写法（HK 含不换行空格 \xa0），不做 strip。
    title = raw.get("title")
    title = "" if title is None else str(title)

    series = str(raw.get("series") or "") or detect_series(title, "")
    color = color_slug(str(raw.get("color") or "")) or color_slug(title)
    screen = raw.get("screen")
    if not screen:
        screen = screen_for_series(detect_series(title, series))
    img_url = raw.get("imgUrl")
    if not img_url:
        img_url = product_image_url(detect_series(title, series), color)

    return {
        "series": series,
        "partNumber": raw.get("partNumber") or "",
        "title": title,
        "screen": screen,
        "color": color,
        "storage": _storage_slug(str(raw.get("storage") or ""), title),
        "imgUrl": wrap_img_url(img_url),
        "onSale": bool(raw.get("onSale", True)),
        "queryAddress": raw.get("queryAddress") or "",
        "stores": [_trim_store(store) for store in (raw.get("stores") or [])],
    }


def build_envelopes(
    *,
    items: Iterable[dict[str, Any]],
    collect_time: str,
    report_time: str,
    ttl_seconds: int,
) -> list[tuple[str, dict[str, Any]]]:
    """每个 item 一条 envelope，key = partNumber（决定 Kafka 分区）。"""
    envelopes: list[tuple[str, dict[str, Any]]] = []
    for raw in items:
        item = contract_item(raw)
        envelopes.append(
            (
                str(item.get("partNumber") or ""),
                {
                    "dataSource": DATA_SOURCE,
                    "collectTime": collect_time,
                    "reportTime": report_time,
                    "ttlSeconds": ttl_seconds,
                    "items": [item],
                },
            )
        )
    return envelopes


def envelope_item_count(keyed_envelopes: Sequence[tuple[str, dict[str, Any]]]) -> int:
    return sum(len(envelope.get("items") or []) for _, envelope in keyed_envelopes)
