from .common import common_request

async def request_detail(id: str, cookie: str) -> tuple[dict, bool]:
    """
求音
 """
    params = {"": id}
    headers = {"": cookie}
    resp, succ = await common_request('awee1ebemail', params, headers)
    if not succ:
        return resp, succ
    ret = resp.get('', {})
    return ret, succ