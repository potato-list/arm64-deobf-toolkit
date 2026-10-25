import requests
import time
import json

# 完美映射到 Flask 服务端新改的幸运端口 8888 路由 /api/get_sign
API_URL = "http://127.0.0.1:8888/api/get_sign"

print("[*] 正在尝试从真机内存缓冲区获取截获的最新签名...")

# 循环尝试获取，直到你在手机上划拉出网络请求为止
for i in range(10):
    try:
        response = requests.get(API_URL, timeout=5)
        result = response.json()

        if result.get("code") == 200:
            print("\n[+] 成功截获手机产生的真实网络签名信息！")
            print("-" * 60)

            # 【核心修复点】完美对齐服务端返回的结构化键名 request_package
            intercepted = result.get("request_package", {})

            print(f"触发的真实 URL:\n{intercepted.get('url')}\n")
            print(f"请求 Method:\n{intercepted.get('method')}\n")

            print("算出的算法请求头（X-Gorgon/X-Medusa等全家桶）:")
            # 漂亮格式化打印出解包后的完整 Dict
            print(json.dumps(intercepted.get('headers', {}), indent=4, ensure_ascii=False))

            if intercepted.get('body'):
                print(f"\n捕获的明文 Body 提交数据:\n{intercepted.get('body')}")

            print("-" * 60)
            break
        else:
            print(f"[{i + 1}/10] 提示: {result.get('msg')}")
            print("[*] 请立刻在手机上手动往下滑动刷新一下抖音首页...")
            time.sleep(3)  # 每3秒轮询一次

    except Exception as e:
        print(f"[-] 请求 API 发生异常: {e}")
        break