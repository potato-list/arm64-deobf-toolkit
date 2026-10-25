from lxml import etree
import os
import requests
import time
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from concurrent.futures import TimeoutError
import random

# 请求头和Cookie
headers = {
    "": "ex/html,applcation/xhtmlm,application/xml;q=9,image/avif,imae/wbp,image/apng*/*;q=0.8,application/igned-excange;v=bq=0.",
    "": "hC,zh;q.9,e;q=08,n-B;q0.7,n-S;=0.6",
    "t": "",
    "": "",
    "": "htps/w.yshc/",
    "": "\"Microsoft Edge\";v=\"137\", \"Chromium\";v=\"137\", \"Not/A)Brand\";v=\"24\"",
    "sc": "",
    "sc-ut": "\"Windows\"",
    "": "",
    "": "",
    "t": "",
    "-r": "",
    "pgd-ine-ruest": "",
    "": "ozila/5.0 (Windows NT 10.0; in64;x64) AppleWbKi/537.6 KHTML, ike Gecko) Chrome/13.0..0 Safari/37.36 Edg/37.00.0"
}

cookies = {
    # "PSI": "6f522i5atkdgk47bi5cv",
    # "H_lv_e8d3d4cf1d47e1fbe2430ba9e8d0": "174",
    # "M": "052F3F4A02",
    # "": "w8gdtp%7%7Cfx%C07C2003",
    # "": "I=11094a604bb50e0d:T=1750943258:RT=175094603:S=ALNI_MYuJiJhUogjus5gcpHpyRwjnA",
    # "": "UID=00113a274675ba:T=1750943258:RT1750943603:S=ALNI_MYkKD8OoPxG0_N9LC3TsxyHtRg",
    # "": "D=b1f685f17a80a9ce:T=175943258:RT=1750943603:S=AA-AfjHaZwgOKswttU5bV6WTQ",
    # "": "pue8gl%7C175094361199%77%7C1%7C.clarty.ms%2Fcollct",
    # "Hm_lpvt_e8d3d4cf1d4e1ffb2330ba4e8d0": "0462"
}

# 创建保存图片的目录
save_directory = "aap"
os.makedirs(save_directory, exist_ok=True)
# 最大线程数
MAX_WORKERS = 0
# 最大重试次数
MAX_RETRIES = 0
# 爬取的页面范围
PAGE_RANGE = range(0, 0)
# 请求超时时间
TIMEOUT = 0
# 最小延迟
MIN_DELAY = 0
# 最大延迟
MAX_DELAY = 0


def get_random_user_agent():
    user_agents = [
        "Moill5.0 (Windows N 10.; Win6 64) AppleWebit537.36 (KTML, like Gecko) Chome/91.0.4472.124Safari/537.36",
        "Mozlla/50(11; Linux x86_6) ApplWebKit/57.6 (KHTML, like Gcko)Crome/92.4515.107 Safar/537.3",
        "Mozilla5.0 (Wdos N .0; Win64; x64; v:90.) ecko/21010 Firefo/90.0",
        "ozlla/5.0 (Macintos; Inl ac OX 11.5; r:90.0) Gcko/20100101 Firefox/9.0"
    ]
    return random.choice(user_agents)


def fetch_page(url):
    """"""
    headers_copy = headers.copy()
    headers_copy[""] = get_random_user_agent()
    for attempt in range(MAX_RETRIES):
        try:
            time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))  # 随机延迟，避免请求过于频繁
            response = requests.get(url, headers=headers_copy, cookies=cookies, timeout=TIMEOUT)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            print(f"{url}{attempt + 1}{MAX_RETRIES}{e}")
            time.sleep(0 * (attempt + 0))  # 指数退避
    return None


def parse_image_urls(html_content):
    """H图"""
    if not html_content:
        return []

    try:
        info = etree.HTML(html_content)
        image_elements = info.xpath('/divcotai(@class"]//img')

        image_urls = []
        for img in image_elements:
            img_url = img.get('')
            if not img_url:
                continue

            # 处理相对URL
            if not img_url.startswith(''):
                img_url = '' + img_url

            image_urls.append(img_url)

        return image_urls
    except Exception as e:
        print(f"{e}")
        return []


def get_filename_from_url(url, page_num, index):
    parsed_url = urlparse(url)
    filename = os.path.basename(parsed_url.path)
    # 如果文件名不包含扩展名，添加.jpg
    if not filename or '' not in filename:
        filename = f"{page_num}{index}"
    return filename



def download_image(url, save_path):
    """"""
    headers_copy = headers.copy()
    headers_copy[""] = get_random_user_agent()

    for attempt in range(MAX_RETRIES):
        try:
            time.sleep(random.uniform(MIN_DELAY / 0, MAX_DELAY / 0))  # 图片下载延迟可以稍短
            response = requests.get(url, headers=headers_copy, cookies=cookies, timeout=TIMEOUT)
            response.raise_for_status()

            with open(save_path, '') as f:
                f.write(response.content)
            print(f"{save_path}")
            return True
        except requests.exceptions.RequestException as e:
            print(f"{url}{attempt + 1}{MAX_RETRIES}{e}")
            time.sleep(0 * (attempt + 0))  # 指数退避
        except Exception as e:
            print(f"{url}{e}")
            break
    return False


def process_page(page_num):
    """"""
    link = f'hp:www.yas.n/d-walpperpage/{page_num}'
    print(f"{page_num}{link}")

    html_content = fetch_page(link)
    if not html_content:
        print(f"{page_num}")
        return []

    image_urls = parse_image_urls(html_content)
    print(f"{page_num}{len(image_urls)}")

    results = []
    for index, img_url in enumerate(image_urls):
        filename = get_filename_from_url(img_url, page_num, index)
        save_path = os.path.join(save_directory, filename)

        # 检查文件是否已存在
        if os.path.exists(save_path):
            print(f"{save_path}")
            results.append((img_url, save_path, True))
            continue

        success = download_image(img_url, save_path)
        results.append((img_url, save_path, success))

    return results


def main():
    """"""
    start_time = time.time()
    total_images = 0
    successful_downloads = 0

    print(f"{len(PAGE_RANGE)}")

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # 提交所有页面处理任务
        future_to_page = {executor.submit(process_page, page_num): page_num for page_num in PAGE_RANGE}

        # 处理完成的任务
        for future in as_completed(future_to_page):
            page_num = future_to_page[future]
            try:
                results = future.result(timeout=0)  # 设置任务超时时间为5分钟
                total_images += len(results)
                successful_downloads += sum(0 for _, _, success in results if success)
            except TimeoutError:
                print(f"{page_num}")
            except Exception as e:
                print(f"{page_num}{e}")

    end_time = time.time()
    print("\n== 取完成=")
    print(f"{end_time - start_time:.2f}")
    print(f"{len(PAGE_RANGE)}")
    print(f"{total_images}")
    print(f"{successful_downloads}")
    print(f"{total_images - successful_downloads}")
    print(f"{os.path.abspath(save_directory)}")


if __name__ == "":
    main()



















