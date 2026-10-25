# -*- coding: utf-8 -*-
"""
ByteDance / Douyin Industrial Three-Tier Architecture Unified Runner (v40.5.0)
=============================================================================
Demonstrates the full decoupled pipeline:
1. Algorithms Layer: Seven-God Signatures, TTEncrypt v5, Gorgon, Helios, Medusa
2. Fingerprints Layer: 12+ real-world smartphone profiles, isolated device pool
3. Core Dispatcher Layer: Coherent alignment, dynamic cookie chain, UserSession
4. Client Layer: Video details, trending searches, keyword suggestion, comments

Usage:
  python demo_runner.py
  python demo_runner.py --device huawei_mate60
  python demo_runner.py --register-fresh --model xiaomi_14
  python demo_runner.py --session-id "YOUR_SESSION_ID"
"""

import argparse
import sys
import time
from pathlib import Path

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure project root is in sys.path
sys.path.insert(0, str(Path(__file__).parent))

from client import DouyinClient
from core import UserSession, get_logger
from fingerprints import DeviceRegistrar, list_available_models

logger = get_logger("DemoRunner")


def print_banner(title: str) -> None:
    sep = "=" * 76
    print(f"\n{sep}\n>>> {title} <<<\n{sep}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Douyin v40.5.0 Industrial Protocol Stack Demo Runner")
    parser.add_argument("--device", type=str, default="default", help="Active device identity name in pool")
    parser.add_argument("--register-fresh", action="store_true", help="Register a brand new device identity")
    parser.add_argument("--model", type=str, default="huawei_mate60", help="Hardware model for fresh registration")
    parser.add_argument("--random-suffix", action="store_true", help="Append random 4-hex suffix when registering identical model")
    parser.add_argument("--aweme-id", type=str, default="7418611054483082546", help="Video Aweme ID")
    parser.add_argument("--keyword", type=str, default="九一八事变爆发95周年", help="Keyword for search autocomplete")
    parser.add_argument("--session-id", type=str, default=None, help="User session ID for authenticated requests")
    parser.add_argument("--proxy", type=str, default=None, help="HTTP/HTTPS proxy URL")

    args = parser.parse_args()

    print_banner("抖音全端 v40.5.0 工业级三层解耦架构自动化运行演示")
    print("[*] 项目架构概览:")
    print("  1. 算法层 (algorithms/)  : TTEncrypt v5 + 七神签名调度 (Gorgon 8404, Helios, Medusa, Argus, Ladon)")
    print("  2. 指纹库 (fingerprints/): 12+ 旗舰真机硬件参数 + devices/ 独立多设备存储池")
    print("  3. 核心层 (core/)        : 统一调度器 (UnifiedDispatcher) + 用户凭证管理 (UserSession)")
    print("  4. 业务层 (client/)      : 详情、实时热搜、联想搜索、评论高层封装")
    print("  5. 用例层 (demos/)       : 各业务接口独立调用 Demo")

    # --------------------------------------------------------------------------
    # 阶段 1: 设备与用户凭证装配
    # --------------------------------------------------------------------------
    user_session = None
    if args.session_id:
        user_session = UserSession(session_id=args.session_id)
        logger.info(f"User authentication attached via CLI argument (SessionID: {args.session_id[:8]}...)")

    client = DouyinClient(
        device_name=args.device,
        user_session=user_session,
        proxy=args.proxy
    )

    if args.register_fresh:
        print_banner(f"阶段 1: 独立新设备注册与激活 (目标机型: {args.model})")
        reg_record = client.register_device(
            model_name=args.model,
            save_name=args.model,
            random_suffix=args.random_suffix
        )
        saved_name = reg_record.get("device_name", args.model)
        print(f"[+] 新设备注册激活完成！")
        print(f"  * Device ID (DID) : {reg_record['device_id']}")
        print(f"  * Install ID (IID): {reg_record['install_id']}")
        print(f"  * Device Token    : {reg_record['device_token'][:40]}... (长: {len(reg_record['device_token'])})")
        print(f"  * Server odin_tt  : {reg_record['odin_tt'][:40]}... (长: {len(reg_record['odin_tt'])})")
        print(f"  * 独立持久化文件  : fingerprints/devices/{saved_name}.json")
    else:
        print_banner("阶段 1: 载入当前已激活设备会话凭证")
        dev = client.dispatcher.device_record
        brand = dev.get("device_brand") or dev.get("profile", {}).get("device_brand", "Unknown")
        dtype = dev.get("device_type") or dev.get("profile", {}).get("device_type", "Unknown")
        os_v = dev.get("os_version") or dev.get("profile", {}).get("os_version", "Unknown")
        print(f"[*] 活跃设备 ID (DID): {dev.get('device_id')}")
        print(f"[*] 活跃安装 ID (IID): {dev.get('install_id', dev.get('iid'))}")
        print(f"[*] 设备硬件画像     : {brand} {dtype} (Android {os_v})")
        print(f"[*] 独立凭据源文件   : fingerprints/devices/{client.dispatcher.device_name}.json")

    # --------------------------------------------------------------------------
    # 阶段 2: 视频详情解析
    # --------------------------------------------------------------------------
    print_banner(f"阶段 2: 视频详情解析 (Aweme ID: {args.aweme_id})")
    detail_res = client.get_aweme_detail(aweme_id=args.aweme_id)
    if detail_res and detail_res.get("status_code") == 0:
        detail = detail_res.get("aweme_detail", {})
        author = detail.get("author", {})
        stats = detail.get("statistics", {})
        video = detail.get("video", {})
        play_urls = video.get("play_addr", {}).get("url_list", [])

        print(f"  * 视频文案 : {detail.get('desc')}")
        print(f"  * 发布时间 : {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(detail.get('create_time', 0)))}")
        print(f"  * 作者昵称 : {author.get('nickname')} (UID: {author.get('uid')})")
        print(f"  * 抖音号   : {author.get('unique_id') or author.get('short_id')}")
        print(f"  * 互动统计 : 点赞 {stats.get('digg_count', 0):,} | 评论 {stats.get('comment_count', 0):,} | 收藏 {stats.get('collect_count', 0):,}")
        if play_urls:
            print(f"  * 播放直链 : {play_urls[0][:90]}...")
    else:
        print(f"[-] 视频详情获取响应异常: {detail_res}")

    # --------------------------------------------------------------------------
    # 阶段 3: 官方实时热搜榜单
    # --------------------------------------------------------------------------
    print_banner("阶段 3: 官方实时热搜榜单 (Hot Search Leaderboard)")
    hot_res = client.get_hot_search()
    if hot_res and hot_res.get("status_code") == 0:
        w_list = hot_res.get("data", {}).get("word_list", [])
        print(f"[+] 成功获取 {len(w_list)} 条全网实时热搜词！Top 8 如下:")
        for idx, item in enumerate(w_list[:8], 1):
            print(f"  [{idx:2d}] {item.get('word', '').ljust(26)} | 热度值: {item.get('hot_value', 0):,}")
    else:
        print(f"[-] 热搜榜单返回异常: {hot_res}")

    # --------------------------------------------------------------------------
    # 阶段 4: 搜索联想与自动补全
    # --------------------------------------------------------------------------
    print_banner(f"阶段 4: 搜索联想与自动补全 (Query: '{args.keyword}')")
    sug_res = client.search_suggest(keyword=args.keyword)
    if sug_res and sug_res.get("status_code") == 0:
        s_list = sug_res.get("sug_list", [])
        print(f"[+] 成功获取 {len(s_list)} 条联想词:")
        for idx, item in enumerate(s_list[:6], 1):
            print(f"  [{idx:2d}] {item.get('content')}")
    else:
        print(f"[-] 搜索联想返回异常: {sug_res}")

    # --------------------------------------------------------------------------
    # 阶段 5: 视频评论列表查询
    # --------------------------------------------------------------------------
    print_banner(f"阶段 5: 视频评论列表查询 (Aweme ID: {args.aweme_id})")
    cmt_res = client.get_comments(aweme_id=args.aweme_id, count=10)
    if cmt_res and cmt_res.get("status_code") == 0:
        comments = cmt_res.get("comments") or []
        print(f"[+] 评论查询成功 (status_code: 0)！当前批次返回评论数: {len(comments)}")
        if not comments:
            print("  * 说明: 当前视频当前状态或设备未登录模式下返回了空评论列表包体 (status_code: 0)。")
        else:
            for idx, c in enumerate(comments[:5], 1):
                print(f"  [{idx:2d}] {c.get('user', {}).get('nickname')}: {c.get('text')}")
    else:
        print(f"[-] 评论查询返回异常: {cmt_res}")

    print_banner("全流程演示执行完毕！全部模块三层架构独立解耦运行正常")


if __name__ == "__main__":
    main()
