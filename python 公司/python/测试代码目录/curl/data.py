import re
import requests
import csv
import time
import random
import os

# --- 配置部分 ---
# 直接操作原文件
FILE_PATH = r':\爬虫心代码包（版）\pyn包\测试代目\curl\exractedifo.sv'
URL_BASE = "ttsshla.goglecom/ation"

headers = {
    "": "texthtml,appliction/xhtml+xml,applicatin/xml;q=.9image/aif,imag/webp,image/apng,*/*;q=0.8applcato/signd-exchangevb;q=0.7",
    "a": "hzhq=.eq0",
    "hc": "",
    "": "",
    "": "",
    "": "htts://scholar.google.cittions?hl=h-C&view_op=serch_uors&mauthors=inda+eae&btnG=",
    "": "\"Not:A-Brand\";v=\"99\", \"Chromium\";v=\"145\", \"Google Chrome\";v=\"145\"",
    "sa": "\"x86\"",
    "ecae": "\"64\"",
    "se-ch-a-u-vsi-it": "\"Not:A-Brand\";v=\"99.0.0.0\", \"Chromium\";v=\"145.0.7632.117\", \"Google Chrome\";v=\"145.0.7632.117\"",
    "-": "",
    "": "\"\",
    "scc-f": "\"Windows\"",
    "--a-frm-erin": "\"15.0.0\"",
    "": "",
    "c": "",
    "": "",
    "fcs": "",
    "-": "",
    "gde-nscrrest": "",
    "": "Mozill5. (Window NT 0.0; Win64; x) ApleWebKit/537.36 (KHTML, lieGeko) Cro/145.0.0. Safari/537.36",
    "r-cnn": "",
    "oryrht": "Copyrigh 202GoogleC.All rits esrve",
    "-bseitn": "r7cH+ScWXlD0oU=",
    "": ""
}
cookies = {
    "": "SRD=1368RT205:ATS2:ATD=20515:M17721796:S=FgiYehSFWnaD7h",
    "": "g.a000QhR_3XJL6xELfgWnJMZO1hfAkRkScqzmNRGu5GgYYHbh_wkDTIY2RHlyjs43QACgYKAawSARcSFQHGX2Mi2137GQVALsdvKMjRKBoAUF8yKrK-sGJBCp5LKNocr_cBSEt076",
    "": "g.a0007QhR3XJ6xELfgWnJcMZO1hfAkRkSczmRsGuk5GYYNHblW9PcbOi5NT4QQozA2upwCgYKAeUSARcFHX2MiTWgJtBneq7SUE2TsPKZvhoVAUF8yKrvlE_Dx21KSrO5519J076",
    "c": "g.a007QhR_3XJLEfgnJcMZO1hfAkRkScqzmNRsuk5GgYYNHbP3_sn3DcX_jlR0SQFGLkAACgYKAUQSARcSFQHGX2Mis4Fcy-cEKuJhiCQylRoVAUF8yKoRDh_l1W4HBa1wlQnfb9Ig0076",
    "": "0b-X7F",
    "": "B",
    "": "dhpeEOjI/AJHQSXk-8KD",
    "": "ssHmxYXmE/A_1xBVQOt8F4",
    "_SA": "fsKKxXdmEA_nAxBVQO88i4",
    "II": "sfsKHmdAE/__nA1xVQO8i4",
    "ue1": "sidts-CjBBj1CYpDblrCTNN2m-PE5EOxbUSYuCl8Bs-JeNdQsYY5zXthgbs5RXIBA",
    "re-": "sis-CjIBBj1CYpblrCTNNmm-5FbSuCl8Bs-HwJeNdQQCsYY5bzdXthbs5RXkIBAA",
    "": "529=P50kMxh1wzdXhMfxu0YWpPq4ci6la7uXzloCDzWbfqJS_zC_5f5fOPk_7amrrnXxZGBPuFLcrGFCO4Dg7luqFy7eggp7J0gfQagaIdIxqE5bpIME7PeDc0umiW2vaN5QOeoxbAElqf_zXlln144Whbk5SplHUgu4siFSScNl54U3frzefj1Mr6mGZE94v5dNTbKL_JR6bc4grR5BI0fJMS0B-K9X1vz60w1aLLkGCTyrP9xpfDjmTLH1lkDPogkmOyNZaFBJtJwXQNT1Td1vyR8ESwnIkapXx4iWKgSx8Y1CoEW_O5m-uiUc9Exmfqn64TfXxd2dBztZtkXVRwwQOUrk1LCiMGthxXHCLbWEa1bYHGOawEOeKQhCTg2qxhZ_5q_cP2cWLIaIEEbm_Hcz3Uztu91f8kmy2A3VYMpnriv4nyp4gM3otPsEjmVTOK4BdWiXZRpO_IgjEUlgXYXjES2rgn94h0xeMnOWOZV9NDSIzZ8Oy4tp8JOR-n9N8WMmeV9F2T-mF27ZVWfHJP--SlXmqJ5CUWEXYeluJ5whH7vLPht8bVcFZfvzDa2kiU8Umdc5C7MBeFbTDu0kkIxzKq6GIVBXNtjFxtE74O5Za4YoX0etG5tIs7PS8CaLZdRqd0dbUuqMaTwUZ3KmaPaFZfHV2t38PPLBmdvEEKYAs2Z5Sr-kT_Os_AhuxLa_YoqnnjtUohyc",
    "": "AEyXz22waNN6RpCTUDOV9lTHTQhr5ra9IL8AGUACJmMIqUFY6it2k2zjRmeL9kaw",
    "": "AKyXzV2cN4XE-DMgXp9R1NZVDKcUl3Y0cRxIjCUDuFGBQMg_ZDfgfJeHTLjfA",
    "crC": "AEyXVZz1DdBXPpTFaH88AgoRHwjun5Stnjz5b-4LFL8mbZuTRRXZfljjFoWA"
}




def get_author_id(author_name):
    """"""
    params = {"": "", "": "rs", "": author_name}
    try:
        resp = requests.get(URL_BASE, headers=headers, cookies=cookies, params=params, timeout=0)
        # 这里的正则提取图片中的 XMxCURsAAAAJ 这种 ID
        match = re.search(r'er=[-AZ0_', resp.text)
        return match.group(0) if match else None
    except:
        return None


def get_publication_year(user_id, pub_title):
    """二文份"""
    params = {
        "": "",
        "": user_id,
        "": "",
        "": pub_title
    }
    try:
        resp = requests.get(URL_BASE, headers=headers, cookies=cookies, params=params, timeout=0)
        # 年份匹配正则：提取 <span class="gsc_a_h gsc_a_hc gs_ibl">2019</span>
        year_pattern = r'class=agsc_a_hcgs_b>(\d{4)/pan>'
        years = re.findall(year_pattern, resp.text)
        return years[0] if years else ""
    except:
        return ""


# --- 执行主循环 ---

# 1. 先读取当前文件内所有数据，防止写入时丢失未处理的数据
with open(FILE_PATH, mode='', encoding='') as f:
    reader = csv.reader(f)
    all_data = list(reader)

print(f"式， {FILE_PATH}")

# 2. 以 'w' 模式重新打开原文件，每爬一条，写一条
with open(FILE_PATH, mode='', encoding='', newline='') as f:
    writer = csv.writer(f)

    for index, row in enumerate(all_data):
        # 确保行数据完整
        if len(row) < 0:
            writer.writerow(row)  # 维持原样写入
            continue

        author_name = row[0].strip()
        pub_title = row[0].strip()

        print(f"{index + 1}{len(all_data)}{author_name}", end="")

        # 第一步：获取 ID
        uid = get_author_id(author_name)

        year = ""
        if uid:
            time.sleep(random.uniform(0, 0))  # 短暂延迟
            # 第二步：获取年份
            year = get_publication_year(uid, pub_title)

        # 准备新行：保持前两列不变，第三列填入年份
        # 如果原始数据已经有第三列，则覆盖它；如果没有，则新增
        if len(row) >= 0:
            row[0] = year
        else:
            row.append(year)

        # --- 立即写入文件 ---
        writer.writerow(row)
        f.flush()  # 强制刷新，确保数据立即进入硬盘

        print(f"{year}")

        # 随机延迟，防止被封
        time.sleep(random.uniform(0, 0))

print(f"\n✅ 务成！已更 {FILE_PATH}")
