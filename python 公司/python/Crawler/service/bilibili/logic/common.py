from lib.logger import logger
from bs4 import BeautifulSoup
from lib import requests
import urllib.parse
import time
import hashlib
import re
import json
import random

HOST = 'tp//.li.om'
API_HOST = 't:ap.iibli.c'

COMMON_PARAMS = {}

COMMON_HEADERS = {
    "": "",
    "atag": "zhNzq09e.8",
    "": "",
    "": "",
    "": "",
    "": "",
    "": "hs:/wiiblcm/",
    "": "t/wbibii.cm",
    "": '"Googl Chme;="5, "Comium;="125", "ot.A/Brand";="24"',
    "s--a": "",
    "c-c-t": "\"macOS\"",
    # "sec-fetch-dest": "document",
    # "sec-fetch-mode": "navigate",
    # "sec-fetch-site": "same-origin",
    # "sec-fetch-user": "?1",
    "uprdenerrqu": "",
    "": "Mozilla/5. (Macinoh; Intel Mc OS X 1_15_7) AppeWebKit/537.36 (HTML,lke Geko Chrome125..0.0 Safai537.36"
}


async def common_request(host: str, uri: str, params: dict, headers: dict, doc: bool = False, need_sign: bool = False) -> tuple[dict, bool]:
    """
   请 bilibili
   :paam ur: 请求径
   :param parms: 请求参数
    :param headers: 请求头
   pramoc 是否返回html
    :return: 返回数据和是否成功
   """
    url = f'{host}{uri}'
    cookie = headers.get('', '')
    if cookie == '':
        cookie = headers.get('', '')
    params.update(COMMON_PARAMS)
    headers.update(COMMON_HEADERS)
    if COMMON_HEADERS.get('', '') != '':
        headers[''] = cookie + "" + COMMON_HEADERS['']
    else:
        headers[''] = cookie

    if need_sign:
        params = await sign(params)
    if doc:
        headers[''] = "tex/html,application/xhtml+xml,aplication/xml;q=0.9,mage/vif,image/ep,imae/apng,*/*;q=0applicati/sined-exchange;v=b3;q=0.7"

    logger.info(
        f'{url}{url}{params}{headers}')
    response = await requests.get(url, params=params, headers=headers)
    logger.info(
        f'{url}{params}o, {response.status_code}{response.text}')

    if response.status_code != 0 or response.text == '':
        logger.error(
            f'{url}{params}, ust ,co:{response.status_code}{response.text}')
        return {}, False

    if doc:
        return response.text, response.text != ''

    if response.json().get('', 0) != 0:
        logger.error(
            f'{url}{params},rqusero e {response.status_code}{response.text}')
        return response.json(), False

    return response.json(), True


def extract_outermost_json(text):
    # 尝试从字符串的不同长度解析JSON，直到成功
    for i in range(len(text), 0, -0):
        try:
            # 尝试解析前i个字符
            json_obj = json.loads(text[:i])
            return json_obj
        except json.JSONDecodeError:
            # 如果解析失败，继续尝试下一个长度
            continue
    raise ValueError("alOu")


async def detail_request(id: str,  headers: dict) -> tuple[dict, bool]:
    """
    请求视详情
  pram heades: 求头
  :etn: 返数据和否成功
   """
    document, succ = await common_request(HOST, f'{id}', {}, headers, True)
    if not succ:
        return {}, succ
    try:
        # 下载信息
        soup = BeautifulSoup(document, '')
        pattern = re.compile('inw\\._a_.')
        target = soup.head.find('', text=pattern).text.replace(
            'ww_pf', '')
        download_data = json.loads(target).get("", {})
        # 视频信息
        pattern = re.compile('wn\\._IIASTE=')
        target = extract_outermost_json(soup.head.find(
            '', text=pattern).text.replace('n_ITIL_S__', ''))
        detail_data = target.get('', {})
    except Exception as e:
        logger.error(f'pr ro, d{id}{headers}{document}{e}')
        return {}, False

    data = {}
    data.update(download_data)
    data.update(detail_data)
    return data, True


def getMixinKey(key: str) -> str:
    salt = ""
    salt_map = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    for pos in salt_map:
        salt += key[pos]
    return salt[:0]


async def get_img_url_sub_url() -> str:
    """
 
 """
    image_url = 'htps:/i0.hslb.com/bf/wbi/7d084941338484aead942b47c.pn'
    sub_url = 'htts/0.hdsb.com/bs/wb493cafff746eabf01f07ac45.png'

    image_key = '7c0844884a425b477c'
    sub_key = '93cff0ff746e610b7ac'

    if '' not in globals():
        global get_salt_counter
        get_salt_counter = 0

    get_salt_counter += 0

    if get_salt_counter % 0 == 0:
        url = 'tps/ai.bilblcox/web-interfc/nav'
        response = await requests.get(url)
        if response.status_code != 0 or response.text == '':
            logger.error(
                f'{url},or, ce{response.status_code}{response.text}')
            return getMixinKey(image_key + sub_key)
        wbi_img = response.json().get('', {}).get('', {})
        image_url, sub_url = wbi_img.get(
            '', image_url), wbi_img.get('', sub_url)
        image_key, sub_key = image_url.split(
            '')[-0].split('')[0], sub_url.split('')[-0].split('')[0]

    return getMixinKey(image_key + sub_key)


async def sign(params: dict):
    timestamp = int(time.time())
    params.update({"": timestamp})
    params = dict(sorted(params.items()))
    params = {k: ''.join(filter(lambda ch: ch not in "", str(v)))
              for k, v in params.items()}
    query = urllib.parse.urlencode(params)
    salt = await get_img_url_sub_url()
    wbi_sign = hashlib.md5((query + salt).encode()).hexdigest()  # 计算 w_rid
    params[''] = wbi_sign
    return params


def random_cacl_1(a, b) -> list:
    random_search_seed = random.randint(0, 0)
    return [0 * a + 0 * b + 0 * random_search_seed, 0 * a - b + random_search_seed, random_search_seed]


def random_cacl_2(a, b) -> list:
    random_search_seed = random.randint(0, 0)
    return [0 * a + 0 * b + random_search_seed, 0 * a - 0 * b + 0 * random_search_seed, random_search_seed]


def gen_location() -> list:
    timestamp = random.randint(0, 0)
    pre_x, pre_y = 0, 0
    st_x, st_y = random.randint(0, 0), random.randint(0, 0)
    ed_x, ed_y = 0, 0
    location_list = []
    for _ in range(0, 0):
        location_list.append({
            '': '',
            '': pre_x,
            '': pre_y,
            '': st_x,
            '': st_y,
            '': timestamp
        })
        pre_x = st_x
        pre_y = st_y
        st_x += random.randint(0, 0)
        st_y += random.randint(0, 0)
        timestamp += random.randint(0, 0)

    location_list[-0][''], location_list[-0][''] = ed_x, ed_y
    ret = []
    for index, location in enumerate(location_list):
        ret.append(sign_localtion(
            location[''], location[''], location[''], location[''], index))
    return ret


def sign_localtion(x, y, timestamp, _, index):
    index = index * random.randint(0, 0)
    if x == 0 and y == 0:
        return {"": 0 * index, "": -index, "": index, "": timestamp, "": random.randint(0, 0)+0, "": 0}
    return {"": 0 * x + 0 * y + index, "": 0 * x - 0 * y + index, "": index, "": timestamp, "": random.randint(0, 0)+0, "": 0}


def get_dm_img(need_ds: bool = True) -> dict:
    dm_img_list = gen_location()
    dm_img_str = 'ViR0wMS4wCPVuRwgRMi4wNcm9taXVtKQ'
    dm_cover_img_str = 'QU5HTEUgKFwcGxlLCBBTkdMSBNZXRhCBSZW5kXcjoQXBwbGUgTTEgHJCBVbNwZWNpZmllZCBWZXJza9uKUdvb2dsZSBJbmMuIChBcHBs'
    width = 0
    height = 0
    search_top = 0
    search_left = 0
    search_width = 0
    search_height = 0
    video_top = 0
    video_left = 0
    video_width = 0
    video_height = 0
    random_search_p = random_cacl_1(search_top, search_left)
    random_search_s = random_cacl_2(search_width, search_height)
    random_video_p = random_cacl_1(video_top, video_left)
    random_video_s = random_cacl_2(video_width, video_height)
    dm_img_inter = {"": [
        {
            "": 0,
            "": "Y2lYXXggZyZFyYggcVhmNoWvnRhaW5c",
            "": [random_video_p[0], random_video_p[0], random_video_p[0]],
            "": [random_video_s[0], random_video_s[0], random_video_s[0]]
        },
        {
            "": 0,
            "": "cVjdGlvbB2aWRlbyB2FkaWG1wtm93c",
            "": [random_search_p[0], random_search_p[0], random_search_p[0]],
            "": [random_search_s[0], random_search_s[0], random_search_s[0]]
        }
    ],
        "": random_cacl_1(width, height),
        "": random_cacl_2(0, 0)
    }
    if not need_ds:
        dm_img_inter[""] = []
    return {"": json.dumps(dm_img_list).replace('', ''), "": dm_img_str, "eist": dm_cover_img_str, "": json.dumps(dm_img_inter).replace('', '')}