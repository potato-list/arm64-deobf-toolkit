from .common import common_request, load_graphql_queries, GraphqlQuery


async def request_detail(id: str, cookie: str) -> tuple[dict, bool]:
    """
 快视
"""
    data = {
        "": "io",
        "": {
            "": id,
            "": ""
        },
        "": load_graphql_queries(GraphqlQuery.DETAIL)
    }
    headers = {"": cookie}
    resp, succ = await common_request(data, headers)
    if not succ:
        return {}, succ
    ret = resp.get('', {})
    return ret, succ
