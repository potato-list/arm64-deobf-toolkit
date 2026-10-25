# -*- coding: utf-8 -*-
"""
Demo: Search Autocomplete & Keyword Suggestions
===============================================
Demonstrates how to fetch real-time suggestions and autocomplete words for any query.
"""

import sys
from pathlib import Path

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from client import DouyinClient
from core import get_logger

logger = get_logger("DemoSearchSuggest")


def run(keyword: str = "原神", device_name: str = "default") -> None:
    logger.info(f"Starting Search Suggest Demo for: '{keyword}' (Device: {device_name})")
    client = DouyinClient(device_name=device_name)
    res = client.search_suggest(keyword=keyword)

    if not res:
        logger.error(f"Failed to fetch suggestions for keyword '{keyword}'")
        return

    sug_list = res.get("sug_list", [])
    print("\n" + "=" * 70)
    print(f">>> 搜索联想建议词 ('{keyword}', 共 {len(sug_list)} 条) <<<")
    print("=" * 70)
    for idx, item in enumerate(sug_list, 1):
        content = item.get("content", "")
        hightlight = item.get("highlight_pos", [])
        print(f"  [{idx:2d}] {content}")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    kw = sys.argv[1] if len(sys.argv) > 1 else "原神"
    run(keyword=kw)
