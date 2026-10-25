import re
import requests
import time


def extract_headers_from_dy_log(file_path):
    keys = ['X-Perseus', 'X-Medusa', 'X-Argus', 'X-Gorgon', 'X-Helios', 'X-Ladon', 'X-Khronos']
    results = {}

    try:
        # 尝试 UTF-16LE 编码读取
        try:
            with open(file_path, 'r', encoding='utf-16') as f:
                content = f.read()
        except UnicodeError:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

        for key in keys:
            # 适配截图中的双换行格式
            pattern = rf"{key}\s*\n\s*\n\s*([^\n\r\s]+)"
            match = re.search(pattern, content)
            print(match)
            if match:
                results[key] = match.group(1).strip()
            else:
                results[key] = None  # 标记未找到
        return results
    except Exception as e:
        print(f"读取文件错误: {e}")
        return None


def main():
    # 静态配置
    url = 'https://api5-normal-m-zjg.amemv.com/aweme/v1/aweme/stats/?iid=7624441569009190437&device_id=2825063062062503&ac=wifi&channel=douyin_outer_test&aid=1128&app_name=aweme&version_code=380400&version_name=38.4.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=380400&resolution=1080*2267&dpi=480&update_version_code=38400001&_rticket=1775793373380&package=com.ss.android.ugc.aweme&first_launch_timestamp=1775019303&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1775793372&cdid=2d3b913f-cb4a-4726-bd86-02e4bd95e548'

    cookies = {
        'store-region': 'cn-gd',
        'passport_csrf_token': '9002a2935b871771ce2fbf8b4e0b5005',
        'odin_tt': '6e1e1c3e92b02ee87f998775aa18d1ce018a99f51e0979543182ea998736c7b1541c01de77c7ff92e65f9cea7b2351617dc920df231de930ede5639724dad34e695740383f67700b7696441652e0b499',
        'install_id': '7624441569009190437',
        'ttreq': '1$ee4d3407756c53c64c028129ecce9cb208fbd09f',
    }

    base_headers = {
        'activity_now_client': '1775793374331',
        'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'user-agent': 'com.ss.android.ugc.aweme/380400 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:5e677c20 2026-03-23 QuicVersion:e59b5c10 2026-02-05)',
        'x-ss-dp': '1128',
    }

    print("--- 循环读取执行启动 (按 Ctrl+C 停止) ---")

    count = 1
    while True:
        # 1. 提取动态参数
        dynamic_params = extract_headers_from_dy_log('dy.txt')

        # 2. 验证是否成功提取关键参数（以 X-Gorgon 为准）
        if dynamic_params and dynamic_params.get('X-Gorgon'):
            print(f"\n[{count}] 成功获取参数，准备发送请求...")

            # 合并 Header
            current_headers = base_headers.copy()
            current_headers.update({k: v for k, v in dynamic_params.items() if v})

            # 3. 发送请求
            try:
                response = requests.post(url, cookies=cookies, headers=current_headers, timeout=10)
                print(f"状态码: {response.status_code}")
                # print(f"返回内容: {response.text[:100]}...") # 打印部分结果
            except Exception as e:
                print(f"请求发送失败: {e}")
        else:
            print(f"\n[{count}] ⚠️ dy.txt 中未发现有效签名参数，跳过...")

        # 4. 循环等待
        count += 1
        time.sleep(2)  # 每 2 秒循环一次，可根据需求修改频率


if __name__ == "__main__":
    main()