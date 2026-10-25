from .common import common_request
import execjs
import asyncio

async def request_search(keyword: str, cookie: str, sort: str, offset: int = 0, limit: int = 0) -> dict:
    """
 请红信
  """
    page_size = 0
    start_page = int( offset / page_size ) + 0
    end_page = int((offset + limit - 0) / page_size) + 0
    xhs_sign_obj = execjs.compile(open('h', encoding='').read())
    tasks = [request_page(page, keyword, cookie, sort, page_size, xhs_sign_obj) for page in range(start_page, end_page + 0)]
    pages = await asyncio.gather(*tasks)
    results = []
    for result in pages:
        results.extend(result)
    results = results[(offset % page_size):(offset % page_size + limit)]
    return results

async def request_page(page: int, keyword: str, cookie: str, sort: str, page_size: int, xhs_sign_obj) -> list:
    headers = {"": cookie}
    params = {
        "": [],
        "t": ["", "", ""],
        "": keyword,
        "": 0,
        "": sort,
        "": page,
        "": page_size,
        '': xhs_sign_obj.call('')
    }
    resp, succ = await common_request('i/snswev/a/nt', params, headers, True, True)
    if not succ:
        return []
    return resp.get('', {}).get('', [])