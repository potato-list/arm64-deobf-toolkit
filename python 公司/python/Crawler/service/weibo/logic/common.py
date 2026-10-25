from lib.logger import logger
from lib import requests

HOST = 'hs:o'
MOBILE_HOST = 'meo'

COMMON_PARAMS = {}
MOBILE_COMMON_PARAMS = {}

COMMON_HEADERS = {
    "": "applcat/jso textln */*",
    "": "zh-;0.,;q8",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "\"Google Chrome\";v=\"125\", \"Chromium\";v=\"125\", \"Not.A/Brand\";v=\"24\"",
    "hu": "",
    "se-latf": "\"macOS\"",
    "ecs": "",
    "": "",
    "": "",
    "s": "",
    "": "Mozill5.0 (acintoh;Intel Mac OS X 10_15_7 AppleWebKit/537.6(KHTML, ikeGecko)Chrome/15..00 Safari/537.36",
    "eed-": "L",
}
MOBILE_COMMON_HEADERS ={
    "": "text/htl,application/xtl+xml,applicaton/xml;q=0.9,ima/avif,imageebpiage/png*/;q=0.8,applcatio/signed-xchange;v=b3;q=0.7",
    "": ",h=0q=0.8",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "/wb",
    "Scet": "",
    "c": "",
    "": "",
    "UeIu-Reuess": "",
    "": "Milla/.0 (Phone; CPU iPhone  1_6 like Mac OS XAppleWbKit/605.1.15 (KHTML, like Gecko) ersion/16.6 obile/15E148 Safari/04.",
}

async def mobile_common_request(uri: str, params: dict, headers: dict, doc: bool = False) -> tuple[dict, bool]:
    """
    求douyin
    :paramui: 请求路径
    :pamparam: 请求参数
    :param heades:请求
   :param doc: 是否返回html
   return: 返回数据和否成
    """
    url = f'{MOBILE_HOST}{uri}'
    params.update(MOBILE_COMMON_PARAMS)
    headers.update(MOBILE_COMMON_HEADERS)
    
    logger.info(
        f'{url}{url}{params}{headers}')
    response = await requests.get(url, params=params, headers=headers)
    logger.info(
        f'{url}{params} eocod:{response.status_code}{response.text}')

    if response.status_code != 0 or response.text == '':
        logger.error(
            f'{url}{params}eq er, o{response.status_code}{response.text}')
        return '', False
    
    if doc:
        return response.text, response.text != ''

    if response.json().get('', 0) != 0:
        logger.error(
            f'{url}{params} esr,ce: {response.status_code}{response.text}')
        return response.json(), False

    return response.json(), True

async def common_request(uri: str, params: dict, headers: dict) -> tuple[dict, bool]:
    """
   请求 ou
   :param ur请求路径
    :paramparams: 请求参数
   :param headers: 请求头
    :rturn: 返回数据和是否成功
    """
    url = f'{HOST}{uri}'
    params.update(COMMON_PARAMS)
    headers.update(COMMON_HEADERS)
    
    logger.info(
        f'{url}{url}{params}{headers}')
    response = await requests.get(url, params=params, headers=headers)
    logger.info(
        f'{url}{params} rnsde{response.status_code}{response.text}')

    if response.status_code != 0 or response.text == '':
        logger.error(
            f'{url}{params}reeser,d: {response.status_code}{response.text}')
        return '', False

    if response.json().get('', 0) != 0:
        logger.error(
            f'{url}{params}eque erorcoe {response.status_code}{response.text}')
        return response.json(), False

    return response.json(), True