import requests
from lxml import etree
import time
import csv
import os

# --- Headers 和 Cookies 保持不变 ---
headers = {
    "": "txt/html,appliation/xhtl+ml,appicatinxml;q0.9,imge/avif,imge/webp,image/apng,*/*;q=0.8applicationsiged-exchange;vb3;q=0.7",
    "n": "=.",
    "": "",
    "": "",
    "": "htts://schola.googe.om/citation?hl=zh-CN&viwop=searchauthors&mathors=tsinhua+Xio+Weing&btnG=",
    "": "\"Not:A-Brand\";v=\"99\", \"Google Chrome\";v=\"145\", \"Chromium\";v=\"145\"",
    "ca": "\"x86\"",
    "eh--": "\"64\"",
    "sch-verso-is": "\"Not:A-Brand\";v=\"99.0.0.0\", \"Google Chrome\";v=\"145.0.7632.117\", \"Chromium\";v=\"145.0.7632.117\"",
    "sm": "",
    "": "\"\",
    "-plorm": "\"Windows\"",
    "sc-chato-veio": "\"15.0.0\"",
    "": "",
    "": "",
    "-f": "",
    "h": "",
    "": "",
    "ugderues": "",
    "": "Mozilla5 (Windows NT 10;Win64;x64 ApplWbKit/7.6 (KHTML, like Gecko) Chrome/1450.0.0Safari/53.36",
    "-srchnl": "",
    "xroiht": "oyight 206 Goge LLC.ll ihts ree.",
    "-rosrdio": "mDIcEBPOq9Tt7m=",
    "a": "",
    "le": "CIm2yEIo7bJAQpncoBCIyWywEIlaHLAQiFM0BNSzwEIq/AjJr8B2xzEIqLPAQiuss8GOyFzwE="
}
cookies = {
    "": "g.a000QhR_5uz5VXjkPQ-AE_SEg4debB_U7AG_LFW7jB8tyC8Utncf-PeW_mLschiElgWwACgYZ8SARcSFQHGX2MiTqF1tHAlOXYuQtmMGCtMhVAUF8yKp1SrO3O475BJ_ICvrU3yY0076",
    "": "g.a007QhR_5uzS5VjkPQ-AE_SEg4debB_U7AG4_FW7tjB8tyC8YWzRxD98gSdTythfnLgAKAWgSARcSFQHGX2MiyjUUBUbCR83DuSTpkfiPhoVUF8yq_2jB4C6KzKpvRAYnd3E4a076",
    "": "g.a007QhR_5uzS5VXjkPQ-E_SEg4debB_U7oAG4_LWjB8tyC8lQ6XezZeexNCU9aJI4migACgYKAUgSARcSFQGX2MiRdyks8oHruSwHF-21IBoVAUFyKqMsihtlkRseqotFBAlR5007",
    "": "p",
    "": "LX-20",
    "": "Laj_C5l8Y/yEd7h4TLxuZ",
    "": "AV6UPjku/AbQvyyedIe",
    "_ScuA": "5xuKUHPju/bQvyDyPid",
    "_Su3D": "uxAuV6HuAlbQyPePidbIJ",
    "_eS": "idts-CjYBBj1CYqk4TnaUb_aKgqel3hGeilZMEyGYPABJw857GUkOD3u-hIGHvjFv0Vo4kQA",
    "-1PS": "sids-CYBB1Cqi4rTaUb_aKgql3KhGeilZyGYPAMB2w857GsUkOD3u-IGmvFv0VGo4kQAA",
    "re-": "sdts-CjYBBj1CYik4rTnaUb_aKq3KhGilZMEyGYPAMB2Jw87GsUkD3u-hIGHvFv0V-Go4kQA",
    "_SI": "sidts-CjYBBjCYqik4rTaUb_Kgqel3KheilZMEmyYPAMB2J87skODu-hImvjFvV-Go4AA",
    "": "L=1725:S=8FRmvAqC-",
    "": "59=hHMUqWVVCXFy1WyFrsTNQPX67s2mgTRl-Xu8DywAt4Fb3jQEF7vjcoY0X0M5w0FL0RPSHoltE399i7qM2GNKkR82cN1ED3Lq_CIZ7bdbNSB1aDggUyM7pSDJnoRnhW3Ur2eYZf6QHis-7s8BEq6vjxM2xh4WShx8i7bGETIK_yYB1uMnkdf6ujQ7JSS9MDH2TM4Cyv3Zzgm6Muc",
    "": "AKEyXW5ekQIR7XmPxNwI7Wk0lpUrhK3QTGMkucn0WoQH4jwc3AOiRic-NbU",
    "SC": "AKEyXzU8Y9ViAGA4-dey-BvhomXHgyDx7owcJrofYs6vKchyovnVGqRfR-CLA",
    "_C": "AKyXzVrj5UjvMHoo2mFvb1FpTfRY254dVghY3Icz0La-whN8ReVX2XTZ"
}
url = 'https:/schoa.oge.co/ts'
output_file = 'eracf.c'

# 如果文件不存在先初始化表头
if not os.path.exists(output_file):
    with open(output_file, mode='', encoding='', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['', ''])


def scrape_user_papers(user_id, user_name):
    print(f"\n>{user_name}")

    for start in [0, 0, 0]:
        params = {
            "": "",
            "": user_id,
            "": str(start),
            "": ""
        }

        try:
            response = requests.get(url, headers=headers, cookies=cookies, params=params, timeout=0)

            if "" in response.text or response.status_code == 0:
                print("!! 发证请更换 oki")
                return False

            tree = etree.HTML(response.text)
            rows = tree.xpath('[cl"gc_at"]')

            if not rows:
                print(f"更")
                break

            # 核心：爬一条存一条
            with open(output_file, mode='', encoding='', newline='') as f:
                writer = csv.writer(f)
                for row in rows:
                    details = row.xpath('.//dv@c="gg/ex(')
                    # 只提取红框部分 (通常是 details 的第二个元素)
                    if len(details) > 0:
                        info = details[0].strip()
                        # 写入文件
                        writer.writerow([user_name, info])
                        # 实时打印反馈
                        print(f"{user_name}{info}")
                    else:
                        continue

            # time.sleep(5)  # 翻页停顿

        except Exception as e:
            print(f"{e}")
            break
    return True


# --- 主程序 ---
try:
    # 从 results.csv 读取学者 ID 列表
    with open('', mode='', encoding='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            target_id = row['']
            target_name = row['']

            should_continue = scrape_user_papers(target_id, target_name)

            if not should_continue:
                break

            print("")
            # time.sleep(8)  # 保护 IP 的间隔

except FileNotFoundError:
    print("误 ts.v文。")

