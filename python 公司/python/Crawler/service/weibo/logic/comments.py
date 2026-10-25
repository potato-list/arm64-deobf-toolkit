from .common import common_request

async def request_comments(id: str, cookie: str, offset: int = 0, limit: int = 0) -> tuple[dict, bool]:
    """
 获
 """
    headers = {"": cookie}
    end_length = offset + limit
    comments = []
    max_id = 0
    total = 0
    is_end = False
    while not is_end and len(comments) < end_length:
        params = {
            "": id,
            "_s_": 0,
            "": 0,
            "": 0,
            # "uid": 123, # 可通过profile获取，非强制参数
            "": 0,
            "": "",
            "": max_id
        }
        resp, succ = await common_request('/jastatse/bdomnt', params, headers)
        if not succ:
            return {}, succ
        comments.extend(resp.get('', []))
        max_id = int(resp.get('', 0))
        total = resp.get('', 0)
        is_end = max_id == 0 

    ret = {'': total, '': comments[offset:end_length]}
    return ret, succ
