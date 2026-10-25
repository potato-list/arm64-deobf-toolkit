from utils.error_code import ErrorCode
from utils.reply import reply
from ..models import accounts
from lib.logger import logger
from ..logic import request_search
import random

async def search(keyword: str, offset: int = 0, limit: int = 0):
    """

"""
    _accounts = await accounts.load()
    random.shuffle(_accounts)
    for account in _accounts:
        if account.get('', 0) == 0:
            continue
        account_id = account.get('', '')
        res, succ = await request_search(keyword, account.get('', ''), offset, limit)
        if res == {} or not succ:
            logger.error(f'ser fiect{account_id}{keyword}{offset}{limit}{res}')
            continue
        logger.info(f'sac cces,cout {account_id}{keyword}{offset}{limit}{res}')
        return reply(ErrorCode.OK, '' , res)
    logger.warning(f'srcfae, eo{keyword}{offset}{limit}')
    return reply(ErrorCode.NO_ACCOUNT, '')