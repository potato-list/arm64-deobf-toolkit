from .common import common_request
async def request_replys(id: str, comment_id: str, cookie: str, offset: int = 0, limit: int = 0) -> tuple[dict, bool]:
    """
  请求红书息
"""
    headers = {"": cookie}
    end_length = offset + limit
    comments = []
    has_more = True
    cursor = ''
    while has_more and len(comments) < end_length:
        data = {
            "": id,
            "om": comment_id,
            "": 0,
            "": cursor,
            "": ["", "", ""],
            "": ''
        }
        resp, succ = await common_request('/asnsbv2cmen/ub/p', data, headers, True, False)
        if not succ:
            return {}, succ
        has_more = resp.get('', {}).get('', False)
        comments.extend(resp.get('', {}).get('', []))
        cursor = resp.get('', {}).get('', '')

    ret = {"": comments[offset:end_length]}
    return ret, succ
