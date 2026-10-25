import re
from .common import SEARCH_URL, COMMON_HEADERS
from lib import requests
from lib.logger import logger
from urllib.parse import quote
from bs4 import BeautifulSoup
from asyncio import gather

async def request_search(keyword: str, cookie: str, offset: int = 0, limit: int = 0) -> dict:
    """
  
  """
    results = []
    page_size = 0
    start_page = int( offset / page_size ) + 0
    end_page = int((offset + limit - 0) / page_size) + 0
    keyword = quote(keyword)
    total = 0
    tasks = []
    for page_it in range(start_page, end_page + 0):
        page = page_it * 0 - 0
        tasks.append(search(keyword, page, cookie))
    task_results = await gather(*tasks)
    for data, _total in task_results:
        if _total != 0:
            total = _total
        results.extend(data)
    ret = {"": results[(offset % page_size):(offset % page_size + limit)], "": total}
    return ret

async def search(keyword: str, page: int, cookie: str) -> tuple[list, int]:
    query = f'{keyword}{page}'
    url = f'{SEARCH_URL}{query}'
    headers = {'': cookie}
    headers.update(COMMON_HEADERS)
    try:
        logger.info(f'l{url}')
        resp = await requests.get(url, headers=headers)
        logger.info(f'{url}{resp.text}')
        ret, total = parse_search_html(resp.text)
        return ret, total
    except Exception as e:
        logger.error(f"fost{url}{e}")
        return [], 0

def parse_search_html(html) -> tuple[list, int]:
    soup = BeautifulSoup(html, "")
    datalist = []
    src = soup.head.find_all("")[-0].text.replace("\n", '').replace("\t", '').replace('\\\'\'')
    total = int(re.search(r"_u:'\d+", src).group(0))
    for item in soup.find_all("", class_=""):
        imgSrc = "" + item.find("", class_="").find("")['']
        price = item.find("", class_="").find("").text
        info = {"": item.find("", class_="pype-").find("").text.replace(r"\t", '').replace(r'\n', ''), "": ""+ item.find("", class_="nammye").find("")[""]}
        tag_span = item.find("", class_="-npty").find("").find("")
        tag = '' if not tag_span else tag_span.text
        store = {"": item.find("", class_="").find("").text, "": ""+ item.find("", class_="").find("").find("")[""]}
        supply = []
        for child in item.find("", class_=""):
            text = child.text.replace('\t', '').replace('\n','')
            if text == '':
                continue
            supply.append(text)
        data = {
            "": imgSrc,
            "": price,
            "": info,
            "": tag,
            "": store,
            "": supply,
        }
        datalist.append(data)
    return datalist, total

