import json
import requests

# 请求头配置
headers = {
    "host": "app.zhuanzhuan.com",
    "sec-ch-ua-platform": '"Android"',
    "user-agent": "Mozilla/5.0 (Linux; Android 13; SM-G780G Build/TP1A.220624.014; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/150.0.7871.124 Mobile Safari/537.36 zzVersion/12.14.1 zzT/15 zzDevice/1_88_3.0 zzApp/58ZhuanZhuan",
    "accept": "application/json, text/plain, */*",
    "sec-ch-ua": '"Not;A=Brand";v="8", "Chromium";v="150", "Android WebView";v="150"',
    "content-type": "application/x-www-form-urlencoded; charset=utf-8",
    "csrf-token": "2f636d7a5ce0573f6d23594c0fc28c60279ab824",
    "sec-ch-ua-mobile": "?1",
    "origin": "https://m.zhuanzhuan.com",
    "x-requested-with": "com.wuba.zhuanzhuan",
    "sec-fetch-site": "same-site",
    "sec-fetch-mode": "cors",
    "sec-fetch-dest": "empty",
    "referer": "https://m.zhuanzhuan.com/",
    "accept-language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
    "priority": "u=1, i",
}

# Cookie配置
cookies = {
    "t": "15",
    "tk": "F80166A221A7A508C59BFF0AB0E4DD7F",
    "v": "12.14.1",
    "channelid": "market_914",
    "request_remove_latlon": "0",
    "osv": "33",
    "model": "SM-G780G",
    "brand": "samsung",
    "networktype": "WIFI",
    "app-os": "android",
    "app-osv": "33",
    "app-resolution": "1080_2400",
    "app-city": "",
    "app-apn": "WIFI",
    "brandUpgradeAB": "0",
    "platformUpgradeRaw": "9311",
    "platformUpgradeSwitch": "1",
    "platformUpgradeLuxin": "3",
    "platformUpgradeYumi": "1",
    "dualTrackFinenessAbRaw": "C",
    "dualTrackFinenessAbSwitch": "1",
    "officialVerifyUnifyAB": "C",
    "feedRecommendation": "0",
    "fdevid": "DUDTwmK2jnxOwIEyBA2MJpbo-2isEf0aQdgf",
    "idzz": "CigADGpxomgSs1SwBHYMAg==",
    "isoffline": "1",
    "luxurySpecialItem": "3",
    "CBCHomePageAbTest": "3",
    "dualTrackCateAbSwitch": "1",
    "id58": "CigACGpxo14CTkH6BMoXAg==",
    "zz_t": "15",
    "uid": "2084555303412721024",
    "PPU": '"TT=2f636d7a5ce0573f6d23594c0fc28c60279ab824&UID=2084555303412721024&CT=1785832321039&SF=ZHUANZHUAN&SCT=1785835921039&V=2&K=1785772860&ET=1788424321039&AP=15"',
    "Safe-PPU": '"TT=2f636d7a5ce0573f6d23594c0fc28c60279ab824&UID=2084555303412721024&CT=1785832321039&SF=ZHUANZHUAN&SCT=1785835921039&V=2&K=1785772860&ET=1788424321039&AP=15"',
    "goods-token": '"2f8ff74acdfa2078ea1b90b83a2d229f,Jj80+f6lHXGfD2gu5Zd3eByttPvxwqUaUdF+eqRLU/uYeQoIuc1R1FNHhsxY8ZsD8gZyx/UbhVCwVWM9xr0R5w=="',
    "lon": "114.064096",
    "lat": "22.532198",
    "ZZ_SHOP_CHANNEL_ID": "2001",
    "zzreferer": "https%3A%2F%2Fm.zhuanzhuan.com%2Fplatform%2Fgame_business%2Findex.html%23%2FgameHome%2Findex",
}

url = "https://app.zhuanzhuan.com/api/gold_ship/calGoldPriceOfUser"

# 定义要爬取的目标类型列表
targets = [
    {"name": "金首饰", "modelId": "149363"},
    {"name": "黄金", "modelId": "149362"}
]

# 让用户自由输入每个品类的克重
for target in targets:
    while True:
        user_input = input(f"请输入 [{target['name']}] 的克重(克): ").strip()
        try:
            weight = float(user_input)
            if weight <= 0:
                print("输入的克重必须大于0，请重新输入。")
                continue
            # 将有效的克重保存到 target 字典中
            target["weight"] = str(weight)
            break
        except ValueError:
            print("输入无效，请输入正确的数字（例如: 5 或 10.5）。")

print("\n=== 提取到的有效数据 ===")

for target in targets:
    params = {
        "cateId": "1100003455",
        "modelId": target["modelId"],
        "priceType": "1",
        "weight": target["weight"],  # 使用用户输入的克重
        "performanceType": "3",
        "storeId": "2003818653383918592",
    }

    res = requests.get(url, headers=headers, cookies=cookies, params=params)
    res_json = res.json()

    if res_json.get("respCode") == 0:
        data = res_json.get("respData", {})

        gram_weight = data.get("gramWeight")
        gold_price_per_gram = float(data.get("goldPricePerGram", 0)) / 100
        gold_value = float(data.get("goldValue", 0)) / 100

        orig_per_gram_fee = float(data.get("originalPerGramServiceFee", 0)) / 100
        after_per_gram_fee = float(data.get("afterDiscountPerGramServiceFee", 0)) / 100
        orig_total_fee = float(data.get("originalTotalServiceFee", 0)) / 100
        after_total_fee = float(data.get("afterDiscountTotalServiceFee", 0)) / 100
        service_rate = float(data.get("serviceChargeRate", 0)) * 100

        total_recycle_price = float(data.get("totalRecyclePrice", 0)) / 100
        coupon_id = data.get("couponId")

        subsidy_res = data.get("serviceFeeSubsidyResult", {})
        total_subsidy = float(subsidy_res.get("totalSubsidyAmount", 0)) / 100

        subsidy_list = []
        for sub in subsidy_res.get("subsidyDetails", []):
            subsidy_list.append(
                {
                    "名称": sub.get("subsidyName"),
                    "折扣率": f"{sub.get('discountRate')}折",
                    "优惠金额": float(sub.get("subsidyAmount", 0)) / 100,
                }
            )

        result_dict = {
            "克重(g)": gram_weight,
            "今日金价(元/克)": gold_price_per_gram,
            "黄金总价值(元)": gold_value,
            "服务费率": f"{service_rate}%",
            "原单克服务费(元)": orig_per_gram_fee,
            "折后单克服务费(元)": after_per_gram_fee,
            "原总服务费(元)": orig_total_fee,
            "折后总服务费(元)": after_total_fee,
            "服务费共计优惠(元)": total_subsidy,
            "实际到手回收价(元)": total_recycle_price,
            "优惠券ID": coupon_id,
            "使用优惠明细": subsidy_list,
        }

        # 打印品类名称（金首饰/黄金）
        print(f"\n--- {target['name']} ---")
        # 打印对应的 JSON 数据
        print(json.dumps(result_dict, ensure_ascii=False, indent=4))
    else:
        print(f"获取 [{target['name']}] 失败，错误信息: {res_json.get('errorMsg')}")





