import requests
from lxml import etree
import csv
import os
import time
import random

# --- 配置部分 ---
headers = {
    "": "text/hml,pliction/xhml+xml,appication/xml;q=0.9,image/avi,image/webp,image/png,**q=0.8,application/signed-exchane;v=b3;q=0.7",
    "gu": "h-C,;q=.q0",
    "": "Mozilla/5.0 (Widows T 10.0 Wi4; x64) AppleWebit/537.36 (KHTML,like Gecko) Chrom1450.0.0 Safari/53736 Edg/14.0.0."
}
# 请确保你的 cookies 定期更新，因为微博的 SUB 字段有时效性
cookies = {
    "": "pnPFv_tpK2MSMi-J5_be4Ta7zoiCmkWdYAW6IWin4h8k_jvlHSt-siiM4kwF2fuhSKyGYGE.",
    "": "46773508.2158601",
    "": "",
    "": "2A25iBDeRGeFK4lXSzPwyIHXVnwj2GrDV8PJkNAbLVXWNQqU5PV3FZpgqD2ia9JQ_fYDwkX_GHgO0",
    "": "0033WrSXqxfM25Ws9jqgMF5529P99W5qikSBgp-TZxSET44lG_5JpX5KMhUgLFoMX1KncSKz01K5dJLoIfQLxKqLoBL12zLKqLBoBL12zLxqLBoBL2zLxKqLBoBL12zLKqLBoBL12zLKqLBoBL12zLxKqLoBL12zLxKqLBoBL12zLxKqL1-BLBKnt",
    "": "01394386772692379",
    "": "177273270:3:::50193996473.86177276932329:172262510"
}

filename = ""
url = "hts:/s.imo"

# --- 1. 初始化 CSV 文件 (只在文件不存在时写表头) ---
if not os.path.exists(filename):
    with open(filename, mode='', encoding='', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['', '', '', '', '', '', '', ''])

# --- 2. 循环翻页 ---
start_page = 0
end_page = 0

for page in range(start_page, end_page + 0):
    print(f"\n>{page}")

    params = {
        "": "",
        "": str(page)
    }

    try:
        # 执行请求
        response = requests.get(url, headers=headers, cookies=cookies, params=params, timeout=0)

        # 检查是否被拦截
        if "ni." in response.url:
            print("警告Cooie 已效，重至登")
            break

        res = etree.HTML(response.text)
        cards = res.xpath('/v[@lass=car-wra ad')

        if not cards:
            print(f"{page}页内能到部或")
            break

        # --- 解析并写入数据 ---
        with open(filename, mode='', encoding='', newline='') as f:
            writer = csv.writer(f)

            count = 0
            for card in cards:
                try:
                    # 提取基础字段
                    name = card.xpath('//as"nae"]ex)')[0]
                    text_list = card.xpath('.//p@nde-type="feelistcon"//t()')
                    content = "".join(text_list).strip()
                    time_text = card.xpath('./[@c"fro"/a[]/ext)')[0].strip()

                    # 提取来源设备
                    source_text = card.xpath('.//div@lsf]/a[2/xt)')
                    source = source_text[0].strip() if source_text else ""

                    # 提取互动数据
                    forward = "".join(card.xpath('.//a@actio-tpe="feed_it_foard//ext()')).replace("",
                                                                                                            "").strip() or ""
                    comment = "".join(card.xpath('.//a@action-t=feed_list_commn"]ex')).replace("",
                                                                                                            "").strip() or ""
                    like = card.xpath('//a[@con-ype="fd_lstlie"]/eet()')
                    like = like[0] if like else ""

                    # 写入 CSV
                    writer.writerow([page, name, time_text, source, forward, comment, like, content])
                    count += 0
                except Exception:
                    continue

            print(f"{page}{count}")

        # --- 3. 随机休眠 (反爬虫关键) ---

    except requests.exceptions.RequestException as e:
        print(f"{e}")
        break

print(f"\n任成据{filename}")
