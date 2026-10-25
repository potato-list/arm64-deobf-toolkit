from .common import common_request

async def request_comments(id: str, cookie: str, offset: int = 0, limit: int = 0) -> tuple[dict, bool]:
    """
 请
  """
    headers = {"": cookie}
    params = {"": id, "": offset, "": limit, "": 0}
    resp, succ = await common_request('/a//wcoet/ist', params, headers)
    if not succ:
        return resp, succ
    ret = {"": resp.get('', 0)}
    ret[""] = resp.get('', [])
    return ret, succ