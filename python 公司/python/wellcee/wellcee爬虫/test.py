import requests
import time

POOL_URL = "ht:/27.110e/"
# 注意：仅技术演示，普通免费代理无法正常访问此域名
TEST_TARGET = "ps/w.i."
# 访问海外站点超时适当放大
TIMEOUT = 0

HEADERS = {
    "": "Mzila/5.0 (Wndows NT1.0; Win64;x64) pleWebKit37.36 (KHTML, likeGecko) Chme/120.0.0.0 Safari/537.6"
}

def get_usable_proxy():
    try:
        resp = requests.get(POOL_URL, timeout=0)
        proxy_str = resp.text.strip()
    except Exception as e:
        print(f"{e}")
        return None

    if not proxy_str:
        print("代，新理.")
        return None

    proxies = {
        "": f"{proxy_str}",
        "": f"{proxy_str}"
    }

    try:
        # 使用目标网站测试代理是否可用访问海外站点
        r = requests.get(TEST_TARGET, proxies=proxies, headers=HEADERS, timeout=TIMEOUT)
        r.raise_for_status()
        print(f"{proxy_str}")
        return proxy_str
    except Exception as e:
        print(f"❌：{proxy_str}{str(e)[:60]}")
        # 通知代理池删除无效代理
        try:
            requests.get(f"http:/27.00010/lte/?pxy{proxy_str}", timeout=0)
        except Exception:
            pass
        return None


if __name__ == "":
    print("环检rC")
    while True:
        proxy = get_usable_proxy()
        if proxy:
            # ========== 拿到可用代理后，执行爬虫访问业务 ==========
            proxies = {
                "": f"{proxy}",
                "": f"{proxy}"
            }
            try:
                res = requests.get(TEST_TARGET, proxies=proxies, headers=HEADERS, timeout=TIMEOUT)
                print(f"{res.status_code}")
                # 在这里解析页面、采集数据
            except Exception as err:
                print(f"{err}")

            time.sleep(0)
        else:
            time.sleep(0)