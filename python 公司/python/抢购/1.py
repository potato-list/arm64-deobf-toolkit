import requests

# 拉 3 个代理就够
url = ('http://v2.api.juliangip.com/company/dynamic/getips?auto_white=1&filter=1&num=18&pt=1&result_type=json&split=1&trade_no=1414309551592750&sign=8ae106092536a0474ee5425e92171478')
r = requests.get(url, timeout=10)
proxies_list = r.json()["data"]["proxy_list"]
print("代理:", proxies_list)

for proxy in proxies_list:
    print(f"\n===== {proxy} =====")
    px = {"http": f"http://{proxy}", "https": f"http://{proxy}"}

    # 测1：百度
    try:
        r1 = requests.get("http://www.baidu.com", proxies=px, timeout=6)
        print(f"  百度: {r1.status_code}")
    except Exception as e:
        print(f"  百度: ✗ {type(e).__name__}: {str(e)[:80]}")

    # 测2：Apple 业务接口
    try:
        r2 = requests.get(
            "https://www.apple.com.cn/shop/fulfillment-messages"
            "?pl=true&src=apd&parts.0=MJRP4ZA/A"
            "&location=%E5%B9%BF%E4%B8%9C%20%E6%B7%B1%E5%9C%B3%20%E5%8D%97%E5%B1%B1%E5%8C%BA",
            proxies=px, timeout=12
        )
        print(f"  Apple: {r2.status_code}  含pickupMessage: {'pickupMessage' in r2.text}")
        print(f"    响应前120字: {r2.text[:120]}")
    except Exception as e:
        print(f"  Apple: ✗ {type(e).__name__}: {str(e)[:80]}")



