# -*- coding: utf-8 -*-
"""
Apple iPhone SKU 规格 + 门店库存抓取
--------------------------------------------------------------
两个接口（updateSummary / fulfillment-messages）
统一使用 curl 里那一套 headers + cookies。
"""

import html.parser
import json
import re
import socket
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests


# =========================================================
# ★ 完全从 curl 复制的 Headers ★
# =========================================================
MANUAL_HEADERS = {
    "accept": "*/*",
    "accept-language": "zh-CN,zh;q=0.9",
    "priority": "u=1, i",
    "referer": "https://www.apple.com.cn/shop/buy-iphone/iphone-18-pro/mjta4ch/a",
    "sec-ch-ua": "\"Chromium\";v=\"154\", \"Google Chrome\";v=\"154\", \"Not A(Brand\";v=\"99\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36",
    "x-aos-ui-fetch-call-1": "wz9vybgleh-muzn51tg"
}


# =========================================================
# ★ 完全从 curl 复制的 Cookies ★
# =========================================================
MANUAL_COOKIES = {
    "as_sfa": "Mnxjbnxjbnx8emhfQ058Y29uc3VtZXJ8aW50ZXJuZXR8MHwwfDE",
    "dssf": "1",
    "dssid2": "9d59d0ca-a75c-4b0a-aea9-6e84921f3d32",
    "as_uct": "0",
    "geo": "CN",
    "shld_bt_m": "4L0hb0Iv7H2G-MLgG6g9_w|1791477296|vrk-j6Uy0WOdRGh84GeSLQ|yEWLReamJYQGcQ97SGFAzfB_YxI",
    "s_fid": "329D9F7D461459F7-11E2DC57A74DA9A5",
    "s_cc": "true",
    "as_pcts": "dRJi2gb6ObrPzga9mcvEcuF7+htTgNVhW-ytQhu8_D21H2yS+8cO8oaK9:Raq1IKaNKDJSowqt:SWeHTZREj2uLz9RuuzZAKGPaawrIXpdst_9T_YLwfzY-XJ-13+fHdJaQH:D06jdmQ6Nw9fliMKQr3HorhQVkMf3KWzGtaZP30UB_dpIk2J5dT2MjbhEziTrCp_Tv1Hf5zhk4xUluxf",
    "as_dc": "ucp4",
    "s_vi": "[CS]v1|3563D508300EBEFE-60001E1A35E71304[CE]",
    "shld_bt_ck": "MYqcnDfsg31zafZUQkCewg|1791477299|3uNrpeoN-SsktEtXZaF3nsy8jT5XRmP8hGKNylKBPQfaqR0ET0s1wW6ptN2e66Ps9V0Zezok-yS4noMYK5XlZnhsaaIBZDKtKdgz7L2sulVnrsVCsbZR_WKMcWwGzKWL_8ru5kClP4pzVrV__fS5_wG1X_uWRQtRRKFKmCEU5HHHUgIwFTxKyuDoCKbRW91cBijGcIfS62cIQ6WFYKUd3rkEJL6TBGxlMnxYjW5zVFyQdVAooBhw-3H_44dv_3et-KTDDfvr_TV55GFO0J7sjSCUJ2o-SrKCtNNh6dL2jmkWZokjjuAq7gbH1wECrKd3VzUpjk5duDuAx0DEtKg7Sj2w1EBzaAkyZAYAcMTMt_rLpHB3RuTaUpqBLixwTJFBwyYC7gLEm1HJ3RdSzvXC014kXi0Sj5_4u9nA9yfJthpwKzHKh04rbILVmz8eeAipv_LXsDGr3NYbLne61iuaRTl_3w50_J_ri2a4-_7wugdj-9SOj6noIj46WbO-yPTmSi9_v_xF4EnkVW0uapngplGhfotp-5tmp1IB2Ak13nzp6FsdUsoyd535oDqyl7FO|qBFox0OS1iil4lOMs4FWnjv-DkA",
    "as_atb": "1.0|MjAyNi0xMC0wOCAwNzozNTowMA|0a9706eaf5c6827c983ae344c68655ef15145e86",
    "as_gloc": "14c9f30e9f3880b69190f5c41320afe7fb051bf85a3ad2ed517f8f84916ddf9dab8942edf4ecb94e7074e4fb8b6a6665b737a922bbaad39c55d29a064b31c9e5b542460ab55ec135820021560c3f43ff67a8a73a9e44c99111d20d61427d4f32339dde6b466f2919d591f6da5f18eda9469d0d53dd083452c4c59f79ff0daec1",
    "s_sq": "%5B%5BB%5D%5D"
}


# =========================================================
# 基础配置
# =========================================================
BASE_HOST = "https://www.apple.com.cn"
MAX_WORKERS = 2
QUERY_LOCATION = "北京 北京 东城区"

# 与 curl 完全一致的 referer（写死，因为你说两个接口都用这个）
FIXED_REFERER = "https://www.apple.com.cn/shop/buy-iphone/iphone-18-pro/mjtc4ch/a"

ACTIVE_PROXIES = None
TRUST_ENV = False


# =========================================================
# 网络自检
# =========================================================
def detect_network_environment():
    global ACTIVE_PROXIES, TRUST_ENV

    print("[自检] 正在测试直连 Apple 官网...")
    test_session = requests.Session()
    test_session.trust_env = False
    test_session.headers.update(MANUAL_HEADERS)

    try:
        r = test_session.get(f"{BASE_HOST}/shop/buy-iphone", timeout=5)
        if r.status_code == 200:
            print("[自检] 直连成功，将使用纯直连模式。")
            ACTIVE_PROXIES = None
            TRUST_ENV = False
            return
    except Exception:
        print("[自检] 纯直连不可达，开始排查本地代理端口...")

    common_proxy_ports = [7890, 7897, 10809, 10808, 8888, 8080]
    for port in common_proxy_ports:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.5)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                proxy_url = f"http://127.0.0.1:{port}"
                try:
                    p_session = requests.Session()
                    p_session.proxies = {"http": proxy_url, "https": proxy_url}
                    p_session.headers.update(MANUAL_HEADERS)
                    r = p_session.get(f"{BASE_HOST}/shop/buy-iphone", timeout=5)
                    if r.status_code == 200:
                        print(f"[自检] 成功挂载本地代理: {proxy_url}")
                        ACTIVE_PROXIES = {"http": proxy_url, "https": proxy_url}
                        TRUST_ENV = False
                        return
                except Exception:
                    continue

    print("[自检] 未发现可用本地代理，将尝试系统默认环境配置。")
    TRUST_ENV = True
    ACTIVE_PROXIES = None


# =========================================================
# Session 创建
# =========================================================
def create_session() -> requests.Session:
    s = requests.Session()
    s.trust_env = TRUST_ENV
    if ACTIVE_PROXIES:
        s.proxies = ACTIVE_PROXIES

    s.headers.update(MANUAL_HEADERS)
    for k, v in MANUAL_COOKIES.items():
        try:
            s.cookies.set(k, v, domain=".apple.com.cn", path="/")
        except Exception:
            pass
    return s


# =========================================================
# 请求封装
# =========================================================
def safe_request(session: requests.Session, url: str, params: dict = None):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            resp = session.get(url, params=params, timeout=15)
            if resp.status_code == 200:
                return resp

            print(f"[HTTP {resp.status_code}] {url}，重试 ({attempt + 1}/{max_retries})...")
            time.sleep(2 if resp.status_code == 541 else 1)
        except requests.exceptions.RequestException as e:
            print(f"[网络错误] {e}，重试 ({attempt + 1}/{max_retries})...")
            time.sleep(1)
    return None


# =========================================================
# 门店提货接口（用 curl 里那套）
# =========================================================
def get_pickup_availability(session: requests.Session, sku: str, location: str) -> list:
    url = f"{BASE_HOST}/shop/fulfillment-messages"
    params = {
        "fae": "true",
        "pl": "true",
        "mts.0": "regular",
        "mts.1": "compact",
        "parts.0": sku,
        "location": location,
    }

    pickup_results = []
    try:
        resp = safe_request(session, url, params=params)
        if not resp:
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
        print(f"    [!] 获取 SKU {sku} 取货信息出错: {e}")

    return pickup_results


# =========================================================
# HTML 解析
# =========================================================
class AppleIPhoneLinksParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.buy_links = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for key, val in attrs:
                if key == "href" and val and "/shop/buy-iphone/" in val:
                    clean_path = val.split("?")[0].rstrip("/")
                    if not any(skip in clean_path
                               for skip in ["accessories", "compare", "trade-in"]):
                        self.buy_links.add(clean_path)


# =========================================================
# SKU 详情（updateSummary 也用同一套 headers + cookies）
# =========================================================
def fetch_sku_detail(task_data: dict):
    sku = task_data["sku"]
    target = task_data["target"]

    session = create_session()

    params = {
        "fae": "true",
        "node": target["node"],
        "step": "select",
        "product": sku,
    }
    summary_api = f"{BASE_HOST}/shop/updateSummary"

    # ★ 与门店接口用同一份 headers + cookies（referer 也写死为 FIXED_REFERER）
    resp = safe_request(session, summary_api, params=params)
    if not resp:
        return None

    try:
        resp_data = resp.json()
    except Exception:
        return None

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

    if price_str and not str(price_str).startswith(("RMB", "¥")):
        price_str = f"RMB {price_str}"

    # 门店提货
    pickup_stores = get_pickup_availability(session, sku, location=QUERY_LOCATION)

    available_stores = [s["门店名称"] for s in pickup_stores
                        if s["供货状态"] == "available"]
    unavailable_stores = [s["门店名称"] for s in pickup_stores
                          if s["供货状态"] == "unavailable"]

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


# =========================================================
# 主流程
# =========================================================
def main():
    detect_network_environment()

    session = create_session()

    print("正在检索 Apple 大陆官网所有在售 iPhone 系列入口...")
    discovered_targets = []
    try:
        resp = safe_request(session, f"{BASE_HOST}/shop/buy-iphone")
        if not resp:
            print("获取购买入口页面失败，请核查网络环境。")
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
    except Exception as e:
        print(f"抓取购买入口失败: {e}")
        return

    unique_targets = list({t["buy_url"]: t for t in discovered_targets}.values())
    print(f"共发现 {len(unique_targets)} 个 iPhone 系列，准备解析全部 SKU...")

    all_tasks = []
    for target in unique_targets:
        try:
            res_page = safe_request(session, target["buy_url"])
            skus = list(set(re.findall(
                r'"([A-Z0-9]{4,5}CH/A)"',
                res_page.text if res_page else ""
            )))
            if not skus:
                init_res = safe_request(session, f"{target['buy_url']}?step=init")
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
    print(f"\n全部系列 SKU 收集完毕，共 {total_tasks} 个配置，"
          f"启动 {MAX_WORKERS} 线程并发抓取...\n")

    all_iphone_products = []
    completed_count = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_map = {executor.submit(fetch_sku_detail, task): task
                      for task in all_tasks}

        for future in as_completed(future_map):
            completed_count += 1
            task = future_map[future]
            try:
                item = future.result()
                if item:
                    all_iphone_products.append(item)
                    print(
                        f"[{completed_count}/{total_tasks}] {item['商品标题']} | "
                        f"{item['外观颜色']} | {item['存储容量']} | "
                        f"现货: {item['有现货门店数']} 家 | "
                        f"暂无: {item['暂无供应门店数']} 家"
                    )
                else:
                    print(f"[{completed_count}/{total_tasks}] SKU {task['sku']} 返回为空")
            except Exception as exc:
                print(f"[{completed_count}/{total_tasks}] SKU {task['sku']} 执行异常: {exc}")

    output_file = "iphone_cn_specs_with_pickup.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_iphone_products, f, ensure_ascii=False, indent=2)

    print(f"\n抓取完成！成功收集 {len(all_iphone_products)}/{total_tasks} 个配置，"
          f"已保存至 {output_file}")


if __name__ == "__main__":
    main()