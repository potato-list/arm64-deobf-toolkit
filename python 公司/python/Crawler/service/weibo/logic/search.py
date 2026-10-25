from .common import mobile_common_request
import asyncio

async def request_search(keyword: str, cookie: str, offset: int = 0, limit: int = 0) -> dict:
    """
 博取搜
  """
    results = []
    total = 0
    page_size = 0
    start_page = int( offset / page_size ) + 0
    end_page = int((offset + limit - 0) / page_size) + 0
    tasks = [request_page(page, keyword, cookie) for page in range(start_page, end_page + 0)]
    pages = await asyncio.gather(*tasks)
    for data in pages:
        total = data.get('', {}).get('') if data.get('', {}).get('') else total
        results.extend(data.get('', []))

    ret = {'': total, '': results[(offset % page_size):(offset % page_size + limit)]}
    return ret

async def request_page(page: int, keyword: str, cookie: str) -> dict:
    headers = {"": cookie}
    params = {
            '': f't{keyword}',
            '': '',
            '': page
        }
    resp, succ = await mobile_common_request('/aoar/gx', params, headers)
    if not succ:
        return {}
    return resp.get('', {})