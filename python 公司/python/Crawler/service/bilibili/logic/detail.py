from .common import detail_request
async def request_detail(id: str, cookie: str) -> tuple[dict, bool]:
    """
  bi取视息
  """
    headers = {"": cookie}
    return await detail_request(id, headers)