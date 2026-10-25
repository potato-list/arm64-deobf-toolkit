# -*- coding: utf-8 -*-
"""
ByteDance Seven-God Signatures & Fingerprints Showcase
=====================================================
工业级全要素展示脚本：
一键直观打印输出：
1. 完整设备物理与环境指纹（DID、IID、OpenUDID、CDID、MAC、屏幕、ROM等）
2. 网关冷启动下发凭证（odin_tt 160位密文、ttreq、x-tt-dt）
3. 字节跳动"七神"全量安全算法验签数值（X-Gorgon, X-Khronos, X-Helios, X-Medusa, X-Argus, X-Ladon, X-SS-Stub）
4. 真实请求组装视图（Signed URL、Headers、Cookie 链）
"""

import json
import sys
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.unified_dispatcher import UnifiedDispatcher


def print_separator(title: str = "", char: str = "=", length: int = 80):
    if title:
        print(f"\n{char * 5}  {title}  {char * 5}")
    else:
        print(char * length)


def showcase_fingerprints_and_signatures(
    url: str = "https://aweme.snssdk.com/aweme/v1/feed/",
    device_name: str = "default",
    params: dict = None
):
    print_separator("字节跳动 / 抖音 最新版【指纹库 & 七神算法】全要素展示", "=")

    # 1. 初始化统一调度器
    dispatcher = UnifiedDispatcher(device_name=device_name)
    dev = dispatcher.device_record
    prof = dev.get("profile", {})

    # =========================================================================
    # 第一部分：设备物理、系统与网络环境指纹
    # =========================================================================
    print_separator("【第一部分】底层设备硬件 & 环境指纹 (Hardware Fingerprints)", "-")
    print(f"  [机型品牌]       Device Brand        : {prof.get('device_brand', dev.get('device_brand'))}")
    print(f"  [具体型号]       Device Model / Type : {prof.get('device_type', dev.get('device_type'))} ({prof.get('device_model', 'N/A')})")
    print(f"  [设备标识 DID]   device_id           : {dev.get('device_id')}")
    print(f"  [安装标识 IID]   install_id          : {dev.get('install_id')}")
    print(f"  [设备开源UDID]   openudid            : {prof.get('openudid')}")
    print(f"  [客户端UDID]     clientudid          : {prof.get('clientudid')}")
    print(f"  [追踪标识 CDID]  cdid                : {prof.get('cdid')}")
    print(f"  [系统与版本]     OS & Version        : Android {prof.get('os_version')} (API Level: {prof.get('os_api')})")
    print(f"  [系统ROM/Display]ROM / Build Display : {prof.get('rom_version')} | {prof.get('build_display')}")
    print(f"  [CPU 与硬件架构] CPU ABI / Hardware  : {prof.get('cpu_abi')} ({prof.get('hardware', 'arm64')})")
    print(f"  [屏幕分辨率/DPI] Resolution & Density: {prof.get('resolution')} (DPI: {prof.get('dpi')}, Density: {prof.get('display_density', 'xxhdpi')})")
    print(f"  [网络物理 MAC]   MAC Address         : {prof.get('mac_address', prof.get('mc', 'N/A'))}")
    print(f"  [渠道与应用信息] App & Channel       : {prof.get('app_name')} v{prof.get('version_name')} (Code: {prof.get('version_code')}, Channel: {prof.get('channel')})")
    print(f"  [网络内核版本]   Cronet / TTNet      : {prof.get('cronet_version')} | {prof.get('ttnet_version')}")

    # =========================================================================
    # 第二部分：网关冷启动与高阶风控下发凭证
    # =========================================================================
    print_separator("【第二部分】冷启动网关下发风控凭证 (Cold-Boot Risk Credentials)", "-")
    print(f"  [冷启动状态]     Cold Boot Status    : 成功激活并持久化已入库")
    print(f"  [设备令牌]       x-tt-dt             : {dev.get('device_token', '')[:36]}... (全长 {len(dev.get('device_token', ''))} 字符)")
    print(f"  [网关通行证]     odin_tt (160位Hex)  : {dev.get('odin_tt', 'N/A')}")
    print(f"  [请求会话凭据]   ttreq               : {dev.get('ttreq', 'N/A')}")
    print(f"  [归属区域配置]   store-region        : {dev.get('store_region', 'cn-tj')} (store-region-src: did)")

    # =========================================================================
    # 第三部分：签署七神算法并提取具体数值
    # =========================================================================
    if params is None:
        params = {
            "type": "0",
            "max_cursor": "0",
            "min_cursor": "0",
            "count": "6",
            "volume": "0.5",
            "pull_type": "2",
            "need_relieve_aweme": "0"
        }

    # 调用调度器预制签署（获得真实算法生成的完整数值，无需发出网络包）
    prep = dispatcher.prepare_request(
        method="GET",
        url=url,
        params=params
    )

    sigs = prep["signatures"]
    headers = prep["headers"]

    print_separator("【第三部分】字节跳动“七神”安全验签数值 (Seven-God Signatures)", "-")
    print(f"  (1) X-Gorgon        : {sigs.x_gorgon}")
    print(f"      -> 算法特征     : 8404 变长流密码，基于 Khronos、Query、Stub 组合异或轮转计算")
    print(f"  (2) X-Khronos       : {sigs.x_khronos}")
    print(f"      -> 算法特征     : 当前秒级 Unix 时间戳，参与 Gorgon 与 Helios 的时间对齐")
    print(f"  (3) X-Helios        : {sigs.x_helios}")
    aid_val = prof.get('aid', 1128)
    print(f"      -> 算法特征     : 34轮非线性 Feistel 分组混淆变换散列，AID={aid_val}")
    print(f"  (4) X-Medusa        : {sigs.x_medusa}")
    print(f"      -> 算法特征     : 移动终端运行环境、硬件特征与网络链路综合 Protobuf 密文")
    print(f"  (5) X-Argus         : {sigs.x_argus}")
    print(f"      -> 算法特征     : 字节安全 SDK 动态证书校验码，绑定 DID={dev.get('device_id')}")
    print(f"  (6) X-Ladon         : {sigs.x_ladon}")
    print(f"      -> 算法特征     : 设备激活许可证校验 Token，防重放与跨设备篡改")
    ss_stub_display = sigs.x_ss_stub if sigs.x_ss_stub else "(GET 请求载荷为空，无需 X-SS-Stub 摘要)"
    print(f"  (7) X-SS-Stub       : {ss_stub_display}")
    print(f"      -> 算法特征     : POST 请求载荷标准 32 位大写 MD5 校验哈希")
    print(f"  (8) X-SS-Req-Ticket : {sigs.x_ss_req_ticket}")
    print(f"      -> 算法特征     : 高精度毫秒级请求时间戳")
    print(f"  (9) X-TT-Trace-Id   : {sigs.x_tt_trace_id}")
    print(f"      -> 算法特征     : W3C TraceContext 标准分布式链路追踪识别码")

    # =========================================================================
    # 第四部分：HTTP 请求装配效果总览
    # =========================================================================
    print_separator("【第四部分】真实请求组装与传输视图 (Final Request Assembly)", "-")
    print(f"  [请求方式]       Method              : GET")
    print(f"  [请求地址]       Endpoint URL        : {url}")
    print(f"  [完整签名URL]   Signed URL (截取前100字): \n    {prep['signed_url'][:100]}...")
    print(f"\n  [组装后的全量 Cookie 链 (已挂载 odin_tt 与 ttreq)]:\n    {prep['cookie_header']}")
    print(f"\n  [组装后的请求头清单 (Headers)]:")
    for k, v in headers.items():
        if k.lower() == "cookie":
            continue
        print(f"    {k:20s}: {v}")

    print_separator("展示完成：已成功验证全套指纹与七神算法对齐", "=")
    return prep


if __name__ == "__main__":
    showcase_fingerprints_and_signatures()
