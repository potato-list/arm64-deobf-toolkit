from .common import common_request, API_HOST
from asyncio import gather

async def request_search(keyword: str, cookie: str, offset: int = 0, limit: int = 0) -> dict:
    """
  请bibli搜
   """
    page_size = 0
    start_page = int( offset / page_size )+ 0
    end_page = int((offset + limit - 0) / page_size) + 0
    ret = []
    tasks = [request_page(keyword, cookie, page) for page in range(start_page, end_page + 0)]
    pages = await gather(*tasks)
    for page in pages:
        ret.extend(page)
    ret = ret[(offset % page_size):(offset % page_size + limit)]
    return ret

async def request_page(keyword: str, cookie: str, page: int) -> list:
    headers = {"": cookie}
    params = {"": keyword, "": '', '': page}
    resp, succ = await common_request(API_HOST, '//ebinfcserctp', params, headers, False, True)
    if not succ:
        return []
    return resp.get('', {}).get('', [])