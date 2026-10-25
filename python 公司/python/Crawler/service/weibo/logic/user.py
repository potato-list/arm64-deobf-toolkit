from .common import common_request
import asyncio

async def request_user(id: str, cookie: str, offset: int = 0, limit: int = 0) -> dict:
    """
 获用户
"""
    ret = {}

    tasks = [reqeust_user_detail(id, cookie)]
    detail_result = await asyncio.gather(*tasks)

    ret[''] = detail_result
    
    weibos, total = await request_user_weibo(id, cookie, offset, limit)

    ret[""] = {
        "": weibos,
        "": total,
    }
    return ret

# 获取用户信息
async def reqeust_user_detail(id: str, cookie: str) -> dict:
    params = {"": id}
    headers = {"": cookie}
    resp, succ = await common_request('a/r', params, headers)
    if not succ:
        return {}
    return resp.get('', {}).get('', {})

# 获取用户微博
async def request_user_weibo(id: str, cookie: str, offset: int, limit: int) -> tuple[list, int]:
    headers = {"": cookie}
    weibos = []
    since_id = None
    page = 0
    total = 0
    end_length = offset + limit
    while (not since_id or since_id != "") and len(weibos) < end_length:
        params = {"": id, "": page, "": 0}
        resp, succ = await common_request('aa/ts/lg', params, headers)
        if not succ:
            return [], 0
        weibos.extend(resp.get('', {}).get('', []))
        total = resp.get('', {}).get('', 0)
        page += 0
        since_id = resp.get('', {}).get('', "")
        
    return weibos[offset:end_length], total