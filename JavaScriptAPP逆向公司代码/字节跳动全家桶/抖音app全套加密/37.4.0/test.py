import requests
import time

headers = {
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
    "cache-control": "no-cache",
    "pragma": "no-cache",
    "priority": "u=0, i",
    "sec-ch-ua": "\"Microsoft Edge\";v=\"147\", \"Not.A/Brand\";v=\"8\", \"Chromium\";v=\"147\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "none",
    "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36 Edg/147.0.0.0"
}
cookies = {
    "passport_csrf_token": "e8df12a37184a77dfc8e4ed42c2f3eb3",
    "passport_csrf_token_default": "e8df12a37184a77dfc8e4ed42c2f3eb3",
    "store-region": "cn-gd",
    "store-region-src": "did",
    "odin_tt": "efaaf5f68a699336afd6d1402db7b29804bb95ce543e47cb19cc06d26b6052cfd1589eadb1a49da9b5552641689b488d1eac438d64e03847184877c39267b1fdf1abde4264ff579620852d39fdbe9357"
}
url = "https://api5-normal-m-zjg.amemv.com/aweme/v1/danmaku/get_v2/"

# 基础参数
params = {
    "item_id": "7634189408371030251",
    "start_time": "0",
    "has_total": "true",
    "total": "29",
    "danmaku_density": "-1",
    "authentication_token": "MS4wLjAAAAAAL51Tf4bOe6USenXDBo32NVEf5AhcoPcvYykUgRvXFzQt8DddGyzixO-MNwnsI3_dnfLJg4zeRJdTGkWVfSKoNZRcdd5bu6JiUgzVn3Xwlt1JsVfULR58XZvbxLx4MUVIZK6us8dZtDfndqTcu7ih-ytH9CWx0fZDshpxD_TTme74flnax-KKeLwuF8s3sIhWgGFrLsvUMx9TE_rzgmDQH-Xvi7mvIT3kDpgb6ZcCMg3QzBr-c3Rub2oOqFfZTvh0",
    "duration": "5967",
    "is_lvideo": "false",
    "highlight_item_id": "null",
    "highlight_auth_token": "null",
    "highlight_type": "0",
    "pass_through_params": "{\"has_danmaku\":1}",
    "use_smart_mode": "false",
    "is_ad_flow": "false",
    "iid": "7636587423178540601",
    "device_id": "2825063062062503",
    "ac": "wifi",
    "channel": "gray_38700100",
    "aid": "1128",
    "app_name": "aweme",
    "version_code": "380700",
    "version_name": "38.7.0",
    "device_platform": "android",
    "os": "android",
    "ssmix": "a",
    "device_type": "SM-G780G",
    "device_brand": "samsung",
    "language": "zh",
    "os_api": "33",
    "os_version": "13",
    "manifest_version_code": "380700",
    "resolution": "1080"
}

all_danmaku = []
page = 1

while True:
    print(f"\n========== 正在抓取第 {page} 页 ==========")
    try:
        resp = requests.get(url, headers=headers, cookies=cookies, params=params, timeout=10)
        data = resp.json()
    except:
        print("请求失败，退出")
        break

    # 没有数据就退出
    if not data.get("danmaku_list"):
        print("✅ 所有弹幕抓取完成！")
        break

    danmaku_list = data["danmaku_list"]

    # 打印 + 保存
    for info in danmaku_list:
        text = info.get("text", "")
        print(text)
        all_danmaku.append(text)

    # ====================== 修复点：正确的翻页字段 ======================
    # 抖音这个接口 翻页用的是 【last_time】 不是 time！
    # ==================================================================
    last_time = data.get("last_time", 0)
    if last_time == 0:
        print("✅ 无更多分页，抓取结束")
        break

    params["start_time"] = last_time
    page += 1
    time.sleep(0.5)