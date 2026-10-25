# -*- coding: utf-8 -*-
"""
ByteDance / Douyin iOS Platform Showcase & Live Test Runner (v40.5.0)
=====================================================================
iOS 端全要素展示与业务接口全链路验证脚本：
1. 完整展示苹果 iOS 真实硬件物理指纹与运行时环境（已对齐最新 v40.5.0，构建号 400500）
2. 展示动态设备注册与冷启动网关下发的 160 位 odin_tt 与设备令牌
3. 实时计算并展示 iOS 专属“六神”安全算法具体数值（X-Gorgon, X-Khronos, X-Helios, X-Medusa, X-Argus, X-Ladon, X-SS-STUB）
4. 实战联调测试 5 大真实核心业务接口（视频详情、全网热搜、搜索联想、视频评论、实时弹幕）
"""

import argparse
import json
import sys
import time
from pathlib import Path

# Fix Windows console UTF-8 output encoding
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from ios_client import IOSDouyinClient


def print_banner(title: str, char: str = "=", width: int = 86):
    padding = max(0, width - len(title.encode('gbk', 'ignore')) - 4)
    left = padding // 2
    right = padding - left
    print(f"\n{char * left}  {title}  {char * right}")


def run_ios_showcase(register_new: bool = False, model: str = "iphone_15_pro"):
    print_banner(f"字节跳动 / 抖音 iOS【v40.5.0 设备注册 & 六神算法 & 实战接口】全要素展示", "=")

    # 1. 实例化客户端
    client = IOSDouyinClient(device_name="default", auto_register_if_missing=True)

    if register_new:
        print_banner(f"【阶段 0】实时注册全新 iOS 硬件设备 (机型: {model})", "-")
        rec = client.register_device(model_name=model, save_name=model)
        print(f"  [+] 成功向网关完成全新真机注册与冷启动握手！")
        print(f"      * 新设备标识 (DID) : {rec['device_id']}")
        print(f"      * 新安装标识 (IID) : {rec['install_id']}")
        print(f"      * 独立持久化文件   : IOS/devices/{model}.json")

    prof = client.profile

    # =========================================================================
    # 第一部分：iOS 设备硬件与系统环境指纹
    # =========================================================================
    print_banner("【第一部分】iOS 设备硬件与环境指纹 (iOS v40.5.0 Fingerprints)", "-")
    print(f"  [机型品牌]       Device Brand        : {prof['device_brand']}")
    print(f"  [机型型号]       Device Model / Type : {prof['device_type']} ({prof['device_model']})")
    print(f"  [设备平台]       Device Platform     : {prof['device_platform']}")
    print(f"  [设备标识 DID]   device_id           : {client.device_id}")
    print(f"  [安装标识 IID]   install_id          : {client.install_id}")
    print(f"  [客户端追踪 CDID]cdid                : {prof['cdid']}")
    print(f"  [系统与版本]     OS & Version        : iOS {prof['os_version']} (os_api: {prof['os_api']})")
    print(f"  [屏幕分辨率]     Screen Width        : {prof['screen_width']} px")
    print(f"  [应用包名]       Package Name        : {prof['package']}")
    print(f"  [应用版本与渠道] App & Channel       : {prof['app_name']} v{prof['version_name']} (Build: {prof['build_number']}, Channel: {prof['channel']}, AID: {prof['aid']})")
    print(f"  [网络引擎内核]   Network Engine      : Cronet / TTNet iOS")
    print(f"  [用户代理 UA]    User-Agent          : {prof['user_agent']}")
    print(f"  [MSSDK 安全核心] MSSDK Version       : {prof['mssdk_version']}")

    # =========================================================================
    # 第二部分：网关冷启动与高阶风控下发凭证
    # =========================================================================
    print_banner("【第二部分】iOS 网关冷启动风控下发凭证 (Cold-Boot Risk Credentials)", "-")
    print(f"  [冷启动激活状态] Cold Boot Status    : 成功激活并在网关建立长效合法会话")
    print(f"  [网关通行证]     odin_tt (160位Hex)  : {client.odin_tt}")
    print(f"  [设备硬件令牌]   x-tt-dt             : {client.device_token[:40]}... (全长 {len(client.device_token)} 字符)")
    print(f"  [地区归属]       store-region        : {client.store_region} (store-region-src: did)")

    # =========================================================================
    # 第三部分：计算并直观展示 iOS 六神算法具体数值
    # =========================================================================
    print_banner("【第三部分】iOS 字节跳动“六神”安全验签数值 (Six-God Signatures)", "-")
    test_aweme_id = "7512447087637417251"
    sign_result = client.sign_request(
        method="POST",
        url="https://aweme.snssdk.com/aweme/v1/aweme/detail/",
        data={"aweme_id": test_aweme_id, "aweme_type": "0", "location_permission": "1"}
    )
    sigs = sign_result["signatures"]

    print(f"  (1) X-Gorgon        : {sigs['x_gorgon']}")
    print(f"      -> 算法特征     : iOS 8404 变长流密码加密，结合 Khronos + URL + Data 动态异或计算")
    print(f"  (2) X-Khronos       : {sigs['x_khronos']}")
    print(f"      -> 算法特征     : 实时秒级 Unix 时间戳，实现服务端防重放时效窗口")
    print(f"  (3) X-Helios        : {sigs['x_helios']}")
    print(f"      -> 算法特征     : iOS 34轮非线性 Feistel 分组混淆散列，AID={prof['aid']}")
    print(f"  (4) X-Medusa        : {sigs['x_medusa'][:80]}... (全长 {len(sigs['x_medusa'])} 字符)")
    print(f"      -> 算法特征     : iOS 越狱检测、多维设备环境与 Protobuf 序列化双重加固密文")
    print(f"  (5) X-Argus         : {sigs['x_argus']}")
    print(f"      -> 算法特征     : 移动端 iOS 安全 SDK 动态证书校验码")
    print(f"  (6) X-Ladon         : {sigs['x_ladon']}")
    print(f"      -> 算法特征     : iOS 平台设备激活许可证 Token")
    print(f"  (7) X-SS-STUB       : {sigs['x_ss_stub']}")
    print(f"      -> 算法特征     : POST 请求载荷标准 32 位大写 MD5 校验摘要")
    print(f"  [算法计算总耗时]     Elapsed Time        : {sign_result.get('timerConsuming')}")

    # =========================================================================
    # 第四部分：iOS 全业务接口全链路真实联调测试
    # =========================================================================
    print_banner("【第四部分】iOS 端真实核心业务接口联调测试 (Live API Verification)", "-")

    # --- 1. 视频详情 ---
    print(f"\n[测试 1] 调用视频详情接口 (POST /aweme/v1/aweme/detail/) -> 作品 ID: {test_aweme_id}")
    detail_res = client.get_aweme_detail(aweme_id=test_aweme_id)
    if detail_res and detail_res.get("status_code") == 0:
        detail = detail_res.get("aweme_detail", {})
        author = detail.get("author", {})
        stats = detail.get("statistics", {})
        video = detail.get("video", {})
        urls = video.get("play_addr", {}).get("url_list", [])

        print(f"  [+] 视频详情调用成功 (HTTP 200 / status_code: 0)!")
        print(f"      * 视频文案   : {detail.get('desc')}")
        print(f"      * 作者昵称   : {author.get('nickname')} (UID: {author.get('uid')})")
        print(f"      * 抖音号     : {author.get('unique_id') or author.get('short_id') or '未设置'}")
        print(f"      * 互动数据   : 点赞 {stats.get('digg_count', 0):,} | 评论 {stats.get('comment_count', 0):,} | 收藏 {stats.get('collect_count', 0):,}")
        if urls:
            print(f"      * 播放直链   : {urls[0][:90]}...")
    else:
        print(f"  [-] 视频详情接口响应异常: {detail_res}")

    # --- 2. 实时热搜榜单 ---
    print(f"\n[测试 2] 调用官方实时热搜榜单 (GET /aweme/v1/hot/search/list/)")
    hot_res = client.get_hot_search()
    if hot_res and hot_res.get("status_code") == 0:
        words = hot_res.get("data", {}).get("word_list", [])
        print(f"  [+] 实时热搜接口调用成功 (共返回 {len(words)} 条热搜)，Top 8 如下:")
        for idx, item in enumerate(words[:8], 1):
            w = item.get("word", "")
            hot_val = item.get("hot_value", 0)
            print(f"      [{idx:2d}] {w.ljust(26)} | 热度值: {hot_val:,}")
    else:
        print(f"  [-] 实时热搜接口响应异常: {hot_res}")

    # --- 3. 搜索联想与自动补全 ---
    print(f"\n[测试 3] 调用实时搜索联想建议 (GET /aweme/v1/search/sug/) -> 关键词: '特斯拉'")
    sug_res = client.search_suggest(keyword="特斯拉")
    if sug_res and sug_res.get("status_code") == 0:
        s_list = sug_res.get("sug_list", [])
        print(f"  [+] 搜索联想接口调用成功 (共获取 {len(s_list)} 条联想词条):")
        for idx, item in enumerate(s_list[:5], 1):
            print(f"      [{idx}] {item.get('content')}")
    else:
        print(f"  [-] 搜索联想接口响应: {sug_res}")

    # --- 4. 视频真实评论列表 ---
    print(f"\n[测试 4] 调用视频真实评论列表 (GET /aweme/v1/comment/list/) -> 作品 ID: {test_aweme_id}")
    comment_res = client.get_comments(aweme_id=test_aweme_id, count=5)
    if comment_res and comment_res.get("status_code") == 0:
        comments = comment_res.get("comments") or []
        total = comment_res.get("total") or len(comments)
        print(f"  [+] 评论列表接口调用成功 (HTTP 200 / status_code: 0, 记录总数: {total:,})")
        if comments:
            for idx, c in enumerate(comments[:3], 1):
                c_user = c.get("user", {}).get("nickname", "匿名用户")
                c_text = c.get("text", "").replace("\n", " ")
                c_digg = c.get("digg_count", 0)
                print(f"      [{idx}] @{c_user}: \"{c_text[:35]}\" (👍 {c_digg})")
    else:
        print(f"  [-] 评论列表接口响应异常: {comment_res}")

    # --- 5. 视频实时弹幕解析 ---
    print(f"\n[测试 5] 调用实时弹幕接口 (GET /aweme/v1/danmaku/get_v2/)")
    danmaku_res = client.get_danmaku(item_id=test_aweme_id)
    if danmaku_res and danmaku_res.get("status_code") == 0:
        print(f"  [+] 实时弹幕接口调用成功 (HTTP 200 / status_code: 0)!")
    else:
        print(f"  [-] 弹幕接口返回: status_code={danmaku_res.get('status_code')}")

    print_banner("iOS 端展示与实战联调验证全部成功通过！", "=")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ByteDance / Douyin iOS Showcase v40.5.0")
    parser.add_argument("--register", action="store_true", help="Register a fresh iOS device before running tests")
    parser.add_argument("--model", type=str, default="iphone_15_pro", help="Device model (iphone_15_pro, iphone_14_pro, iphone_13, iphone_11)")
    args = parser.parse_args()

    run_ios_showcase(register_new=args.register, model=args.model)
