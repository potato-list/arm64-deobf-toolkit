# -*- coding: utf-8 -*-
"""
Demo: Real-Time Trending Searches Leaderboard
=============================================
Demonstrates how to fetch the official real-time Douyin trending search list.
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

logger = get_logger("DemoHotSearch")


def run(device_name: str = "default", limit: int = 51) -> None:
    logger.info(f"Starting Real-Time Trending Search Demo (Device: {device_name})")
    client = DouyinClient(device_name=device_name)
    res = client.get_hot_search()

    if not res:
        logger.error("Failed to retrieve hot search list")
        return

    word_list = res.get("data", {}).get("word_list", [])
    print("\n" + "=" * 70)
    print(f">>> 抖音全网实时热搜榜单 (共 {len(word_list)} 条，展示前 {limit} 条) <<<")
    print("=" * 70)
    for idx, item in enumerate(word_list[:limit], 1):
        word = item.get("word", "")
        hot_value = item.get("hot_value", 0)
        label = item.get("label", 0)
        label_text = " [热]" if label == 1 else (" [新]" if label == 2 else "")
        print(f"  [{idx:2d}] {word.ljust(26)} | 热度: {hot_value:>10,}{label_text}")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    run()
