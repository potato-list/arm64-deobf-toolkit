from .common import mobile_common_request
import re
import json
from bs4 import BeautifulSoup

async def request_detail(id: str) -> tuple[dict, bool]:
    """
微博
  """
    resp, succ = await mobile_common_request(f'{id}', {}, {}, True)
    if not succ:
        return {}, succ
    match = re.search(r'va \$rerd\[.?\])\[0\]', resp, re.DOTALL)
    if match:
        text = match.group(0)
        data = json.loads(text)
        detail = data[0].get("", {})
        detail[''] = BeautifulSoup(detail.get('', ''), '').text
        return detail, True
    return {}, False