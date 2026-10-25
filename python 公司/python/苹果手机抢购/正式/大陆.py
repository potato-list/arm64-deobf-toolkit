import html.parser
import json
import os
import re
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
import requests.sessions
import requests.utils

from apple_auth import AppleTokenManager

# ---------------------------------------------------------
# 1. 代理与环境变量清理（保持直连）
# ---------------------------------------------------------
for _proxy_key in (
    "HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy",
    "ALL_PROXY", "all_proxy", "NO_PROXY", "no_proxy",
):
    os.environ.pop(_proxy_key, None)

DIRECT_PROXIES = {"http": None, "https": None}

# ---------------------------------------------------------
# 2. 全局配置与凭据状态
# ---------------------------------------------------------
BASE_HOST = "https://www.apple.com.cn"
MAX_WORKERS = 4
QUERY_LOCATION = "上海 上海 浦东新区"

auth_manager = AppleTokenManager()
auth_lock = threading.Lock()

CURRENT_HEADERS = {}
CURRENT_COOKIES = {}
CREDENTIAL_VERSION = 0  # 凭据版本号，防止高并发下重复唤醒刷新
thread_local = threading.local()


def refresh_credentials(failed_version: int):
    """线程安全的凭证热更新机制"""
    global CURRENT_HEADERS, CURRENT_COOKIES, CREDENTIAL_VERSION
    with auth_lock:
        # 如果其他线程已经刷新过新版本，直接复用
        if CREDENTIAL_VERSION > failed_version:
            return

        print("\n[!] 检测到接口状态码异常，正在唤起/刷新凭证...")
        try:
            new_headers, new_cookies = auth_manager.get_latest_credentials()
            if new_cookies:
                CURRENT_HEADERS = new_headers or {}
                CURRENT_COOKIES = new_cookies or {}
                print(CURRENT_HEADERS)
                print(CURRENT_COOKIES)
                CREDENTIAL_VERSION += 1
                print(f"[√] 凭证刷新成功 (当前版本: {CREDENTIAL_VERSION})！\n")
            else:
                print("[×] 警告：未能获取到有效凭据！")
        except BaseException:
            print(f"[×] 唤起凭据时发生异常:\n{traceback.format_exc()}")


def get_thread_session() -> requests.Session:
    """获取当前线程独立的 Session，并同步最新凭证"""
    if not hasattr(thread_local, "session"):
        session = requests.Session()
        session.trust_env = False
        session.proxies.update(DIRECT_PROXIES)
        thread_local.session = session
    else:
        session = thread_local.session

    session.headers.clear()
    session.headers.update(CURRENT_HEADERS)
    session.cookies.clear()
    session.cookies.update(CURRENT_COOKIES)
    return session


def safe_request(method: str, url: str, **kwargs) -> requests.Response:
    """
    通用请求包装器：
    遇到非 200 (如 403, 504) 或网络异常时自动重试并触发凭据刷新
    """
    max_retries = 3
    for attempt in range(max_retries):
        session = get_thread_session()
        current_v = CREDENTIAL_VERSION
        try:
            req_kwargs = dict(kwargs)
            req_kwargs.setdefault("proxies", DIRECT_PROXIES)
            resp = session.request(method, url, **req_kwargs)

            if resp.status_code == 200:
                return resp

            print(
                f"[状态异常: {resp.status_code}] 请求 {url} 失败，准备刷新凭证重试 ({attempt + 1}/{max_retries})..."
            )
            refresh_credentials(failed_version=current_v)
            time.sleep(2)

        except Exception as e:
            print(f"[网络异常] 请求错误: {e}，准备重试 ({attempt + 1}/{max_retries})...")
            refresh_credentials(failed_version=current_v)
            time.sleep(2)

    return None


# ---------------------------------------------------------
# 3. 业务解析与提取
# ---------------------------------------------------------
class AppleIPhoneLinksParser(html.parser.HTMLParser):
    """解析 iPhone 系列购买主页入口"""
    def __init__(self):
        super().__init__()
        self.buy_links = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for key, val in attrs:
                if key == "href" and val and "/shop/buy-iphone/" in val:
                    clean_path = val.split("?")[0].rstrip("/")
                    if not any(skip in clean_path for skip in ["accessories", "compare", "trade-in"]):
                        self.buy_links.add(clean_path)


def get_pickup_availability(sku: str, referer_url: str, location: str) -> list:
    """获取指定 SKU 在指定地区的直营店取货状态"""
    url = f"{BASE_HOST}/shop/fulfillment-messages"
    params = {
        "fae": "true",
        "pl": "true",
        "mts.0": "regular",
        "parts.0": sku,
        "location": location,
    }

    # 大陆.py: get_pickup_availability 函数内部
    req_headers = {
        "referer": referer_url,
        "user-agent": CURRENT_HEADERS.get(
            "user-agent",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
        ),
        "accept": "*/*",
        "accept-language": "zh-CN,zh;q=0.9",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
    }

    pickup_results = []
    try:
        resp = safe_request("GET", url, params=params, headers=req_headers, timeout=12)
        if not resp or resp.status_code != 200:
            return pickup_results

        data = resp.json()
        content = data.get("body", {}).get("content", {})
        pickup_msg = content.get("pickupMessage", {}) or {}
        stores = pickup_msg.get("stores", []) or []

        for store in stores:
            store_name = store.get("storeName")
            distance = store.get("storeDistanceWithUnit", "未知距离")
            addr_obj = store.get("address", {}) or {}
            address = " ".join(
                filter(None, [addr_obj.get("address2", ""), addr_obj.get("address3", "")])
            ).strip()

            parts_dict = store.get("partsAvailability", {}) or {}
            part_info = parts_dict.get(sku)
            if not part_info:
                for k, v in parts_dict.items():
                    if k.upper() == sku.upper() or k.split("/")[0] == sku.split("/")[0]:
                        part_info = v
                        break
            part_info = part_info or {}

            is_eligible = part_info.get("storePickEligible", False)
            status = part_info.get("pickupDisplay", "unavailable")

            regular = (part_info.get("messageTypes") or {}).get("regular") or {}
            if status == "unavailable" and regular.get("storeSelectionEnabled"):
                status = "available"

            quote = regular.get("storePickupQuote") or part_info.get("pickupSearchQuote", "")
            if status == "unavailable":
                quote = "暂无供应"
            elif status == "available" and not quote:
                quote = "今天可取货"
            elif status == "ineligible":
                quote = "目前暂不提供 Apple Store 零售店取货服务"

            timings = [
                f"{h.get('storeDays')} {h.get('storeTimings')}"
                for h in (store.get("storeHours", {}) or {}).get("hours", []) or []
            ]

            pickup_results.append({
                "门店编号": store.get("storeNumber"),
                "门店名称": store_name,
                "距离": distance,
                "地址": address,
                "是否支持到店取货": is_eligible,
                "供货状态": status,
                "取货提示": quote,
                "营业时间": " | ".join(timings),
                "联系电话": store.get("phoneNumber"),
            })
    except Exception as e:
        print(f" [!] 获取 SKU {sku} 取货信息出错: {e}")

    return pickup_results


def fetch_sku_detail(task_data: dict) -> dict:
    """抓取单个 SKU 的规格、售价以及门店到货信息"""
    sku = task_data["sku"]
    target = task_data["target"]

    params = {
        "fae": "true",
        "node": target["node"],
        "step": "select",
        "product": sku,
    }
    summary_api = f"{BASE_HOST}/shop/updateSummary"
    time.sleep(0.15)

    resp = safe_request("GET", summary_api, params=params, headers={"referer": target["buy_url"]}, timeout=10)
    if not resp or resp.status_code != 200:
        return None

    try:
        resp_data = resp.json()
        resp_response = resp_data.get("body", {}).get("response", {})
        summary_section = resp_response.get("summarySection", {})
        summary = summary_section.get("summary", {})
        dimensions = summary.get("productDimensions", {})
        price_section = resp_response.get("priceSection", {})

        price_str = None
        if "price" in price_section:
            p_info = price_section.get("price", {})
            price_str = p_info.get("priceString") or p_info.get("currentPrice", {}).get("amount")

        if not price_str:
            p_data = summary.get("priceData", {})
            price_str = (
                p_data.get("fullPrice", {}).get("priceString")
                or summary.get("price", {}).get("priceString")
                or summary.get("price", {}).get("currentPrice", {}).get("amount")
            )

        if not price_str:
            product_meta = resp_response.get("materials", {}).get("products", {}).get(sku, {})
            price_str = (
                product_meta.get("prices", {}).get("fullPrice")
                or product_meta.get("price", {}).get("priceString")
            )

        if price_str and not str(price_str).startswith("RMB") and not str(price_str).startswith("¥"):
            price_str = f"RMB {price_str}"

        sku_page_referer = f"{target['buy_url']}/{sku.lower()}"
        pickup_stores = get_pickup_availability(sku, referer_url=sku_page_referer, location=QUERY_LOCATION)

        available_stores = [s["门店名称"] for s in pickup_stores if s["供货状态"] == "available"]
        unavailable_stores = [s["门店名称"] for s in pickup_stores if s["供货状态"] == "unavailable"]

        return {
            "系列": target["slug"],
            "SKU": sku,
            "商品标题": summary.get("productTitle"),
            "屏幕尺寸": dimensions.get("dimensionScreensize"),
            "外观颜色": dimensions.get("dimensionColor"),
            "存储容量": dimensions.get("dimensionCapacity"),
            "官方售价": price_str,
            "是否在售": summary.get("isBuyable"),
            "查询取货地址": QUERY_LOCATION,
            "有现货门店数": len(available_stores),
            "可提货门店列表": available_stores,
            "暂无供应门店数": len(unavailable_stores),
            "暂无供应门店列表": unavailable_stores,
            "门店完整提货明细": pickup_stores,
        }
    except Exception as e:
        print(f" [!] 解析 SKU {sku} 返回内容失败: {e}")
        return None


# ---------------------------------------------------------
# 4. 主入口执行
# ---------------------------------------------------------
def main():
    try:
        # 启动前主动拉取一次最新凭据
        refresh_credentials(failed_version=-1)

        print("正在检索 Apple 大陆官网所有在售 iPhone 系列入口...")
        discovered_targets = []

        resp = safe_request("GET", f"{BASE_HOST}/shop/buy-iphone", timeout=10)
        if not resp:
            print("无法获取 iPhone 系列购买入口页面，退出。")
            return

        parser = AppleIPhoneLinksParser()
        parser.feed(resp.text)

        for link in parser.buy_links:
            full_url = link if link.startswith("http") else f"{BASE_HOST}{link}"
            slug = full_url.rstrip("/").split("/")[-1]
            discovered_targets.append({
                "slug": slug,
                "buy_url": full_url,
                "node": f"home/shop_iphone/family/{slug.replace('-', '_')}",
            })

        unique_targets = list({t["buy_url"]: t for t in discovered_targets}.values())
        print(f"共发现 {len(unique_targets)} 个 iPhone 系列，准备解析全部 SKU...")

        all_tasks = []
        for target in unique_targets:
            try:
                res_page = safe_request("GET", target["buy_url"], timeout=10)
                if not res_page:
                    continue

                skus = list(set(re.findall(r'"([A-Z0-9]{4,5}CH/A)"', res_page.text)))
                if not skus:
                    init_res = safe_request("GET", f"{target['buy_url']}?step=init", timeout=10)
                    if init_res:
                        products_map = (
                            init_res.json()
                            .get("body", {})
                            .get("response", {})
                            .get("materials", {})
                            .get("products", {})
                        )
                        skus = [k for k in products_map.keys() if "CH/A" in k]

                for sku in skus:
                    all_tasks.append({"sku": sku, "target": target})
                print(f"[{target['slug']}] 发现 {len(skus)} 种硬件配置")
            except Exception as e:
                print(f"解析 {target['slug']} 页面失败: {e}")

        total_tasks = len(all_tasks)
        print(f"\n全部系列 SKU 收集完毕，共 {total_tasks} 个配置，启动 {MAX_WORKERS} 线程并发抓取...\n")

        all_iphone_products = []
        completed_count = 0

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            future_map = {executor.submit(fetch_sku_detail, task): task for task in all_tasks}

            for future in as_completed(future_map):
                completed_count += 1
                task = future_map[future]
                try:
                    item = future.result()
                    if item:
                        all_iphone_products.append(item)
                        print(
                            f"[{completed_count}/{total_tasks}] {item.get('商品标题', '未知商品')} | "
                            f"{item.get('外观颜色', '-')} | {item.get('存储容量', '-')} | "
                            f"现货: {item['有现货门店数']} 家 | 暂无: {item['暂无供应门店数']} 家"
                        )
                    else:
                        print(f"[{completed_count}/{total_tasks}] SKU {task['sku']} 返回为空")
                except Exception as exc:
                    print(f"[{completed_count}/{total_tasks}] SKU {task['sku']} 执行异常: {exc}")

        output_file = "iphone_cn_specs_with_pickup.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(all_iphone_products, f, ensure_ascii=False, indent=2)

        print(f"\n抓取完成！成功收集 {len(all_iphone_products)}/{total_tasks} 个配置，已保存至 {output_file}")

    finally:
        if hasattr(auth_manager, "close"):
            auth_manager.close()


if __name__ == "__main__":
    main()
