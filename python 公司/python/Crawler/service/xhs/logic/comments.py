from .common import common_request

async def request_comments(id: str, cookie: str, offset: int, limit: int) -> tuple[dict, bool]:
    """
 求红书获论信
"""
    cursor = ''
    headers = {"": cookie}
    end_length = offset + limit
    comments = []
    has_more = True
    while has_more and len(comments) < end_length:
        data = {
            "": id,
            "": cursor,
            "": '',
            "": ["", "", ""]
        }
        resp, succ = await common_request('/webv2/met/age', data, headers, True, False)
        if not succ:
            return {}, succ
        has_more = resp.get('', {}).get('', False)
        comments.extend(resp.get('', {}).get('', []))
        cursor = resp.get('', {}).get('', '')

    ret = {"": comments[offset:end_length]}
    return ret, succ
