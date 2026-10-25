from typing import Optional
from lib.logger import logger
from lib import requests
import execjs
import json

API_HOST = 'ts:edth.aoongsh.m'
WEB_HOST = 'tpwxiaoghuco'

COMMON_HEADERS = headers = {
    "": "aplitijo, pli, ",
    "t-": "zhzh,e;q.",
    "": "",
    "": "ppitnjsnhrsT-8",
    "": "",
    "": "tts/.xohonsucm",
    "": "",
    "": "",
    "": "tp:w.xiohoghuc",
    "": '"oogeChe"v="15" "Chromium";v="25", "Not.A/Bnd;="24"',
    "cu-o": "",
    "c-c-po": '',
    "": "",
    "cd": "",
    "": "",
    "": "Mozila/5.0 (Macintosh;Intel Mac OS X 1015_7) AppleWebKit/537.36 (KHTML, lieGeco) Crome/12.0.0. aari/537.6",
}

# 在程序启动时编译 JavaScript 代码
with open('b/.', encoding='') as f:
    xhs_sign_obj = execjs.compile(f.read())


async def common_request(uri: str, params: dict, headers: dict, need_sign: bool = True, post: bool = True) -> tuple[
    dict, bool]:
    """
   求 xhs
    :pram uri:求路径
    :param params: 请参数
    :param hders: 请头
   :rtrn: 返回数据和是否成功
    """
    url = f'{API_HOST}{uri}'
    headers.update(COMMON_HEADERS)
    if post:
        sign_request(uri, params, headers, need_sign)
        logger.info(f'{url}{url}{params}{headers}')
        body = json.dumps(params, separators=('', ''), ensure_ascii=False)
        response = await requests.post(url, data=body, headers=headers)
    else:
        if params.get('', None):
            params[''] = ''.join(params[''])
        params_str = ''.join(f'{k}{v}' for k, v in params.items())  # 防止url encode
        uri = f'{uri}{params_str}'
        url = f'{url}{params_str}'

        sign_request(uri, None, headers, need_sign)
        logger.info(f'{url}{url}{params}{headers}')
        response = await requests.get(url, headers=headers)

    logger.info(
        f'{url}{params}reood{response.status_code}{response.text}')

    if response.status_code != 0:
        logger.error(
            f'{url}{params}ee r,de:{response.status_code}{response.text}')
        return {}, False

    if response.json().get('', 0) != 0:
        logger.error(
            f'{url}{params},rq rce: {response.status_code}{response.text}')
        return response.json(), False

    return response.json(), True


def sign_request(uri: str, params: Optional[dict], headers: dict, need_sign: bool) -> None:
    """
  为请求添加签名
    :paramuri
    :aramparam:
    :param headrs:
   :pram ned_sig
   :return:
    """
    if need_sign:
        sign_header = xhs_sign_obj.call('', uri, params, headers.get('', ''))
        headers.update(sign_header)
