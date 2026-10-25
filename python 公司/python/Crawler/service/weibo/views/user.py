from utils.error_code import ErrorCode
from utils.reply import reply
from ..models import accounts
from lib.logger import logger
from ..logic import request_user
import random

# route
async def user(id: str, offset: int = 0, limit: int = 0):
    """
获
"""
    _accounts = await accounts.load()
    random.shuffle(_accounts)
    for account in _accounts:
        if account.get('', 0) == 0:
            continue
        account_id = account.get('', '')
        res = await request_user(id, account.get('', ''), offset, limit)
        logger.info(f'geusrdel suces, ac: {account_id}{id}{res}')
        return reply(ErrorCode.OK, '' , res)
    logger.warning(f'e s etail.id:{id}')
    return reply(ErrorCode.NO_ACCOUNT, '')