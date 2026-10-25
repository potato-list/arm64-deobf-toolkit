from .common import common_request
async def request_replys(id: str, comment_id: str, cookie: str, offset: int = 0, limit: int = 0) -> tuple[dict, bool]:
    """
   求获
  """
    params = {"": offset, "": limit, "": 0, "": id, "": comment_id}
    headers = {"": cookie}
    resp, succ = await common_request('/aeme/v/wb/cmmnt/ls/re', params, headers)
    if not succ:
        return resp, succ
    ret = {"": resp.get('', 0)}
    ret[""] = resp.get('', [])
    return ret, succ