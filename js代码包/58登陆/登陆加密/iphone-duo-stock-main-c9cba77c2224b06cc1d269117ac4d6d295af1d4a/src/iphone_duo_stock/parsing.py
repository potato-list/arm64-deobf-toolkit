"""文本归一化工具：给 :mod:`iphone_duo_stock.report` 的消息契约兜底推断用。

★ 重构说明（2026-10-24）：Playwright 时代的解析函数（``parse_sku_catalog`` /
``parse_location_payload`` / ``looks_like_html_challenge``）已随采集内核一起退役，
线上路径全部改由 :mod:`iphone_duo_stock.engine.collector` 承担：

* SKU 发现 —— 入口页 + 机型页的链接解析（``AppleIPhoneLinksParser``）与
  ``appcare_part_numbers()`` 服务计划剔除；
* 库存解析 —— ``fulfillment-messages`` 响应里
  ``pickupMessage.stores[].partsAvailability[SKU]`` 的逐店归一化
  （``parse_pickup_store``）；
* 风控识别 —— ``safe_request`` 内部按状态码/响应体归类（541 / 500 / HTML 拦截页），
  不再是「解析器返回 response_kind」。

本模块只保留消息契约仍在使用的两个文本工具，避免死代码误导后续维护。
"""

from __future__ import annotations

import html
import re


# 标题兜底推断容量：只在 Apple `updateSummary` 的 dimensionCapacity 缺失时使用。
CAPACITY_RE = re.compile(r"(?<![A-Z0-9])(\d+(?:GB|TB))", re.IGNORECASE)


def strip_html(value: str) -> str:
    """去掉 HTML 标签与实体，压缩空白（Apple 的 pickupTip / 标题可能带标签）。"""
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", "", value)
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


def normalize_text(value: str) -> str:
    """归一化文本：兼容页面里字面量 ``\\u00a0`` 与真实不换行空格（HK 标题常见）。"""
    return strip_html((value or "").replace("\\u00a0", " ").replace("\u00a0", " "))
