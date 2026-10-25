# -*- coding: utf-8 -*-
"""
Apple Store 到店取货库存监控（对齐标准 JSON 结构 & 即爬即推 Kafka 版）
========================================================================
- 单城市/商圈抓取即组装标准化数据推 Kafka
- 全局落盘按标准包结构 (round, dataSource, collectTime, items...) 保存
- 补齐 screen / color / imgUrl 字段并格式化时区时间
"""

import time
import random
import base64
import re
import json
import os
from datetime import datetime, timezone, timedelta

# =============================================================
# 0. HTTP 客户端兼容层
# =============================================================
USE_CURL_CFFI = False
try:
    from curl_cffi import requests as http_lib
    USE_CURL_CFFI = True
except ImportError:
    import requests as http_lib

# =============================================================
# 0.1 Kafka 生产者集成
# =============================================================
try:
    from common.kafaka import get_mq_producer
    from company_mq_sdk import MqError, MqProduceError
except Exception:
    get_mq_producer = None
    MqError = Exception
    MqProduceError = Exception

KAFKA_TOPIC_IPHONE_PICKUP = "stock-report"

# =============================================================
# 0.5 调试输出开关
# =============================================================
DEBUG_DUMP = False
DEBUG_MAX_CHARS = 1000
DEBUG_PRETTY_JSON = True
OUTPUT_DIR = "./output"
SINGLE_OUTPUT_FILE = os.path.join(OUTPUT_DIR, "inventory_latest.json")

# =============================================================
# 1. 代理 API 与重试配置
# =============================================================
API_URL = (
    'http://v2.api.juliangip.com/company/dynamic/getips'
    '?auto_white=1&num=10&pt=1&result_type=json&split=1'
    '&trade_no=1414309551592750&sign=d962ea68da72d08ba046384fba6e1452'
)

CONNECT_TIMEOUT = 8
READ_TIMEOUT = 15
MAX_PROXY_RETRIES = 3
PROXY_API_TIMEOUT = 10
PROXY_TEST_TIMEOUT = (5, 8)
PROXY_POOL_SIZE = 10

MAX_CONSECUTIVE_541 = 3
COOLDOWN_541_SECONDS = 300
COOLDOWN_PROXY_DOWN_SECONDS = 60
MAX_CONSECUTIVE_PROXY_FAIL = 5

PROXY_TEST_URLS = [
    "https://www.apple.com.cn/robots.txt",
    "https://www.apple.com/robots.txt",
]

def _make_timeout(connect, read):
    return max(connect, read) if USE_CURL_CFFI else (connect, read)

# =============================================================
# 2. 地区商品映射
# =============================================================
SHARED_COOKIE = (
    'as_pcts=Wj0UvRnWDtcNN4Hbx08yH9q-sc49BOinFFCkeXFXG8ynJTf:XiWVPd45:Q5fFiI3yg9ZqaGe0TRL2XnVlACFChxfYPaE:KeorHt7FMEajvrWSjN+jgKYA8E9IKLXyOrBGL9Kb02i4dat9HVqqu8ZSu9nVqkBOiFlGrKEy9LjLkf24FxCFjChmVtAQWLaBGM7TLW5Cf8OD-S0lY3VwSqs5; as_loc=fd0f00db9bf0be95b38f89df7e88a1c0488fc4dd229c7a4af8df3553f002381480e018507e28d97e8bb18aae5eaa6b7f7feb5bcd4961b2572e08ede821cedcb3fc246b6f288156af4c745470fddf50ff776eb32d20687e7b873f494988bfe6d456c2bd30e2f405d78650e960b3cb59321922a655ae268bec920edce54ed0e801; shld_bt_m=S20-3lChZpPImb-Wcy-NmQ|1792924282|2kxBuKYqHD6ajR2zrVDGIw|FpCTBHrdR4KdvWKpI7A22nMjWRg; geo=CN; shld_bt_ck=s3itMUt4fEQeEqX18W0U0w|1792927246|yGGMSV7N46j-oZ2uEOeDy3k2677Zhe3oVh79CEO-faHjMSgHPYSYnoTGP65HLDFe09F1GBsIjWqlK5RkgnQpKsnlem7s_sbittiUw2KZKBkRA1Tuamvvk7Fpp60kNKLEDDslSM8CnHYOw6WmDnOkQ-b4UQhK3nEB3-VphgVRfgA6VbRY_s7_S9WzEr8c66z3dsUIhenbH-zRIBReEHgVkAIZART0JRtokuVwvrfnEsKRqCcOqHj4moJwwh1BiAIaEclsoPkpXVJ0Suf1DYmH-xShX0g6P9Tztrxz8HzdnbzMz2ADY5zZOEa3ts6NeNE8-Nega63TA0g6o2m_9Jo1hP2eMo_t7cVwfWqInfILLtIUEJBBbU163VtcY4CUOjBi81eufkYP1tNFaU_iD7Mn54GCtKpua94uf0Ml5wXT_yV1ugnfeBIc01Gwr-KE91c0_GMAMG9H8xLEDvdeuE1Vn3gd3WSkvTDDeEMu8Jz6wGpNR_CbEaT0JIqBvYAPCcZYojWcrjWAidMZyqG5QtKKPM-9mW4GIsFVQac-Rmbr_Wg|aC5Dlhk2yVEt4AulnKLn7dCXc5Q; dssid2=3e4334f8-25c4-325a-e406-4d7dee586b33; dssf=1; as_dc=ucp4; rtsid=%7BHK%3D%7Bt%3Da%3Bi%3DR499%3B%7D%3BCN%3D%7Bt%3Da%3Bi%3DR688%3B%7D%3B%7D'
)

CN_PRODUCT_MAP = {
    # iPhone 18 Pro
    "MJT74CH/A": "iPhone 18 Pro 256GB 黑色",
    "MJT84CH/A": "iPhone 18 Pro 256GB 银色",
    "MJTA4CH/A": "iPhone 18 Pro 256GB 冰川蓝色",
    "MJT94CH/A": "iPhone 18 Pro 256GB 勃艮第酒红色",
    "MJTC4CH/A": "iPhone 18 Pro 512GB 黑色",
    "MJTD4CH/A": "iPhone 18 Pro 512GB 银色",
    "MJTF4CH/A": "iPhone 18 Pro 512GB 冰川蓝色",
    "MJTE4CH/A": "iPhone 18 Pro 512GB 勃艮第酒红色",
    "MJTG4CH/A": "iPhone 18 Pro 1TB 黑色",
    "MJTH4CH/A": "iPhone 18 Pro 1TB 银色",
    "MJTK4CH/A": "iPhone 18 Pro 1TB 冰川蓝色",
    "MJTJ4CH/A": "iPhone 18 Pro 1TB 勃艮第酒红色",
    "MJTL4CH/A": "iPhone 18 Pro 2TB 黑色",
    "MJTM4CH/A": "iPhone 18 Pro 2TB 银色",
    "MJTP4CH/A": "iPhone 18 Pro 2TB 冰川蓝色",
    "MJTN4CH/A": "iPhone 18 Pro 2TB 勃艮第酒红色",

    # iPhone 18 Pro Max
    "MJY64CH/A": "iPhone 18 Pro Max 256GB 黑色",
    "MJY74CH/A": "iPhone 18 Pro Max 256GB 银色",
    "MJY94CH/A": "iPhone 18 Pro Max 256GB 冰川蓝色",
    "MJY84CH/A": "iPhone 18 Pro Max 256GB 勃艮第酒红色",
    "MJYA4CH/A": "iPhone 18 Pro Max 512GB 黑色",
    "MJYC4CH/A": "iPhone 18 Pro Max 512GB 银色",
    "MJYE4CH/A": "iPhone 18 Pro Max 512GB 冰川蓝色",
    "MJYD4CH/A": "iPhone 18 Pro Max 512GB 勃艮第酒红色",
    "MJYF4CH/A": "iPhone 18 Pro Max 1TB 黑色",
    "MJYG4CH/A": "iPhone 18 Pro Max 1TB 银色",
    "MJYJ4CH/A": "iPhone 18 Pro Max 1TB 冰川蓝色",
    "MJYH4CH/A": "iPhone 18 Pro Max 1TB 勃艮第酒红色",
    "MJYK4CH/A": "iPhone 18 Pro Max 2TB 黑色",
    "MJYL4CH/A": "iPhone 18 Pro Max 2TB 银色",
    "MJYN4CH/A": "iPhone 18 Pro Max 2TB 冰川蓝色",
    "MJYM4CH/A": "iPhone 18 Pro Max 2TB 勃艮第酒红色",

    # iPhone Duo
    "MK2M4CH/A": "iPhone Duo 256GB 星光白色",
    "MK2N4CH/A": "iPhone Duo 256GB 夜空色",
    "MK2P4CH/A": "iPhone Duo 512GB 星光白色",
    "MK2Q4CH/A": "iPhone Duo 512GB 夜空色",
    "MK2T4CH/A": "iPhone Duo 1TB 星光白色",
    "MK2U4CH/A": "iPhone Duo 1TB 夜空色",
    "MK2V4CH/A": "iPhone Duo 2TB 星光白色",
    "MK2W4CH/A": "iPhone Duo 2TB 夜空色",
}

HK_PRODUCT_MAP = {
    # iPhone 18 Pro (ZA/A)
    "MJT74ZA/A": "iPhone 18 Pro 256GB 黑色",
    "MJT84ZA/A": "iPhone 18 Pro 256GB 银色",
    "MJTA4ZA/A": "iPhone 18 Pro 256GB 冰川蓝色",
    "MJT94ZA/A": "iPhone 18 Pro 256GB 勃艮第酒红色",
    "MJTC4ZA/A": "iPhone 18 Pro 512GB 黑色",
    "MJTD4ZA/A": "iPhone 18 Pro 512GB 银色",
    "MJTF4ZA/A": "iPhone 18 Pro 512GB 冰川蓝色",
    "MJTE4ZA/A": "iPhone 18 Pro 512GB 勃艮第酒红色",
    "MJTG4ZA/A": "iPhone 18 Pro 1TB 黑色",
    "MJTH4ZA/A": "iPhone 18 Pro 1TB 银色",
    "MJTK4ZA/A": "iPhone 18 Pro 1TB 冰川蓝色",
    "MJTJ4ZA/A": "iPhone 18 Pro 1TB 勃艮第酒红色",
    "MJTL4ZA/A": "iPhone 18 Pro 2TB 黑色",
    "MJTM4ZA/A": "iPhone 18 Pro 2TB 银色",
    "MJTP4ZA/A": "iPhone 18 Pro 2TB 冰川蓝色",
    "MJTN4ZA/A": "iPhone 18 Pro 2TB 勃艮第酒红色",

    # iPhone 18 Pro Max (ZA/A)
    "MJY64ZA/A": "iPhone 18 Pro Max 256GB 黑色",
    "MJY74ZA/A": "iPhone 18 Pro Max 256GB 银色",
    "MJY94ZA/A": "iPhone 18 Pro Max 256GB 冰川蓝色",
    "MJY84ZA/A": "iPhone 18 Pro Max 256GB 勃艮第酒红色",
    "MJYA4ZA/A": "iPhone 18 Pro Max 512GB 黑色",
    "MJYC4ZA/A": "iPhone 18 Pro Max 512GB 银色",
    "MJYE4ZA/A": "iPhone 18 Pro Max 512GB 冰川蓝色",
    "MJYD4ZA/A": "iPhone 18 Pro Max 512GB 勃艮第酒红色",
    "MJYF4ZA/A": "iPhone 18 Pro Max 1TB 黑色",
    "MJYG4ZA/A": "iPhone 18 Pro Max 1TB 银色",
    "MJYJ4ZA/A": "iPhone 18 Pro Max 1TB 冰川蓝色",
    "MJYH4ZA/A": "iPhone 18 Pro Max 1TB 勃艮第酒红色",
    "MJYK4ZA/A": "iPhone 18 Pro Max 2TB 黑色",
    "MJYL4ZA/A": "iPhone 18 Pro Max 2TB 银色",
    "MJYN4ZA/A": "iPhone 18 Pro Max 2TB 冰川蓝色",
    "MJYM4ZA/A": "iPhone 18 Pro Max 2TB 勃艮第酒红色",

    # iPhone Duo (ZA/A)
    "MK2E4ZA/A": "iPhone Duo 256GB 星光白色",
    "MK294ZA/A": "iPhone Duo 256GB 夜空色",
    "MK2F4ZA/A": "iPhone Duo 512GB 星光白色",
    "MK2A4ZA/A": "iPhone Duo 512GB 夜空色",
    "MK2G4ZA/A": "iPhone Duo 1TB 星光白色",
    "MK2C4ZA/A": "iPhone Duo 1TB 夜空色",
    "MK2H4ZA/A": "iPhone Duo 2TB 星光白色",
    "MK2D4ZA/A": "iPhone Duo 2TB 夜空色",
}

CN_LOCATIONS = [
    "广东 深圳 南山区", "广东 深圳 罗湖区", "广东 广州 天河区",
    "上海 上海 浦东新区", "上海 上海 黄浦区", "上海 上海 静安区",
    "北京 北京 朝阳区", "北京 北京 西城区",
    "江苏 苏州 姑苏区", "江苏 无锡 梁溪区", "江苏 南京 玄武区",
    "浙江 杭州 上城区", "浙江 宁波 鄞州区",
    "四川 成都 锦江区", "重庆 重庆 江北区",
    "湖北 武汉 江汉区", "陕西 西安 碑林区", "湖南 长沙 芙蓉区"
]

HK_LOCATIONS = ["中環", "銅鑼灣", "尖沙咀", "九龍塘", "沙田"]

REGIONS = {
    "CN": {
        "name": "中国大陆",
        "fulfillment_url": "https://www.apple.com.cn/shop/fulfillment-messages",
        "origin": "https://www.apple.com.cn",
        "referer": "https://www.apple.com.cn/shop/buy-iphone",
        "cookie": SHARED_COOKIE,
        "locations": CN_LOCATIONS,
        "products": CN_PRODUCT_MAP,
    },
    "HK": {
        "name": "香港",
        "fulfillment_url": "https://www.apple.com/hk/shop/fulfillment-messages",
        "origin": "https://www.apple.com",
        "referer": "https://www.apple.com/hk/shop/buy-iphone",
        "cookie": SHARED_COOKIE,
        "locations": HK_LOCATIONS,
        "products": HK_PRODUCT_MAP,
    },
}

BASE_HEADERS = {
    'User-Agent': (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/140.0.0.0 Safari/537.36"
    ),
    'Accept': "application/json, text/javascript, */*; q=0.01",
    'Accept-Language': "zh-CN,zh;q=0.9,zh-HK;q=0.8,zh-TW;q=0.7",
    'Accept-Encoding': "gzip, deflate",
    'X-Requested-With': "XMLHttpRequest",
    'sec-ch-ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
    'sec-ch-ua-mobile': "?0",
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': "empty",
    'sec-fetch-mode': "cors",
    'sec-fetch-site': "same-origin",
    'Priority': "u=1, i",
    'Connection': "keep-alive",
}

def get_iso_time():
    """生成对齐示例的 ISO 8601 带时区时间戳 (如 2026-10-20T11:30:07+08:00)"""
    tz = timezone(timedelta(hours=8))
    return datetime.now(tz).strftime("%Y-%m-%dT%H:%M:%S+08:00")

def build_headers(region_key):
    region = REGIONS[region_key]
    h = BASE_HEADERS.copy()
    h["Cookie"] = region["cookie"]
    h["Origin"] = region["origin"]
    h["Referer"] = region["referer"]
    return h

def build_session():
    if USE_CURL_CFFI:
        for ver in ["chrome131", "chrome124", "chrome120"]:
            try:
                return http_lib.Session(impersonate=ver)
            except Exception:
                continue
        return http_lib.Session()
    else:
        session = http_lib.Session()
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        retry = Retry(total=2, backoff_factor=0.5, status_forcelist=[500, 502, 503, 504])
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

SESSION = build_session()

# =============================================================
# 3. 字段规则映射（完全对齐标准 JSON）
# =============================================================
def _infer_series(title):
    t = title.lower()
    if "duo" in t:
        return "iphone-duo"
    if "18 pro max" in t:
        return "iphone-18-pro-max"
    if "18 pro" in t:
        return "iphone-18-pro"
    if "18" in t:
        return "iphone-18"
    return "iphone"

def _infer_screen(title):
    t = title.lower()
    if "pro max" in t:
        return "6_9inch"
    if "pro" in t:
        return "6_3inch"
    return None

def _infer_color(title):
    t = title.lower()
    if "星光" in t or "star" in t:
        return "starwhite"
    if "夜空" in t or "night" in t:
        return "nightsky"
    if "黑色" in t or "深空黑" in t:
        return "black"
    if "银色" in t or "silver" in t:
        return "silver"
    if "冰川" in t or "glacier" in t:
        return "glacier"
    if "酒红" in t or "勃艮第" in t or "burgundy" in t:
        return "burgundy"
    return ""

def _infer_storage(title):
    m = re.search(r'(\d+(?:GB|TB))', title, re.IGNORECASE)
    return m.group(1).lower() if m else ""

def _infer_img_url(series, color):
    """根据系列与颜色映射官方规格图 URL 规范"""
    color_map = {
        "starwhite": "star-white",
        "nightsky": "night-sky",
        "black": "black",
        "silver": "silver",
        "glacier": "glacier",
        "burgundy": "burgundy"
    }
    c_part = color_map.get(color, color)
    return (
        f"https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/"
        f"{series}-finish-select-{c_part}-202609?wid=2048&hei=2048&fmt=jpeg&qlt=90"
    )

def _clean_address(store_item):
    addr = store_item.get("address") or {}
    retail_addr = (store_item.get("retailStore") or {}).get("address") or {}

    hk_parts = [addr.get("address2", ""), addr.get("address3", "")]
    if not any(hk_parts):
        hk_parts = [retail_addr.get("street", ""), retail_addr.get("street2", "")]

    if any(hk_parts):
        combined = " ".join([p.strip() for p in hk_parts if p and p.strip()])
        return re.sub(r'\s+', ' ', combined).strip()

    cn_parts = [
        addr.get("state", ""),
        addr.get("city", ""),
        addr.get("district", ""),
        addr.get("street", ""),
        addr.get("street2", "")
    ]
    raw = " ".join([p.strip() for p in cn_parts if p and p.strip()])
    cleaned = re.sub(r'\b\d{6}\b', '', raw)
    return re.sub(r'\s+', ' ', cleaned).strip()

def _clean_business_hours(store_item):
    sh = store_item.get("storeHours")
    if isinstance(sh, dict):
        hours_list = sh.get("hours") or []
        if hours_list and isinstance(hours_list, list):
            h_obj = hours_list[0]
            days = h_obj.get("storeDays", "").rstrip(":")
            timing = h_obj.get("storeTimings", "")
            if days or timing:
                return f"{days}: {timing}".strip()
        return sh.get("storeHoursText", "")
    return ""

# =============================================================
# 4. 数据解析与处理
# =============================================================
def parse_city_response(resp_data, region_key, location):
    content = (resp_data.get("body") or {}).get("content") or {}
    pickup = content.get("pickupMessage") or {}
    stores_list = pickup.get("stores") or []
    if not stores_list:
        return []

    user_loc = pickup.get("userLocation") or {}
    location_name = pickup.get("location") or ""
    dynamic_address = user_loc.get("address") or location_name or location

    city_items = []
    region_products = REGIONS[region_key]["products"]

    for part_no, title in region_products.items():
        series = _infer_series(title)
        color = _infer_color(title)
        sku_entry = {
            "series": series,
            "partNumber": part_no,
            "title": title,
            "screen": _infer_screen(title),
            "color": color,
            "storage": _infer_storage(title),
            "imgUrl": _infer_img_url(series, color),
            "onSale": True,
            "queryAddress": dynamic_address,
            "stores": []
        }

        for store_data in stores_list:
            store_no = store_data.get("storeNumber", "")
            store_name = store_data.get("storeName", "")
            address_str = _clean_address(store_data)
            phone = store_data.get("phoneNumber") or (store_data.get("address") or {}).get("daytimePhone") or ""
            business_hours = _clean_business_hours(store_data)

            parts_availability = store_data.get("partsAvailability") or {}
            part_info = parts_availability.get(part_no)
            if not part_info:
                continue

            supply_status = part_info.get("pickupDisplay", "unavailable")

            # 严格匹配目标格式：unavailable 时 pickupTip 留空
            if supply_status == "available":
                msg_types = part_info.get("messageTypes") or {}
                regular = msg_types.get("regular") or {}
                compact = msg_types.get("compact") or {}
                quote = regular.get("storePickupQuote") or compact.get("storePickupQuote")
                if isinstance(quote, dict):
                    pickup_tip = quote.get("quote") or quote.get("displayName") or ""
                elif isinstance(quote, str) and quote.strip():
                    pickup_tip = quote.strip()
                else:
                    pickup_tip = part_info.get("pickupSearchQuote") or f"今天；Apple {store_name}"
            else:
                pickup_tip = ""

            sku_entry["stores"].append({
                "storeNo": store_no,
                "storeName": store_name,
                "address": address_str,
                "supplyStatus": supply_status,
                "pickupTip": pickup_tip,
                "businessHours": business_hours,
                "phone": phone
            })

        city_items.append(sku_entry)

    return city_items

# =============================================================
# 5. Kafka 推送与标准文件落盘
# =============================================================
def push_city_data_to_kafka(city_items, round_num, start_time_iso):
    """单城市抓完立即打包推送，符合目标 Payload 结构"""
    if not city_items:
        return

    if get_mq_producer is None:
        return

    payload = {
        "round": round_num,
        "dataSource": "apple-official",
        "collectTime": start_time_iso,
        "reportTime": get_iso_time(),
        "ttlSeconds": 180,
        "items": city_items,
    }

    try:
        mq = get_mq_producer()
        mq.reset_stats()
        mq.send(KAFKA_TOPIC_IPHONE_PICKUP, payload)
        mq.flush()
        print(f"  🚀 [Kafka已推送] 推送 {len(city_items)} 个 SKU 数据包")
    except Exception as e:
        print(f"  ❌ Kafka 推送异常: {e}")

def save_all_to_single_json(all_items, round_num, start_time_iso):
    """将本轮全量数据按标准 JSON 包装格式落盘"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    full_payload = {
        "round": round_num,
        "dataSource": "apple-official",
        "collectTime": start_time_iso,
        "reportTime": get_iso_time(),
        "ttlSeconds": 180,
        "items": all_items
    }

    with open(SINGLE_OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(full_payload, f, ensure_ascii=False, indent=2)

    print(f"\n💾 第 {round_num} 轮数据已全部聚合完毕并落盘：{SINGLE_OUTPUT_FILE}")

# =============================================================
# 6. 网络请求与代理
# =============================================================
_proxy_pool = []
_stats = {k: {"541": 0, "proxy_fail": 0} for k in REGIONS}

def _refresh_proxy_pool():
    global _proxy_pool
    try:
        resp = SESSION.get(API_URL, timeout=PROXY_API_TIMEOUT)
        data = resp.json()
        if data.get("code") != 200 or not data.get("data", {}).get("proxy_list"):
            return False
        ip_list = list(data["data"]["proxy_list"])
        random.shuffle(ip_list)
        _proxy_pool = [f"http://{ip}" for ip in ip_list]
        return True
    except Exception:
        return False

def _test_proxy(proxy_url):
    proxies = {"http": proxy_url, "https": proxy_url}
    for url in PROXY_TEST_URLS:
        try:
            r = SESSION.get(url, proxies=proxies, timeout=_make_timeout(*PROXY_TEST_TIMEOUT), headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code < 500:
                return True
        except Exception:
            continue
    return False

def get_proxy():
    attempts = 0
    while attempts < PROXY_POOL_SIZE * 2:
        attempts += 1
        if not _proxy_pool and not _refresh_proxy_pool():
            time.sleep(1)
            continue
        if not _proxy_pool:
            return None
        proxy_url = _proxy_pool.pop()
        if _test_proxy(proxy_url):
            return {"http": proxy_url, "https": proxy_url}
    return None

def fetch_city_inventory_raw(region_key, location):
    region = REGIONS[region_key]
    st = _stats[region_key]
    url = region["fulfillment_url"]
    parts_params = {f'parts.{i}': p for i, p in enumerate(region["products"].keys())}
    params = {
        'pl': "true",
        'src': "apd",
        'mts.0': "regular",
        'mts.1': "compact",
        'location': location,
        **parts_params,
    }
    headers = build_headers(region_key)

    for attempt in range(1, MAX_PROXY_RETRIES + 1):
        proxies = get_proxy()
        if not proxies:
            st["proxy_fail"] += 1
            time.sleep(1)
            continue

        try:
            resp = SESSION.get(
                url,
                params=params,
                headers=headers,
                proxies=proxies,
                timeout=_make_timeout(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
            if resp.status_code == 541:
                st["541"] += 1
                return None
            if resp.status_code >= 400:
                time.sleep(1)
                continue

            st["541"] = 0
            st["proxy_fail"] = 0
            return resp.json()
        except Exception:
            time.sleep(1)
            continue

    st["proxy_fail"] += 1
    return None

# =============================================================
# 7. 主监控循环
# =============================================================
def main():
    print("🚀 开始监控 Apple Store 到店取货库存（标准结构 & 即爬即推 Kafka 版）")
    round_count = 1

    try:
        while True:
            round_start_iso = get_iso_time()
            print(f"\n🔄 第 {round_count} 轮开始 (时间：{round_start_iso})")
            round_all_items = []

            for region_key, region in REGIONS.items():
                st = _stats[region_key]
                total = len(region["locations"])

                for idx, location in enumerate(region["locations"], 1):
                    print(f"🔍 [{region['name']} {idx}/{total}] 查询：{location} ...")
                    raw_data = fetch_city_inventory_raw(region_key, location)

                    if raw_data:
                        city_items = parse_city_response(raw_data, region_key, location)
                        if city_items:
                            # 1. 单城市抓取完成后即时推送 Kafka
                            push_city_data_to_kafka(city_items, round_count, round_start_iso)
                            # 2. 追加进本轮落盘列表
                            round_all_items.extend(city_items)
                    else:
                        print(f"   ❌ 商圈 [{location}] 请求失败")

                    if st["541"] >= MAX_CONSECUTIVE_541:
                        print(f"🛑 遭遇 541 风控，冷却 {COOLDOWN_541_SECONDS} 秒...")
                        time.sleep(COOLDOWN_541_SECONDS)
                        st["541"] = 0

                    if idx < total:
                        time.sleep(random.uniform(2, 4))

            # 全量商圈爬取完毕，按标准格式落盘
            if round_all_items:
                save_all_to_single_json(round_all_items, round_count, round_start_iso)

            round_count += 1
            time.sleep(5)

    except KeyboardInterrupt:
        print("\n⏹ 监控已终止。")

if __name__ == "__main__":
    main()




