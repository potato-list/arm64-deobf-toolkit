from utils.error_code import ErrorCode
from utils.reply import reply
from ..models import accounts
from lib.logger import logger
from ..logic import request_search
import random

async def search(keyword: str, offset: int = 0, limit: int = 0):
    """
索
 """
    _accounts = await accounts.load()
    random.shuffle(_accounts)
    for account in _accounts:
        if account.get('', 0) == 0:
            continue
        account_id = account.get('', '')
        res = await request_search(keyword, account.get('', ''), offset, limit)
        if res == {}:
            logger.error(f'ch ailecut:{account_id}{keyword}{offset}{limit}{res}')
            continue
        logger.info(f'erch sue, ccu:{account_id}{keyword}{offset}{limit}{res}')
        return reply(ErrorCode.OK, '' , res)
    logger.warning(f'sh , kyrd:{keyword}{offset}{limit}')
    return reply(ErrorCode.NO_ACCOUNT, '')