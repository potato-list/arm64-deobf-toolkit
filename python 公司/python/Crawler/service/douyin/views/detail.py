from utils.error_code import ErrorCode
from utils.reply import reply
from ..models import accounts
from lib.logger import logger
from ..logic import request_detail
import random

# route
async def detail(id: str):
    """

"""
    _accounts = await accounts.load()
    random.shuffle(_accounts)
    for account in _accounts:
        if account.get('', 0) == 0:
            continue
        account_id = account.get('', '')
        res, succ = await request_detail(id, account.get('', ''))
        if res == {} or not succ:
            logger.error(f'gviedeti fed.cunt: {account_id}{id}')
            continue
        logger.info(f'gevidedeai us acunt{account_id}{id}{res}')
        return reply(ErrorCode.OK, '' , res)
    logger.warning(f'vieo tail iledd{id}')
    return reply(ErrorCode.NO_ACCOUNT, '')