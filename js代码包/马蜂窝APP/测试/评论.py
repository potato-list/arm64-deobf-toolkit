import requests
import csv

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI MiniProgramEnv/Windows WindowsWechat/WMPF WindowsWechat(0x63090a13) UnifiedPCWindowsWechat(0xf2541022) XWEB/16467",
    "Accept": "application/json, text/plain, */*",
    "isMicroMessenger": "true",
    "dpid": "3h1lL0Q4_xuIzfKg3dhdRyqMKs1iSi62mBmvObRSI5U",
    "appVersion": "9.38.0",
    "channel": "weixin",
    "appName": "dianping-wxapp",
    "token": "0202ba2279352d554162907c81cf0526d730204df550db761d3cd95631e5785744987a74f899c52e985efed563baf28a342c597c78f89388706200000000493200005808b8f6bf94537b6989231d6cfcc623623ded67e348a3be74a1d9b4104a6bac113050710029e3e6a4b8e29497872c03",
    "Origin": "https://m.dianping.com",
    "Sec-Fetch-Site": "same-site",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Dest": "empty",
    "Referer": "https://m.dianping.com/",
    "Accept-Language": "zh-CN,zh;q=0.9"
}
cookies = {
    "locallat": "22.54286003112793",
    "locallng": "114.05956268310547",
    "geoType": "wgs84",
    "_lxsdk_cuid": "19c97de5496c8-09c8a521a794f3-36656d4f-190140-19c97de5496c8",
    "_lxsdk": "19c97de5496c8-09c8a521a794f3-36656d4f-190140-19c97de5496c8",
    "_hc.v": "9afa9df1-4807-7040-7950-7d251e5f31d5.1772074456",
    "WEBDFPID": "vw369w49169v51w4z661456x7752552780x02wv389z97958x4vyxxz4-1772160859383-1772074458618GMUQISGfd79fef3d01d5e9aadc18ccd4d0c95078047",
    "utm_source_rg": "AM%25640OIOR%25448%25VxwEsxHsDEsVjDxH4EEDHjEoBBj8jj8BK2o28xVwKs4sBsjKoHVaoo4H",
    "dper": "0202ba2279352d554162907c81cf0526d730204df550db761d3cd95631e5785744987a74f899c52e985efed563baf28a342c597c78f89388706200000000493200005808b8f6bf94537b6989231d6cfcc623623ded67e348a3be74a1d9b4104a6bac113050710029e3e6a4b8e29497872c03",
    "_lx_utm": "utm_source%3Dminiapp_bcbsousuozhidaka",
    "_lxsdk_s": "19c97de5497-c40-cfe-52c%7C%7C487"
}
url = "https://mapi.dianping.com/mapi/shoprank/musteatfirstscreen.bin"
params = {
    "platform": "1",
    "cityId": "258",
    "sceneId": "250",
    "sortType": "0",
    "lat": "22.54286003112793",
    "lng": "114.05956268310547",
    "isFirstScreen": "false",
    "pageType": "1",
    "originCityId": "258",
    "districtId": "0",
    "districtType": "0",
    "shopType": "10",
    "categoryId": "110",
    "yodaReady": "h5",
    "csecplatform": "4",
    "csecversion": "4.2.0",
    "mtgsig": "{\"a1\":\"1.2\",\"a2\":1772077293816,\"a3\":\"vw369w49169v51w4z661456x7752552780x02wv389z97958x4vyxxz4\",\"a5\":\"7iexv/UOGEYNo55C5fV+tj+oTVWOLXGsBODj7DPTQETyEOk1ac/wbG+caY0lJMaaypwR4k2I+9OuTjR4i1mccUM1o9cSVjrG/BnVg1cJLb8ivAhwOIG/7zaNOzaM\",\"a6\":\"hs1.6dY6lZxxZl+YZepnGu2eA5v7QuG7ZQRa8NzGl7TNwujhuxoEyc9HiXvIX/NLjFLqpVvK8/3tFETZcZPu+zSK1oshmn4RtkPCSEqir/N/ru1bZ8L8L3RP/TteODJjFm0fAVYAtz3Ij4EhDa9k+SWa8xcpWuPOROsZVpXaS5iM4KSc=\",\"a8\":\"fbd718ceda07d9280f830b791fbb6ce4\",\"a9\":\"4.2.0,7,109\",\"a10\":\"3f\",\"x0\":4,\"d1\":\"516a3678572c6849102a0a1706465e39\"}"
}


response = requests.get(url, headers=headers, cookies=cookies, params=params).json()
shop_list = response.get("shopList", [])  # 使用get方法避免KeyError

# 定义CSV文件路径和表头
csv_file = "dianping_shops.csv"
headers_csv = ["价格", "名称", "评分"]

# 写入CSV文件
with open(csv_file, mode='w', newline='', encoding='utf-8-sig') as file:
    # 创建CSV写入对象
    writer = csv.DictWriter(file, fieldnames=headers_csv)

    # 写入表头
    writer.writeheader()

    # 遍历店铺列表并写入数据
    for shop in shop_list:
        # 处理可能缺失的字段，避免KeyError
        price = shop.get('price', '无价格')
        name = shop.get('shopName', '无名店铺')
        score = shop.get('fiveScore', '无评分')

        # 构造字典并写入
        shop_data = {
            '价格': price,
            '名称': name,
            '评分': score
        }
        writer.writerow(shop_data)
        print(shop_data)  # 保留控制台输出

print(f"\n数据已成功保存到 {csv_file} 文件中！")


