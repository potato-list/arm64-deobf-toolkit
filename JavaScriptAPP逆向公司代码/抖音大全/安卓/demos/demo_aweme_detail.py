# -*- coding: utf-8 -*-
"""
Demo: Video Detail Parsing (Aweme Detail)
=========================================
Demonstrates how to fetch and parse complete video details:
- Author nickname, UID, Short-ID
- Interaction metrics (Likes, Comments, Collects, Shares)
- Direct CDN unwatermarked video play URL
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

logger = get_logger("DemoAwemeDetail")


def run(aweme_id: str = "7418611054483082546", device_name: str = "default") -> None:
    logger.info(f"Starting Video Detail Demo for Aweme ID: {aweme_id} (Device: {device_name})")
    client = DouyinClient(device_name=device_name)
    res = client.get_aweme_detail(aweme_id=aweme_id)

    if not res or res.get("status_code") != 0:
        logger.error(f"Failed to fetch video detail: {res}")
        return

    detail = res.get("aweme_detail", {})
    author = detail.get("author", {})
    stats = detail.get("statistics", {})
    video = detail.get("video", {})

    print("\n" + "=" * 70)
    print(">>> 视频详情解析结果 <<<")
    print("=" * 70)
    print(f"  * 视频文案 : {detail.get('desc')}")
    print(f"  * 发布时间 : {detail.get('create_time')}")
    print(f"  * 作者昵称 : {author.get('nickname')} (UID: {author.get('uid')})")
    print(f"  * 抖音号   : {author.get('unique_id') or author.get('short_id')}")
    print(f"  * 获赞总数 : {stats.get('digg_count'):,}")
    print(f"  * 评论总数 : {stats.get('comment_count'):,}")
    print(f"  * 收藏总数 : {stats.get('collect_count'):,}")

    play_urls = video.get("play_addr", {}).get("url_list", [])
    if play_urls:
        print(f"  * 播放直链 : {play_urls[0][:90]}...")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    target_id = sys.argv[1] if len(sys.argv) > 1 else "7418611054483082546"
    run(aweme_id=target_id)
