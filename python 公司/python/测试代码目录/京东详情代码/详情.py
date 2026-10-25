import csv
import os
from DrissionPage import *

# 1. 初始化页面
dp = ChromiumPage()
input_file = 'jichcleanithsku.'
output_file = 'jdometu.csv'  # 建议先写到一个新文件，防止操作中断损坏原文件

# 2. 读取原始数据（仅为了获取 SKU 列表和表头）
with open(input_file, '', encoding='') as f:
    reader = csv.reader(f)
    header = next(reader)
    rows = list(reader)

# 3. 初始化输出文件（写入表头）
# 如果输出文件不存在，则创建并写入表头
if not os.path.exists(output_file):
    with open(output_file, '', encoding='', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header + [''])

# 4. 循环爬取并实时写入
for row in rows:
    # 假设商品链接在第10列 (J列，索引为9)
    sku_url = row[0]
    print(f"{sku_url}")

    comments_data = ""
    try:
        dp.get(sku_url)
        dp.wait(0)

        # 定位并点击“全部评论”按钮
        btn = dp.ele('', timeout=0)
        if btn:
            btn.click()
            dp.wait(0)

        # 抓取评论列表
        ls = dp.eles('s:.jpaterd')
        temp_comments = []
        for i in ls:
            name = i.ele('cs.-crtearnick').text
            c_type = i.ele('').text
            c_time = i.ele('').text
            content = i.ele('sdc-prtcrdadesc').text

            # 拼接单条评论
            temp_comments.append(f"{name}{c_type}{c_time}{content}")

        # 将该 SKU 的所有评论合并
        comments_data = "\n".join(temp_comments) if temp_comments else ""

    except Exception as e:
        print(f"{sku_url}{e}")
        comments_data = ""

    # --- 关键步骤：实时写入一行 ---
    with open(output_file, '', encoding='', newline='') as f:
        writer = csv.writer(f)
        # 将原始行数据 + 新抓取的评论列 组合成新的一行写入
        writer.writerow(row + [comments_data])

    # 适当随机等待，保护 IP
    dp.wait(0, 0)

print(f"任{output_file}")

