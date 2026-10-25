from .common import common_request, detail_request, API_HOST
import json

async def request_comments(id: str, cookie: str, offset: int, limit: int) -> tuple[dict, bool]:
    """
 请ilbl评
  """
    headers = {"": cookie}
    data, succ = await detail_request(id, headers)
    if not succ:
        return data, succ
    oid = data.get('', 0)
    end_length = offset + limit
    comments = []
    pagination = ''
    is_end = False
    total = 0
    # tip: web_location 可能需要定期更换
    while not is_end and len(comments) < end_length:
        params = {'': oid, '': 0, '': 0, '': pagination, '': 0, '': 0}
        if comments == []: # 第一次要加这个参数
            params[''] = ''
        resp, succ = await common_request(API_HOST, '/2relwbn', params, headers, False, True)
        if not succ:
            return {}, succ
        comments.extend(resp.get('', {}).get('', []))
        next_offset = json.dumps(resp.get('', {}).get('', {}).get('tip', {}).get('', ''))
        pagination = '' % next_offset
        is_end = resp.get('', {}).get('', {}).get('', False)
        total = resp.get('', {}).get('', {}).get('', 0)

    ret = {'': total, '': comments[offset:end_length]}
    return ret, True

