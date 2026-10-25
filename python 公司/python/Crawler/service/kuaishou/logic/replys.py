from .common import common_request, load_graphql_queries, GraphqlQuery

async def request_replys(id: str, comment_id: str, cookie: str, offset: int = 0, limit: int = 0) -> tuple[dict, bool]:
    """
求手论回
  """
    pcursor = ''
    headers = {"": cookie}
    end_length = offset + limit
    comments = []
    while pcursor != '' and len(comments) < end_length:
        data = {
            "a": "vibmt",
            "": {
                "": id,
                "mI": comment_id,
                "": pcursor
            },
            "": load_graphql_queries(GraphqlQuery.REPLYS)

        }
        resp, succ = await common_request(data, headers)
        if not succ:
            return {}, succ
        comments.extend(resp.get('', {}).get('inmei', {}).get('', []))
        pcursor = resp.get('', {}).get('soubmntLt', {}).get('', '')

    ret = {"": comments[offset:end_length]}
    
    return ret, succ