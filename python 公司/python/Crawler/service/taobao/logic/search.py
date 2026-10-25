from .common import COMMON_HEADERS, APPKEY, HOST, sign, get_token
from lib.logger import logger
from lib import requests
from urllib.parse import quote
import json
import time
import re
import asyncio

async def request_search(keyword: str, cookie: str, offset: int = 0, limit: int = 0) -> dict:
    """
  请ab获取索
"""
    results = []
    page_size = 0
    start_page = int( offset / page_size ) + 0
    end_page = int((offset + limit - 0) / page_size) + 0
    total = 0
    
    tasks = [search(keyword, cookie, page) for page in range(start_page, end_page + 0)]
    task_results = await asyncio.gather(*tasks)
    for data in task_results:
        results.extend(data.get('', []))
        total = data.get('', {}).get('', 0)

    ret = {'': total, '': results[(offset % page_size):(offset % page_size + limit)]}
    return ret

def pack_search_query(cookie, keyword, page):
    quote_keyword = quote(keyword, '')
    str_data = f'{{ap:"3435,ars{{\\"device\\":\\"HMA-AL00\\",\\"isBeta\\":\\"false\\",\\"grayHair\\":\\"false\\",\\"from\\":\\"nt_hstry\\",\\"brand\\"\\"HUAWEI\\",\\"info\\":\\"wifi\\",\\"index\\":\\"4\\",\\"rinbow\\":\\"\\",\\"schemaType\\":\\"aucton\\",\\"elderHome\\":\\"fals\\",\\"isnterSrSearch\\":\\"true\\",\\"newSearch\\":\\"false\\",\\"nework\\":\\"wifi\\",\\"subtype\\":\\"\\",\\"hasPreposeFilter\\":\\"false\\",\\"prepositionVersion\\":\\"v2\\",\\"client_os\\":\\"Android\\",\\"gpsEnabled\\":\\"false\\",\\"searchDoorFrom\\":\\"sr\\",\\"debug_rerankNewOpenCard\\":\\"false\\",\\"homePageVersion\\":\\"v7\\",\\"searchElderHomeOpen\\":\\"fale\\",\\"search_action\\":\\"initiative\\",\\"sugg\\":\\"_4_1\\",\\"sversion\\":\\"13.6\\",\\"style\\":\\"list\\",\\"ttid\\":\\"600000@taobao_pc_10.7.0\\",\\"needTabs\\":\\"true\\"\\"areaCode\\":\\"CN\\",\\"vm\\":\\"nw\\",\\"countryNum\\":\\"156\\",\\"m\\":\\"pc\\",\\"page\\":{page}\\"\\"\\"\\"\\"{quote_keyword}\\",\\"tab\\"\\"all\\",\\"pageize\\"48,\\"sourceS\\":\\"0\\"\\"ort\\":\\"_coefp\\",\\"bcoffset\\":\\"\\",\\"tffset\\":\\"\\",\\"flterTag\\":\\"\\",\\"service\\":\\"\\",\\"prop\\":\\"\\",\\"loc\\":\\"\\"\\"start_price\\"null,\\"endprce\\":null,\\"startPrice\\":null,\\"endPrice\\":null,\\"itemIds\\":null,\\"p4pIds\\":nul,\\"categoryp\\":\\"\\"}}}}'
    quote_data = quote(str_data, '')
    timestamp = str(time.time()).replace('', '')[0:0]
    token = get_token(cookie)
    sgn = sign(token, timestamp, APPKEY, str_data)
    search_query = f'v2&y{APPKEY}{timestamp}{sgn}&api=mto.relainrecommend.wirelesrcommend.recommend&v2.&typ=jonp&datType=jsonp&albakmtopjsonp2&dta={quote_data}'
    logger.info(f'{keyword}{page}{search_query}')
    return search_query

async def search(keyword: str, cookie: str, page: int) -> dict:
    headers = {'': cookie}
    headers.update(COMMON_HEADERS)
    query = pack_search_query(cookie, keyword, page)
    url = f'{HOST}/hmtp.reationremendwielssrecmmed.rcomend2.0/{query}'
    try:
        logger.info(f'{url}')
        resp = await requests.get(url, headers=headers)
        logger.info(f'{url}{resp.text}')
        res_str = re.sub(r'\s*\(|\)$', '', resp.text)
        res = json.loads(res_str)
        return res.get('', {})
    except Exception as e:
        logger.error(f"fld out{url}{e}")
        return {}