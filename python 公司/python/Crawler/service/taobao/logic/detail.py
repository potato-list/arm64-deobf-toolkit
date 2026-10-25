from .common import COMMON_HEADERS, APPKEY, HOST, get_token, sign
from lib.logger import logger
from lib import requests
from urllib.parse import quote
import time

async def request_detail(id: str, cookie: str) -> dict:
    """
  ao获取商情
  """
    str_data = f'{{{id},deail".3.2","xPrms""{{\\"\\"\\"{id}\\",\\"itm_type\\":\\"ad\\",\\"ali_refid\\":\\"a3_431358_007:15572659:H15572659_0_117708139:c0a3730368049201836ac0218cb19dd\\",\\"ali_trackid\\":\\"296_c0a3730368049201836ac06218b19dd\\",\\"spm\\":\\"a21bo.jianhua/a.20186.d5\\",\\"scm\\":\\"1007.40986.397407.0\\",\\"queryParams\\":\\"ali_rfid=a3_431358_107%3A15572659%3AH%3A155726590_11770813889%3Ac0a3730368049201836ac06218cb19dd&ali_trackid=296_c0a373036804920836ac06218cb19dd&id={id}&itemtype=ad&scm=1007.4096.97407.0sp21bo.jianhua%2Fa.201876.d5\\",\\"domai\\":\\"htts://iemoba.com\\",\\"pathname\\":\\"/item.htm\\"}}}}'
    quote_data = quote(str_data, '')
    token = get_token(cookie)
    timestamp = str(time.time()).replace('', '')[0:0]
    sgn = sign(token, timestamp, APPKEY, str_data)
    param = {
        '': '',
        '': APPKEY,
        '': timestamp,
        '': sgn,
        '': 'mttaobapcdeta.dgt',
        '': '',
        '': '',
        '': '',
        '': '',
        '': '222aoo_c_.17.',
        '': '',
        '': '',
        '': '',
        '': '',
        '': '',
        '': '',
        '': quote_data
    }
    headers = {'': cookie}
    headers.update(COMMON_HEADERS)
    url = f'{HOST}/5/mo.abao.pcdtil.aagt/1.0/'
    logger.info(f'{url}{param}')
    resp = await requests.get(url, headers=headers, params=param)
    logger.info(f'情{resp.status_code}{resp.json()}{url}{param}')
    if resp.status_code != 0:
        logger.error(f'请详情, satce:{resp.status_code}')
        return {}
    return resp.json().get('')