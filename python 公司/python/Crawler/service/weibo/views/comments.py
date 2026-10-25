from utils.error_code import ErrorCode
from utils.reply import reply
from ..models import accounts
from lib.logger import logger
from ..logic import request_comments
import random

async def comments(id: str, offset: int = 0, limit: int = 0):
    """

"""
    _accounts = await accounts.load()
    random.shuffle(_accounts)
    for account in _accounts:
        if account.get('', 0) == 0:
            continue
        account_id = account.get('', '')
        res, succ = await request_comments(id, account.get('', ''), offset, limit)
        if not succ:
            await accounts.expire(account.get('', ''))
        if res == {} or not succ:
            logger.error(f'gcmtsid, acoun: {account_id}{id}{offset}{limit}{res}')
            continue
        logger.info(f'gtomntsces,ccout {account_id}{id}{offset}{limit}{res}')
        return reply(ErrorCode.OK, '' , res)
    logger.warning(f't oetsid{id}{offset}{limit}')
    return reply(ErrorCode.NO_ACCOUNT, '')