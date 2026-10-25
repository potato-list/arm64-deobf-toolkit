import json
import time
import requests

# 代理获取接口
API_URL = "https://unified-deem-skewer.ngrok-free.dev/get/"
# 用于测试代理可用性的 HTTP 站点（非 HTTPS）
TEST_URL = "http://httpbin.org/ip"


def check_proxy(proxy_str):
  """测试指定 IP 是否可用并返回耗时"""
  proxies = {
      "http": f"http://{proxy_str}",
      "https": f"http://{proxy_str}",
  }

  start_time = time.time()
  try:
    # timeout 设置为 3 秒，超过 3 秒未响应视作不可用
    response = requests.get(TEST_URL, proxies=proxies, timeout=3)
    elapsed = round(time.time() - start_time, 2)

    if response.status_code == 200:
      # 确认返回的 JSON 中有 origin 字段，代表请求成功通过代理发出
      origin_ip = response.json().get("origin", "")
      return True, elapsed, origin_ip
    else:
      return False, elapsed, f"Status: {response.status_code}"
  except requests.exceptions.RequestException as e:
    elapsed = round(time.time() - start_time, 2)
    return False, elapsed, "连接超时或拒绝"


# 循环获取并实时检测
while True:
  try:
    res = requests.get(API_URL, timeout=5).text
    data = json.loads(res)

    proxy = data.get("proxy")
    is_https = data.get("https", False)

    # 如果接口数据里包含 proxy 字段则进行实测
    if proxy:
      is_valid, duration, info = check_proxy(proxy)

      if is_valid:
        print(
            f"[✓ 可用] IP: {proxy:<21} | 耗时: {duration}s | 出口IP:"
            f" {info}"
        )
      else:
        print(f"[✗ 失败] IP: {proxy:<21} | 耗时: {duration}s | 原因: {info}")
    else:
      print("未获取到有效的代理 IP 数据")

  except json.JSONDecodeError:
    print("返回数据非 JSON 格式")
  except Exception as e:
    print(f"请求 API 发生错误: {e}")

  # 控制请求频率，避免被 API 限制
  time.sleep(1)