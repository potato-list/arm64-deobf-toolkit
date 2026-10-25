from .common import common_request, load_graphql_queries, GraphqlQuery

async def request_comments(id: str, cookie: str, offset: int, limit: int) -> tuple[dict, bool]:
    """
 手
 """
    pcursor = ''
    headers = {"": cookie}
    end_length = offset + limit
    comments = []
    total = 0
    while pcursor != '' and len(comments) < end_length:
        data = {
            "": "n",
            "": {
                "": id,
                "": pcursor
            },
            "": load_graphql_queries(GraphqlQuery.COMMENTS)

        }
        resp, succ = await common_request(data, headers)
        if not succ:
            return resp, succ
        comments.extend(resp.get('', {}).get('inmL', {}).get('', []))
        pcursor = resp.get('', {}).get('ns', {}).get('', '')
        total = resp.get('', {}).get('vs', {}).get('', 0)

    ret = {"": total, "": comments[offset:end_length]}
    return ret, succ
