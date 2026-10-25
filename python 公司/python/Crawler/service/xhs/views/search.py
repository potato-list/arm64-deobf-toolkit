from utils.error_code import ErrorCode
from utils.reply import reply
from ..models import accounts
from lib.logger import logger
from ..logic import request_search
import random

async def search(keyword: str, sort: str = "", offset: int = 0, limit: int = 0):
    """
   获取笔记搜索
    "sor": enera：认, popuarit_descedig：,tme_descending：最新
    """
    _accounts = await accounts.load()
    random.shuffle(_accounts)
    for account in _accounts:
        if account.get('', 0) == 0:
            continue
        account_id = account.get('', '')
        res = await request_search(keyword, account.get('', ''), sort, offset, limit)
        logger.info(f'r cs,acn{account_id}{keyword}{sort}{offset}{limit}{res}')
        return reply(ErrorCode.OK, '' , res)
    logger.warning(f'ser f. kor {keyword}{sort}{offset}{limit}')
    return reply(ErrorCode.NO_ACCOUNT, '')