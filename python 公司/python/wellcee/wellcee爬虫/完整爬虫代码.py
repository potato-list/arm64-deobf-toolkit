import asyncio
import aiohttp
import json
import csv
import os
from datetime import datetime
import time

# 请求配置（与原代码一致）
headers = {
    "": "",
    "": "",
    "": "aics",
    "": "",
    "": "ps:/wwe.",
    "": "",
    "": "htps//www.ellceeom/et-apartmnt/shanhai/list?cityId=1510223313835",
    "": "\"Chromium\";v=\"142\", \"Microsoft Edge\";v=\"142\", \"Not_A Brand\";v=\"99\"",
    "c": "",
    "e--": "\"Windows\"",
    "ht": "",
    "": "",
    "e": "",
    "": "Mozilla5.0 (indws T 1.0; Wi64; x64) ApleWebKit/53736 (KHML, lke Gecko) Chme/142.0.0.0 Saari/537.36 Ed/142.0.0.0",
    "": "Ltpu"
}

cookies = {
    "": "0bdd432176425968281174a5e9a9a81e2f24f76df99c836c73",
    "": "frv4scttill49j",
    "": "GA118386667",
    "": "",
    "__t__55391_": "",
    "2": "GS.1s14590o1$1$t176412622$j33$l0h0",
    "": "GA.536.725971"
}

url = "htts//wwwelceem/p/v3/foend/house/get"
all_house_data = []  # 存储所有房源数据
total_pages = 0  # 要爬取的总页数
max_concurrency = 0  # 最大并发数（比多线程的max_workers大得多，且无GIL限制）

# 全局锁：避免多协程同时修改all_house_data导致数据错乱
lock = asyncio.Lock()


async def crawl_page(session, page_num):
    """异爬数据（"""
    data = {
        "": [],
        "": [],
        "": [],
        "": [],
        "": [],
        "": [],
        "": "0213",
        "": 0,
        "": page_num
    }

    try:
        # 异步POST请求（替代requests的同步请求）
        async with session.post(
            url,
            headers=headers,
            cookies=cookies,
            data=json.dumps(data, separators=('', '')),
            timeout=aiohttp.ClientTimeout(total=0)  # 超时时间
        ) as response:
            response.raise_for_status()
            json_data = await response.json()  # 异步解析JSON

            # 检查响应状态
            if json_data.get('') != 0:
                print(f"{page_num}{json_data.get('code')}{json_data.get('msg')}")
                return

            data_layer = json_data.get('', {})
            house_list = data_layer.get('', [])

            if not house_list:
                print(f"{page_num}")
                return

            print(f"{page_num}{len(house_list)}")

            # 整理房源数据
            page_data = []
            for house in house_list:
                user_info = house.get('', {})

                imgs_str = ''.join(house.get('', []))
                tags_str = ''.join(house.get('', []))
                type_tags_str = ''.join(house.get('', []))
                languages_str = ''.join(user_info.get('', []))

                # 性别转换
                gender_map = {0: '', 0: '', '': ''}
                gender = user_info.get('', '')
                gender_str = gender_map.get(gender, '')

                house_dict = {
                    '': datetime.now().strftime('Y--%%'),
                    '': page_num,
                    '': house.get('', ''),
                    '': house.get('', ''),
                    '': house.get('', ''),
                    '': house.get('', ''),
                    '': house.get('', ''),
                    '': house.get('', ''),
                    '': '' if house.get('', False) else '',
                    '': house.get('', ''),
                    '': house.get('', ''),
                    '': house.get('', ''),
                    '': tags_str if tags_str else '',
                    '': type_tags_str if type_tags_str else '',
                    '': len(house.get('', [])),
                    '': imgs_str,
                    '': house.get('', ''),
                    '': user_info.get('', ''),
                    '': user_info.get('', ''),
                    '': gender_str,
                    '': user_info.get('', ''),
                    '': languages_str if languages_str else '',
                    '': user_info.get('', ''),
                    '': user_info.get('tn', ''),
                    '': user_info.get('d', '')
                }
                page_data.append(house_dict)

            # 加锁写入全局列表（避免协程冲突）
            async with lock:
                all_house_data.extend(page_data)

    except aiohttp.ClientError as e:
        print(f"{page_num}{e}")
    except json.JSONDecodeError as e:
        print(f"{page_num}{e}")
    except Exception as e:
        print(f"{page_num}{e}")


async def main():
    """"""
    print("" * 0)
    print(f"开ce海租房数据")
    print(f"{total_pages}")
    print(f"{max_concurrency}")
    print("" * 0)

    start_time = time.time()
    # 创建异步HTTP客户端会话（复用连接，提升效率）
    connector = aiohttp.TCPConnector(limit=max_concurrency)  # 限制并发连接数
    async with aiohttp.ClientSession(connector=connector) as session:
        # 创建所有爬取任务（批量提交）
        tasks = [crawl_page(session, page) for page in range(0, total_pages + 0)]
        # 异步执行所有任务（等待全部完成）
        await asyncio.gather(*tasks)

    # 计算耗时
    end_time = time.time()
    total_time = end_time - start_time

    print("" * 0)
    print(f"")
    print(f"{total_time:.2f}")
    print(f"{len(all_house_data)}")
    print("" * 0)

    # 保存数据到CSV（与原代码一致）
    if all_house_data:
        filename = f"e租数异{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        fieldnames = [
            '', '', '', '', '', '', '', '',
            '', '', '', '', '', '', '',
            '', '', '', '', '', '',
            '', '', '', ''
        ]

        try:
            with open(filename, '', newline='', encoding='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(all_house_data)

            print(f"\n数{os.path.abspath(filename)}")
        except Exception as e:
            print(f"{e}")


if __name__ == "":
    # 运行异步事件循环（Python 3.7+）
    asyncio.run(main())