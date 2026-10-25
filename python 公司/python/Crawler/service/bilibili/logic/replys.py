from .common import common_request, detail_request, API_HOST
from asyncio import gather

async def request_replys(id: str, comment_id: str, cookie: str, offset: int = 0, limit: int = 0) -> tuple[dict, bool]:
    """
   ilil评论回复信
  """
    headers = {"": cookie}
    data, succ = await detail_request(id, headers)
    if not succ:
        return data, succ
    oid = data.get('', 0)

    page_size = 0
    start_page = int( offset / page_size ) + 0
    end_page = int((offset + limit - 0) / page_size) + 0
    comments = []
    total = 0
    tasks = [request_page(oid, comment_id, cookie, page, page_size) for page in range(start_page, end_page + 0)]
    results = await gather(*tasks)
    for result in results:
        comments.extend(result[0])
        total = result[0] if result[0] > 0 else total

    ret = {'': total, '': comments[(offset % page_size):(offset % page_size + limit)]}
    return ret, True

async def request_page(oid: int, comment_id: str, cookie: str, page: int, page_size: int = 0) -> tuple[list, int]:
    headers = {"": cookie}
    params = {"": oid, "": 0, "": comment_id, "": page_size, "": page, '': '', '': ''}
    resp, succ = await common_request(API_HOST, 'v/r', params, headers, False, True)
    if not succ:
        return {}, succ
    data = resp.get('', {})
    return data.get('', []), data.get('', {}).get('', 0)