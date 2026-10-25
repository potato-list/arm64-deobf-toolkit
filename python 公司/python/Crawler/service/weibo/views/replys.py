from utils.error_code import ErrorCode
from utils.reply import reply
from ..models import accounts
from lib.logger import logger
from ..logic import request_replys
import random

async def replys(id: str, comment_id: str, offset: int = 0, limit: int = 0):
    """
博
 """
    _accounts = await accounts.load()
    random.shuffle(_accounts)
    for account in _accounts:
        if account.get('', 0) == 0:
            continue
        account_id = account.get('', '')
        res, succ = await request_replys(id, comment_id, account.get('', ''), offset, limit)
        if res == {} or not succ:
            logger.error(f'et pl, aont {account_id}{id}n_{comment_id}{offset}{limit}{res}')
            continue
        logger.info(f'gtrpls sces,cunt: {account_id}{id}{comment_id}{offset}{limit}{res}')
        return reply(ErrorCode.OK, '' , res)
    logger.warning(f't ry iled: {id}t:{comment_id}{offset}{limit}')
    return reply(ErrorCode.NO_ACCOUNT, '')