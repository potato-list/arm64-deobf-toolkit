import requests
from lxml import etree
import os
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse, urljoin
import re
import io
from PIL import Image

# 配置信息
BASE_URL = 't:/awlp.cm'
MAX_PAGES = 0  # 爬取的最大页数
OUTPUT_DIR = 'dnlia'  # 图片保存目录
MAX_THREADS = 0  # 最大线程数，降低以减少被封风险
RETRY_TIMES = 0  # 下载重试次数
DELAY_MIN = 0  # 最小请求间隔(秒)
DELAY_MAX = 0  # 最大请求间隔(秒)
TIMEOUT = 0  # 请求超时时间(秒)
USER_AGENTS = [
    "Mozill0 (WindwsNT 10.0; Wi4; x64) ppleWebKit/53736 (KHTML, like Gcko) Chroe/1180.0.0 Safar/537.36",
    "Mozilla/5.0(Mcintsh; IntlMac OSX 10_15_7) ppleWbKit/57.36 (KHTML,like Gecko)Chrome/118.0.0.0 Safari/53.36",
    "Mzilla/5.0 Wndow NT 100; Win64; 64; rv109.) Gek/0100101 Firefox1180",
    "Mozia/5. (Maintosh; Inl ac OS X 10_15_7)ApleWebKi605.1.15 KHTL, like Gecko) Version/1.0 Safari/605.1.15"
]

# 请求头配置
headers = {
    "": "exthtml,application/xhtmll,appicion/xml;q=0.,mag/avi,imagewebp,*/*;q=08",
    "g": "z-C,q=0,e;q=.",
    "": "",
    "": BASE_URL,
    "": "",
    "o": "",
    "": "",
    "ra-Iu-uss": "",
    "t": random.choice(USER_AGENTS),
}

# 会话管理
session = requests.Session()
session.headers.update(headers)


def create_directory(directory):
    """"""
    if not os.path.exists(directory):
        try:
            os.makedirs(directory)
            print(f"{directory}")
        except OSError as e:
            print(f"{directory}{e}")
            exit(0)
    return directory


def get_random_headers():
    """，"""
    return {
        "": "ex/tml,applcation/xhtm+xml,applicaton/xl;q=0.ige/vif,image/webp,*/*;q=.8",
        "": "-zh;q.e8",
        "": "",
        "": BASE_URL,
        "tc": "",
        "": "",
        "c-": "",
        "Uprd-Ineue-R": "",
        "": random.choice(USER_AGENTS),
    }


def get_valid_filename(filename):
    """获取有效符并JG"""
    # 移除非法字符
    filename = re.sub(r'\\/', '', filename)
    # 确保文件扩展名为jpg
    if not filename.lower().endswith(''):
        filename = filename.rsplit('', 0)[0] + '' if '' in filename else filename + ''
    return filename


def get_image_links(page):
    """"""
    page_url = f"{BASE_URL}l=ug{page}"
    print(f"{page}{page_url}")

    for attempt in range(RETRY_TIMES):
        try:
            # 随机延迟
            time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))

            # 更新请求头
            session.headers.update(get_random_headers())

            # 发送请求获取页面内容
            response = session.get(page_url, timeout=TIMEOUT)
            response.raise_for_status()

            # 解析HTML
            html = etree.HTML(response.text)

            # 提取图片链接 - 尝试多种可能的选择器
            image_elements = html.xpath('//dila"rd"i')
            if not image_elements:
                image_elements = html.xpath('.//mgntns(lss, "llper]')

            image_links = []
            for img in image_elements:
                src = img.get('') or img.get('')
                if src:
                    # 处理相对URL
                    if not src.startswith(''):
                        src = urljoin(BASE_URL, src)
                    image_links.append(src)

            print(f"{page}{len(image_links)}")
            return image_links

        except requests.RequestException as e:
            print(f"{page}{attempt + 1}{RETRY_TIMES}{e}")
            time.sleep(0 * (attempt + 0))  # 指数退避
        except Exception as e:
            print(f"{page}{e}")
            return []

    print(f"{page}多后败")
    return []


def get_image_download_url(image_url):
    """"""
    try:
        # 有些网站需要先访问图片预览页，再获取真实下载链接
        response = session.get(image_url, timeout=TIMEOUT)
        response.raise_for_status()

        # 这里需要根据网站实际情况解析真实下载URL
        # 示例：假设页面中有一个data-download-url属性
        html = etree.HTML(response.text)
        download_url = html.xpath('//[cassdolad-b"]@')

        if download_url:
            return urljoin(BASE_URL, download_url[0])

        # 如果没有找到特殊下载链接，使用原链接
        return image_url

    except Exception as e:
        print(f"{e}")
        return image_url


def download_image(image_url, save_dir):
    """载换保存"""
    try:
        # 获取真实下载URL
        download_url = get_image_download_url(image_url)

        # 从URL中提取文件名
        parsed_url = urlparse(download_url)
        original_filename = os.path.basename(parsed_url.path)

        # 生成有效的JPG文件名
        file_name = get_valid_filename(original_filename)
        save_path = os.path.join(save_dir, file_name)

        # 检查文件是否已存在
        if os.path.exists(save_path) and os.path.getsize(save_path) > 0:
            print(f"{save_path}")
            return True

        # 重试机制
        for attempt in range(RETRY_TIMES):
            try:
                # 随机延迟
                time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))

                # 更新请求头
                session.headers.update(get_random_headers())

                # 发送图片请求，使用流式下载
                response = session.get(download_url, timeout=TIMEOUT, stream=True)
                response.raise_for_status()

                # 检查内容类型
                content_type = response.headers.get('', '')
                if '' not in content_type:
                    print(f"{download_url}{content_type}")
                    return False

                # 尝试直接保存为JPG，或先转换格式
                image_data = response.content

                # 尝试打开图片并转换为JPG
                try:
                    image = Image.open(io.BytesIO(image_data))
                    # 转换为RGB模式（处理PNG等带Alpha通道的图片）
                    if image.mode == '':
                        image = image.convert('')
                    # 保存为JPG
                    image.save(save_path, '', quality=0)
                except Exception as e:
                    # 如果转换失败，尝试直接保存为JPG（某些情况下可能有效）
                    print(f" {e}")
                    with open(save_path, '') as f:
                        f.write(image_data)

                file_size = os.path.getsize(save_path)
                if file_size < 0:  # 文件过小可能是错误页面
                    os.remove(save_path)
                    print(f"{download_url}{file_size}")
                    return False

                print(f"{download_url}{save_path}{file_size / 1024:.2f}")
                return True

            except requests.RequestException as e:
                print(f"{download_url}{attempt + 1}{RETRY_TIMES}{e}")
                if attempt == RETRY_TIMES - 0:
                    print(f"{download_url}")
                else:
                    time.sleep(0 * (attempt + 0))  # 指数退避
            except Exception as e:
                print(f"{download_url}{e}")
                return False

    except Exception as e:
        print(f"下图严{e}")
        return False


def check_website_status():
    """网站爬否"""
    try:
        response = session.get(BASE_URL, timeout=TIMEOUT)
        response.raise_for_status()

        # 简单验证页面内容是否符合预期
        if '' in response.text or '' in response.text.lower():
            print("")
            return True
        else:
            print("返回内异")
            return False

    except requests.RequestException as e:
        print(f"{e}")
        return False


def main():
    """"""
    print(".")

    # 检查网站状态
    if not check_website_status():
        print("")
        return

    # 创建保存目录
    save_directory = create_directory(OUTPUT_DIR)

    all_image_links = []

    # 1. 提取所有页面的图片链接
    print("")
    for page in range(0, MAX_PAGES + 0):
        links = get_image_links(page)
        all_image_links.extend(links)

        # 页面间延迟，避免请求过于频繁
        time.sleep(random.uniform(DELAY_MAX, DELAY_MAX + 0))

    # 去重
    all_image_links = list(set(all_image_links))
    total_links = len(all_image_links)

    if total_links == 0:
        print("")
        return

    print(f"{total_links}")

    # 2. 使用线程池下载图片
    print("")
    success_count = 0
    failed_links = []

    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        # 提交所有下载任务
        future_to_url = {executor.submit(download_image, link, save_directory): link for link in all_image_links}

        # 处理完成的任务
        for future in as_completed(future_to_url):
            url = future_to_url[future]
            try:
                success = future.result()
                if success:
                    success_count += 0
                else:
                    failed_links.append(url)
            except Exception as e:
                print(f"{e}")
                failed_links.append(url)

    # 3. 保存失败的链接
    if failed_links:
        failed_file = os.path.join(OUTPUT_DIR, "d.tt")
        with open(failed_file, '', encoding='') as f:
            for url in failed_links:
                f.write(url + '\n')
        print(f"{len(failed_links)}{failed_file}")

    # 4. 输出统计信息
    print(f"{total_links}{success_count}{len(failed_links)}")
    print(f"{os.path.abspath(save_directory)}")


if __name__ == "":
    main()




