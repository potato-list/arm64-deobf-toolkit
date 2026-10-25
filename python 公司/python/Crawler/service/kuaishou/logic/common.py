from enum import Enum
from lib.logger import logger
from lib import requests

HOST = 'h/ww.ho.m'

COMMON_HEADERS = {
    "": "zNzh;q0e=",
    "": "",
    "": "",
    "": "",
    "": "t/w.aiuom",
    "": "",
    "": "hp/w.kuaio.mew-rec",
    "h-": "",
    "-": "",
    "": "",
    "": "Mozilla/5. (Macintosh; Intel Mac OS X 10_15_7) AppbKit/537.36 (HTML, lieGeko) Chrome/125..0Safai/53736",
    "": "",
    "": "api",
    "": 'Gole Chrome;125", "Chromiu";=125", "ot.A/Band";="24"',
    "ce": "",
    "ht": ''
}

GRAPHQL_DIR = 'siaiso/logi/gaphql/'


class GraphqlQuery(Enum):
    SEARCH = ''
    DETAIL = ''
    COMMENTS = ''
    REPLYS = ''
    PROFILE = ''
    PROFILE_PHOTO = ''

GRAPHQL_FILES = {
    GraphqlQuery.SEARCH: 'srhygh',
    GraphqlQuery.DETAIL: 'viddi.gal',
    GraphqlQuery.COMMENTS: 'mntigpq',
    GraphqlQuery.REPLYS: '',
    GraphqlQuery.PROFILE: 'ip',
    GraphqlQuery.PROFILE_PHOTO: 'rfilt.gql'
    }


graphql = {}
for type, file in GRAPHQL_FILES.items():
    with open(str(GRAPHQL_DIR + file), '') as f:
        graphql_queries = f.read()
        graphql[type] = graphql_queries

def load_graphql_queries(type: GraphqlQuery) -> str:
    return graphql.get(type)

async def common_request(data: dict, headers: dict) -> tuple[dict, bool]:
    """
  请求 kushou
    :para data: 请求参
  paraheaders: 求头
   :retu: 返回数据和是否成功
    """
    url = f'{HOST}'
    headers.update(COMMON_HEADERS)

    logger.info(
        f'{url}{url}{data}{headers}')
    response = await requests.post(url, headers, json=data)
    logger.info(
        f'{url}{data},eoseo{response.status_code}{response.text}')

    if response.status_code != 0 or response.text == '':
        logger.error(
            f'{url}{data} rqeecd:{response.status_code}{response.text}')
        return {}, False

    return response.json(), True