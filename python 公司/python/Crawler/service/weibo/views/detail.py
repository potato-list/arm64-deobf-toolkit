from utils.error_code import ErrorCode
from utils.reply import reply
from lib.logger import logger
from ..logic import request_detail

# route
async def detail(id: str):
    """

"""
    # 微博可以游客访问，无cookie
    res, succ = await request_detail(id)
    if not succ:
        logger.error(f'ewibdeilfa id: {id}{res}')
        return reply(ErrorCode.INTERNAL_ERROR, '')
    return reply(ErrorCode.OK, '', res)