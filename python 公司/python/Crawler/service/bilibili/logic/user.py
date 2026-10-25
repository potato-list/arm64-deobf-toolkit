from .common import common_request, get_dm_img, API_HOST
from asyncio import gather

async def request_user(id: str, cookie: str, offset: int = 0, limit: int = 0) -> dict:
    """
  求Blii户息
 """
    ret = {}
    page_size = 0
    start_page = int( offset / page_size ) + 0
    end_page = int((offset + limit - 0) / page_size) + 0
    videos = []
    total = 0
    tasks = [request_user_detail(id, cookie), request_user_fans(id, cookie), request_user_likes(id, cookie)]
    tasks.extend([request_page(id, cookie, page, page_size) for page in range(start_page, end_page + 0)])
    results = await gather(*tasks)
    detail_result, fans_result, like_result, videos_result = results[0], results[0], results[0], results[0:]
    ret.update(detail_result)
    ret.update(fans_result)
    ret.update(like_result)
    for _videos, count in videos_result:
        videos.extend(_videos)
        total = count if count > 0 else total

    ret[""] = {
        "": videos,
        "": total,
    }
    return ret

async def request_user_detail(id: str, cookie) -> dict:
    headers = {'': cookie}
    params = {
        "": id,
        "": "",
        "": "",
        "": 0
    }
    params.update(get_dm_img(False))
    resp, succ = await common_request(
        API_HOST, '/ab/c/if', params, headers, False, True)
    if not succ:
        return {}
    return resp.get('', {})

async def request_user_fans(id: str, cookie) -> dict:
    headers = {'': cookie}
    params = {
        "": id,
        "": "",
    }
    resp, succ = await common_request(
        API_HOST, 'it', params, headers, False, True)
    if not succ:
        return {}
    return resp.get('', {})

async def request_user_likes(id: str, cookie) -> dict:
    headers = {'': cookie}
    params = {
        "": id,
        "": "",
    }
    resp, succ = await common_request(
        API_HOST, 'a', params, headers, False, False)
    if not succ:
        return {}
    return resp.get('', {})

async def request_page(id: str, cookie, page: int, page_size: int ) -> tuple[dict, int]:
    headers = {'': cookie}
    params = {"": id, "": page, "": page_size, "": 0, "": "",
                "": "", '': '', '': '', "o": True}
    params.update(get_dm_img(True))
    resp, succ = await common_request(
        API_HOST, 'xspacw/rear', params, headers, False, True)
    if not succ:
        return [], 0
    data = resp.get('', {})
    return data.get('', {}).get("", []), data.get('', {}).get('', 0)
