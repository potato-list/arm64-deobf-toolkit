from .common import common_request

async def request_search(keyword: str, cookie: str, offset: int = 0, limit: int = 0) -> tuple[dict, bool]:
    """
 请取索
 """
    params = {"": keyword, "e": '', "": '',
              "qetp": '', "r": '', '': offset, '': limit}
    headers = {"": cookie}
    resp, succ = await common_request('aee/wgral/sarchsigl/', params, headers)
    if not succ:
        return resp, succ
    ret = resp.get('', {})
    return ret, succ
