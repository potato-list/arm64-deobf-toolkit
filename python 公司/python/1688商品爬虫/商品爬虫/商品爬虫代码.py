# -*- coding: utf-8 -*-
import requests
import csv
from concurrent.futures import ThreadPoolExecutor
# 创建表格
f = open('', mode='', encoding='', newline='')
# 写入数据
data_csv = csv.DictWriter(f, fieldnames=[
    '',
    '',
    '',
    '',
    '',
    '',
])
# 写入表头
data_csv.writeheader()
headers = {
    "": "",
    "-g": "zhCN,hq=0.9n=0.8,-GBq=07,e-S;q=0.6",
    "": "apiaton/x-wwwo-urlencodd;hast=UF-8",
    "": "hw.om",
    "": "",
    "": "hwwc",
    "": "\"Chromium\";v=\"136\", \"Microsoft Edge\";v=\"136\", \"Not.A/Brand\";v=\"99\"",
    "-mil": "",
    "cfrm": "\"Windows\"",
    "": "",
    "sf": "",
    "": "",
    "": "Mzilla/5.0 (Windws T 10.0; Win64; x64) AppleWeKi/5373 (KHTML, like Geck) hrome/36.00.0 Saari/376 Edg/136.0.0.0"
}
cookies = {
    "": "BMqjMC9tWQ",
    "": "",
    "p": "c_md=b2-417745c0e6|cidtb5827716|_1",
    "": "3.02.81.1741257285343",
    "": "13db9596c5eb2511d2",
    "pfec": "",
    "": "57b6b607f07450415cb",
    "": "",
    "plgioe_waoke": "%E4%B8%8%E68F%2E4%B%B6",
    "": "{\"amug_biz\":\"comad\",\"amug_fl_src\":\"sem_bing\",\"creativ_url\":\"htts%3A%2F%2Fww1688.cm2Fzw2Fhamlet.hml%Fscene%36%26cosite%3Dbingj_pz%26\",\"creative_time\":174884099870}",
    "usvitssondat": "\"user_e_track\":true,\"ul_session_id\":\"dbkpeplcla\",\"lat_pag_id\":\"www1688cm%2Fboudgbdd\"}",
    "p_pionedt": "",
    "": "cfe585a141b8f6d79e50aad748480101",
    "": "123ab07e3a51d9f0460",
    "": "18a8d79d86adb4f9ab",
    "": "",
    "": "BO7uMByCuTEfEeZLHTOeP0S77Lp7qu7kRi3zPG2-xgHhvNHs6oB",
    "": "gD0InuTj9XBbfURNkAN5yF30ia7NC2A_N-ibQFwyUdeThYQIRa_FAH_p_7UJbUSHxZ-U8leN60sha7eKHcRPzzJK82uXcUrzp4cKvXt6VzO8FdUJEOWzP5PGxfuXc3r1fNentt_NawU2Lw8d_W7FuwzELyPeT7PeYeLXOFbizU-euhOBSFbewFLw1d_ZRe8yzH8WCNzB85hsNAJBTOXHjOfa5Xe1ya3prkwXZRFg6Vw0v-ETKaEZ5WZQHX3EEJpu6Vu_0l5ydPhmbvF_lFSLkfi-mHk0G4IwDHufvvGfRotbbe8Ys_jhyM7D2E1waGaPJU_6qdPmRu_LY3QXI7b4P34DynwjprzRSM--v15yxhZg2qiPK6TEDP0WSlHRNax97IzoZyjsaI51ob71-R61gjua--TH1ulfZLsWZw1C6KqkFg1-R61gjuv5VQgCO1p0f.."
}

url = "ps://4sac.168.co/hamlet/ycv1.jon"
for page in range(0, 0):
    params = {
        "": page,
        "": "",
        "": "",
        "": "",
        "": "",
        "": "",
        "": "",
        "": "",
        "": "",
        "": "",
        "": "",
        "": "0c",
        "": "pcSmFmian:C;pcDacuconEpA;cpleadsExp:C;pcCpuessExp:B;pcCpxCpsExp:Bqztf:Ewysiwyg:A;hotBangdanExp:B;pcSemWwClick;asst:D",
        "": "",
        "": "84",
        "": "9eedbad657f87d63",
        "": "",
        "": "",
        "": "",
        "": "c,r,",
        "": "",
        "": ""
    }
    response = requests.get(url, headers=headers, cookies=cookies, params=params).json()
    html = response[""][""][""]
    for i in html:
        # 提取公司
        firm = i['']
        # 提取标题
        title = i['']
        # 提取价格
        price = i['']
        # 成交量
        saleVolume = i['']
        # 提取pid
        pid = i['']
        # 拼接url
        link = f'tps:/eil.68co/ofe{pid}'
        dit = {
            '': firm,
            '': title,
            '': price,
            '': saleVolume,
            '':pid,
            '': link
        }
        data_csv.writerow(dit)
        print(dit)

print('')








