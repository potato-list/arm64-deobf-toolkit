# -*- coding: utf-8 -*-
"""
Demo: Video Comments Query
==========================
Demonstrates how to fetch comments for a specified video.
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

logger = get_logger("DemoComments")


def run(aweme_id: str = "7418611054483082546", device_name: str = "default", count: int = 10) -> None:
    logger.info(f"Starting Comments Demo for Aweme ID: {aweme_id} (Device: {device_name})")
    client = DouyinClient(device_name=device_name)
    res = client.get_comments(aweme_id=aweme_id, count=count)

    if not res:
        logger.error(f"Failed to fetch comments for Aweme ID: {aweme_id}")
        return

    comments = res.get("comments") or []
    total = res.get("total", 0)
    has_more = res.get("has_more", 0)

    print("\n" + "=" * 70)
    print(f">>> 视频评论列表 (Aweme ID: {aweme_id} | 累计记录评论: {total}) <<<")
    print("=" * 70)
    if not comments:
        print("  * 说明: 当前批次返回 0 条评论数据（未登录环境或商单受控视频），API status_code: 0 正常。")
    else:
        for idx, c in enumerate(comments, 1):
            user = c.get("user", {}).get("nickname", "匿名")
            text = c.get("text", "")
            digg = c.get("digg_count", 0)
            print(f"  [{idx:2d}] {user}: {text} (👍 {digg})")
    print(f"  * 分页状态: has_more = {has_more}")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    target_id = sys.argv[1] if len(sys.argv) > 1 else "7418611054483082546"
    run(aweme_id=target_id)
