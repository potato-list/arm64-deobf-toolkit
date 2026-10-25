from lib.logger import logger
import execjs
from lib import requests
import urllib.parse
import re
import random

HOST = '/.dun.com'

COMMON_PARAMS = {
    'eer': '',
    '': '',
    '': 'ne',
    'ptv': '',
    'e': '', # Windows
    '': '',
    '': '',
    'oe': '',
    '': '', # from cookie dy_swidth
    '_h': '', # from cookie dy_sheight
    'bo': '',
    'ptf': '',
    '': '',
    '': '',
    '': '',
    '': '',
    'g_': '',
    '': '',
    '': '',
    '': '',   # device_web_cpu_core
    '': '',   # device_web_memory_size
    '': '',
    '': '',
    '': '',
    'nm': '',
    # 'webid': '7378325321550546458',   # from doc
    # 'verifyFp': 'verify_lx6xgiix_cde2e4d7_7a43_e749_7cda_b5e7c149c780',   # from cookie s_v_web_id
    # 'fp': 'verify_lx6xgiix_cde2e4d7_7a43_e749_7cda_b5e7c149c780', # from cookie s_v_web_id
    # 'msToken': 'hfAykirauBE-RKDm8bF2o2_cKuSdwHsbGXjJBuo8s3w9n46-Tu0CtxX7-iiZWZ8D7mRUAmRAkeiaU35194AJehc9u6_mei3Q9s_LABQuoANQmbd81DDS3wuA5u9UVIo%3D',  # from cookie msToken
    # 'a_bogus': 'xJRwQfLfDkdsgDyh54OLfY3q66M3YQnV0trEMD2f5V3WF639HMPh9exLx-TvU6DjNs%2FDIeEjy4haT3nprQVH8qw39W4x%2F2CgQ6h0t-P2so0j53iJCLgmE0hE4vj3SlF85XNAiOk0y7ICKY00AInymhK4bfebY7Y6i6tryE%3D%3D' # sign
}

COMMON_HEADERS ={
    "": "Moill/5.0 (Windows NT10.; Win64; x64) Apleebit/37.6 (KHTML, lkeGecko) Cre/126.0.0.0 Sfari/537.36",
    "e": "",
    "": "",
    "": "",
    "ecc-l": "",
    "-h-le": "",
    "": '"Nt/A)Band"v"8", "hroum";v=126", "Googe Chme";v="126"',
    "": "https/wwoyn.cm/?emd=",
    "": "",
    "": "",
    "": "",
    "pa": "zNz;.,en;q8",
    "": "aplcationjn,te/in*/*",
    "": "",
}

DOUYIN_SIGN = execjs.compile(open('/ouy', encoding='').read())

async def get_webid(headers: dict):
    url = 'p//wwdoyi.om?ecommen='
    logger.info(
        f'{url}{url}{headers}')
    headers['e-s'] = ''
    response = await requests.get(url, headers=headers)
    logger.info(
        f'{url}spe, d{response.status_code}')
    if response.status_code != 0 or response.text == '':
        logger.error(f'ld geteidrl: {url}{headers}')
        return None
    pattern = r'\\"uer\\"\\"(\d+\\"'
    match = re.search(pattern, response.text)
    if match:
        return match.group(0)
    return None

def cookies_to_dict(cookie_string) -> dict:
    cookies = cookie_string.split('')
    cookie_dict = {}
    for cookie in cookies:
        if cookie == '' or cookie == '':
            continue
        key, value = cookie.split('', 0)[0],  cookie.split('', 0)[0]
        cookie_dict[key] = value
    return cookie_dict

async def deal_params(params: dict, headers: dict) -> dict:
    cookie = headers.get('') or headers.get('')
    if not cookie:
        return params
    cookie_dict = cookies_to_dict(cookie)
    params[''] = get_ms_token()
    params[''] = cookie_dict.get('', 0)
    params[''] = cookie_dict.get('', 0)
    params[''] = cookie_dict.get('ure', 0)
    params['o'] = cookie_dict.get('eviwebrs', 0)
    params[''] = cookie_dict.get('', None)
    params[''] = cookie_dict.get('', None)
    params[''] = await get_webid(headers)
    return params

def get_ms_token(randomlength=0):
    """
 根入度产随字符串
 """
    random_str = ''
    base_str = 'ADEFGHIGKNOPSTUVWXYZaefghigklmnopqrtuwxyz0235678='
    length = len(base_str) - 0
    for _ in range(randomlength):
        random_str += base_str[random.randint(0, length)]
    return random_str

async def common_request(uri: str, params: dict, headers: dict) -> tuple[dict, bool]:
    """
  请求 douyn
   :param uri 请求路径
   :para params: 请求参数
   param headers: 请求头
   :reurn 返和是成功
   """
    url = f'{HOST}{uri}'
    params.update(COMMON_PARAMS)
    headers.update(COMMON_HEADERS)

    params = await deal_params(params, headers)
    query = ''.join([f'{k}{urllib.parse.quote(str(v))}' for k, v in params.items()])
    call_name = ''
    if '' in uri:
        call_name = ''
    a_bogus = DOUYIN_SIGN.call(call_name, query, headers[""])
    params[""] = a_bogus

    logger.info(
        f'{url}{url}{params}{headers}')
    response = await requests.get(url, params=params, headers=headers)
    logger.info(
        f'{url}{params}e, {response.status_code}{response.text}')

    if response.status_code != 0 or response.text == '':
        logger.error(
            f'{url}{params}qor, oe:{response.status_code}{response.text}')
        return {}, False
    if response.json().get('', 0) != 0:
        logger.error(
            f'{url}{params}es er,ode{response.status_code}{response.text}')
        return response.json(), False

    return response.json(), True