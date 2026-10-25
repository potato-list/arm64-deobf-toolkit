import base64
import json
import requests

# ==================== 🛠️ 交互式自选清晰度菜单 ====================
print("=" * 50)
print(" 🎬 字节跳动短剧画质自选系统")
print("=" * 50)
print("请选择你期望的优先画质：")
print("1. 1080p 优先 (超清，体积大，画质最好)")
print("2. 720p 优先  (高清，体积中等，推荐)")
print("3. 540p 优先  (标清)")
print("4. 480p 优先  (清晰)")
print("5. 360p 优先  (流畅，体积极小)")
print("6. 自定义优先级顺序 (手动输入顺序)")
print("=" * 50)

choice = input("请输入选项数字 (1-6): ").strip()

# 根据用户选择动态生成优先级队列 (策略：命中目标画质则选目标，否则按画质从高到低自动降级)
if choice == "1":
    definition_priority = ["1080p", "720p", "540p", "480p", "360p"]
elif choice == "2":
    definition_priority = ["720p", "1080p", "540p", "480p", "360p"]
elif choice == "3":
    definition_priority = ["540p", "720p", "1080p", "480p", "360p"]
elif choice == "4":
    definition_priority = ["480p", "540p", "720p", "1080p", "360p"]
elif choice == "5":
    definition_priority = ["360p", "480p", "540p", "720p", "1080p"]
elif choice == "6":
    user_input = input(
        "请输入自定义清晰度序列(用逗号隔开，例如: 720p,540p,1080p): "
    )
    definition_priority = [
        item.strip().lower() for item in user_input.split(",") if item.strip()
    ]
else:
    print("⚠️ 输入错误，已默认切换为: 1080p 优先模式")
    definition_priority = ["1080p", "720p", "540p", "480p", "360p"]

print(f"\n🚀 成功设定清晰度匹配链: {definition_priority}\n")
# ==========================================================

url = "https://api5-normal-sinfonlinea.fqnovel.com/novel/player/multi_video_model/preload/v1"

# 包含全套高强度风控请求头
headers = {
    "User-Agent": "com.phoenix.read/71932 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:04657795 2026-01-23 QuicVersion:c67e9834 2025-09-08)",
    "Accept": "application/json; charset=utf-8,application/x-protobuf",
    "Content-Type": "application/json",
    "x-ss-req-ticket": "1779263444662",
    "x-reading-request": "1779263444662-1615688592",
    "x-argus": "1GcNag==",
    "x-gorgon": "84040023000180601bef746cb12be27bd178a571b0e5150052e5",
    "x-medusa": "0WcNavksQqCdEgAp69KjRvYKwTwk/AABjsrFeOgKARgLGIJzWJLG9FjXUyUHDFJ3sHhgoAAQs0wKEqOjJlaU0AcJBGoxCGHJ5Orw7afItF5ymPCPD+2wgAmgNuwHv3P8IUSprJris6vfPYjDv6R/Mcb1ct97gIGHnKJIpXSWkwWm5JO3LanA864bjE2FNlloUZZBbrlPB4eZNtVjk4Mu69aemPN52TBEmhMeANj+kCKjxID/iUXaCI8URd6ffQiMVaaaQGf1QHDLodGmf2QzatUodn0WCprQk1lenj34/Sf+NucqQQAq+dICMP73YuRGu1LXP6pl0EQoFe9BRILAiCHxNxgglr6UBAvxRQXany0pRw4FKSaggGD6kQIekXIHlQpGLoHxKBF4rBV5SnQTyhoxbcyPzyaz/dJLeSwYZx5dUKQTP6n2ADmVJ8cq4X9jT1brGG9vwnYeU3TuuIwziXF5aI81SJciIgB86/D+NHMCxGhbVZ7JQonaNamHiCZZE0lrpLERlCE30eTMEINMCcsoUUm0JE+KQfdYeZzR1Ia856hHYYPLO1rspDoBdLSkf3AEvHapbLwIO/T6CrV1OLzsUy1w5inub6KH9txmhlo7nAG8/zG2nCxZHwMo8SMfK/gLWMaIHH1O+WhQafJpo6mgd9t+FD+VGYFRI7pNGwtpvJ51ZO7ZDiSG2TsEilVM9oQQT5P/LTfKLw0EwSx5otuDEAjqh4fImEjRHdgTcdaup02Q0nhCnF/gEkUyRbuhgQazYY9I2O41t2oYjZJ/eZsTy/8j8pRC9rzZqr8IfSn/y78k8Txe5a2lGue9xM7ORayqv/f/ZBQmYuuGOunUkPPAl7isDjskBVOfE0voupDZYYS/idBeIfhJKqCpqca5V2x+az6qyPyCZ2e13vLZtzbntwUwzcaHZMQQ0zSeSABPrFSpgDXVDSUDNTVNzy9/cKp+5R+OBJBm1B1Ks30CN0+7CuLNj0K5aJpxmvUDNaYFydzxsdsDzRHa+aUxkm0dgxrme8M2QEpPBkHE6LVDK47vOUQf6eG+eWqxF5J4hUjDtDBwqQSB807mq1j2JsAianZ+80ovMh2EBstD+GijTgKbKDGS9DXunwHkJM+xpdcD5Bdpl0W/e0hixPdDlGiCW2w4G7GTSGULrfEZ8qYeGggpU6MiqzN1r8uxlKN/n0WaCu83Moero712VK4/DP/5Pwz++dgt",
}

# 组合批量查询体
payload = {
    "biz_param": {
        "detail_page_version": 0,
        "device_level": 3,
        "video_platform": 1024,
    },
    "dr_scene": "preload",
    "mixed_video_id_map": {
        "1": ["7630845692973435929", ""],
        "1004": [""],
    },
}

# 压缩 JSON，规避对空格敏感的风控
data = json.dumps(payload, separators=(",", ":"))

print("⚡ 正在向服务器发送多集视频流查询请求...")
response = requests.post(url, headers=headers, data=data)

try:
    res_json = response.json()
except Exception as e:
    print(f"❌ 严重错误：服务器返回的不是标准的 JSON 格式！内容如下：\n{response.text}")
    exit(1)

res_data = res_json.get("data", {})

if not res_data:
    print("❌ 错误：接口返回的 data 为空！")
    print(
        "💡 原因：你的静态 x-gorgon / x-medusa 签名已经过期，请重新通过你的 Frida RPC 脚本抓取手机实时签名！"
    )
else:
    print(
        f"🎉 成功接收到 {len(res_data)} 个视频的轨道模型，开始执行自适应清洗..."
    )

    for vid, meta_item in res_data.items():
        video_model_str = meta_item.get("video_model")
        if not video_model_str:
            print(
                f"⚠️ Vid {vid} 内部未检测到 video_model 核心文本，跳过。"
            )
            continue

        try:
            video_model = json.loads(video_model_str)
        except Exception as e:
            print(f"⚠️ Vid {vid} 的内层 JSON 结构解析失败: {e}")
            continue

        video_list_raw = video_model.get("video_list", [])

        # 兼容字典格式与列表格式两种后台变体
        video_list = []
        if isinstance(video_list_raw, dict):
            video_list = list(video_list_raw.values())
        elif isinstance(video_list_raw, list):
            video_list = video_list_raw

        if not video_list:
            print(f"⚠️ Vid {vid} 轨道列表为空，跳过。")
            continue

        # 🎯 【自选清晰度优先级匹配算法】
        target_video = None
        for preferred_def in definition_priority:
            for v in video_list:
                if (
                    v.get("video_meta", {}).get("definition")
                    == preferred_def
                ):
                    target_video = v
                    break
            if target_video:
                break

        # 最终兜底保障：若用户定义的偏好在视频源里全都没匹配到，默认选择返回列表里的最后一个轨道
        if not target_video:
            target_video = video_list[-1]

        # 提取真实下载地址（支持自动识别并解码 Base64 混淆 URL）
        raw_main_url = target_video.get("main_url", "")
        if raw_main_url and not raw_main_url.startswith("http"):
            try:
                real_url = base64.b64decode(raw_main_url).decode("utf-8")
            except Exception as e:
                real_url = raw_main_url
                print(f"⚠️ Vid {vid} 的 URL 解码 Base64 异常: {e}")
        else:
            real_url = raw_main_url

        encrypt_info = target_video.get("encrypt_info", {})

        # 提取加密状态
        is_encrypted = encrypt_info.get("encrypt", False)
        method = "CENC (AES-CTR 加密流)" if is_encrypted else "明文 (无视频锁)"

        # 🖨️ 格式化打印结果
        print("-" * 60)
        print(f"🎯 成功捕获目标剧集 Vid: {vid}")
        print(
            f"  📊 最终调配画质: {target_video.get('definition')} ({target_video.get('video_meta', {}).get('codec_type', '未知编码')})"
        )
        print(f"  🔒 媒体流安全状态: {method}")
        print(f"  🔗 [可下载直链地址]:\n  {real_url}")

        if is_encrypted and encrypt_info:
            print(f"  🔑 [KID]: {encrypt_info.get('kid')}")
            print(f"  ✉️ [Spade_A 信封]: {encrypt_info.get('spade_a')}")
    print("-" * 60)