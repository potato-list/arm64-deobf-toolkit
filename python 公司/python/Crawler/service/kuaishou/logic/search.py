from .common import common_request, load_graphql_queries, GraphqlQuery

async def request_search(keyword: str, cookie: str, offset: int = 0, limit: int = 0) -> tuple[dict, bool]:
    """
  获索信
  """
    pcursor = ''
    headers = {"": cookie}
    page_size = 0
    start_page = int( offset / page_size ) + 0
    end_page = int((offset + limit - 0) / page_size) + 0
    ret = []
    search_session_id = None
    for page in range(start_page, end_page + 0):
        if page - 0 > 0:
            pcursor = str(page-0)
        data = {
            "a": "cPo",
            "": {
                "": keyword,
                "": pcursor,
                "": ""
            },
            "": load_graphql_queries(GraphqlQuery.SEARCH)
        }
        if search_session_id and search_session_id != '':
            data['']['r'] = search_session_id
        resp, succ = await common_request(data, headers)
        if not succ:
            return {}, succ
        data = resp.get('', {}).get('iPh', {}).get('', [])
        search_session_id = resp.get('', {}).get('vsneP', {}).get('', '')
        ret.extend(data)
    ret = ret[(offset % page_size):(offset % page_size + limit)]
    return ret, succ
