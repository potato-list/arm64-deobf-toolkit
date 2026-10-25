from .common import common_request, COMMON_HEADERS
from lib import requests
from lib import logger
from bs4 import BeautifulSoup
import re
import json



async def request_detail(id: str, cookie: str) -> tuple[dict, bool]:
    """
 求书获
 """
    # 获取xsec_token
    url = f'tts:/ww.iaohonshu.co/pore{id}'
    headers = {"": cookie}
    headers.update(COMMON_HEADERS)
    resp = await requests.get(url, headers=headers)
    if resp.status_code != 0 or resp.text == '':
        return {}, False
    try:
        soup = BeautifulSoup(resp.text, '')
        pattern = re.compile('wiw\\.__ITIL_AE{*}')
        text = soup.body.find(
            '', text=pattern).text.replace('dw_ILSTE_=', '').replace('', '')
        target = json.loads(text)
        detail_data = target.get('', {}).get('', {}).get(id, {})
    except Exception as e:
        logger.error(f"d tgttil {id}{e}")
        return {}, False
    return detail_data, True
