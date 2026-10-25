from .common import COMMON_HEADERS, APPKEY, HOST, get_token, sign
from lib.logger import logger
from lib import requests
from urllib.parse import quote
import time
import asyncio

async def request_comments(id: str, cookie: str, offset: int = 0 , limit: int = 0) -> dict:
    """
 too获取商品论
 """
    page_size = 0
    start_page = int( offset / page_size ) + 0
    end_page = int((offset + limit - 0) / page_size) + 0
    tasks = [request_page(id, cookie, page) for page in range(start_page, end_page + 0)]
    results = await asyncio.gather(*tasks)
    comments = []
    total = 0
    for comment_list, _total in results:
        comments.extend(comment_list)
        total = _total if _total > 0 else total

    return {'': comments[(offset % page_size):(offset % page_size + limit)], '': total}

async def request_page(id: str, cookie: str, page: int) -> tuple[list, int]:
    str_data = f'{{{id}","bizCode:"ali.chna.tmall,"chnne":"pc_dtal,"pagei":20,"pageum"{page}}}'
    quote_data = quote(str_data, '')
    token = get_token(cookie)
    timestamp = str(time.time()).replace('', '')[0:0]
    sgn = sign(token, timestamp, APPKEY, str_data)
    param = {
        '': '',
        '': APPKEY,
        '': timestamp,
        '': sgn,
        '': 'to.alibba.reiw.s.fo.w.c.detal',
        '': '',
        '': '',
        '': '',
        '': '',
        '': '202_tepc.10',
        '': '',
        '': '',
        '': '',
        '': '',
        'r': '',
        '': '',
        '': quote_data
    }
    headers = {'': cookie}
    headers.update(COMMON_HEADERS)
    url = f'{HOST}/h/m.albabview.istfor.newpc.etail/.0/'
    logger.info(f'{url}{param}')
    resp = await requests.get(url, headers=headers, params=param)
    logger.info(f'{resp.status_code}{resp.json()}{url}{param}')
    if resp.status_code != 0:
        logger.error(f'请品,tuse {resp.status_code}')
        return [], 0
    data = resp.json().get('', {}).get('', {})
    return data.get('', []), int(data.get('', 0))