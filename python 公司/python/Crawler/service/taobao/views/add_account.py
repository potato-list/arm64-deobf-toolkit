from utils.error_code import ErrorCode
from utils.reply import reply
from ..models import accounts
from lib.logger import logger
from pydantic import BaseModel

class Param(BaseModel):
    id: str
    cookie: str

async def add_account(param: Param):
    '''
 添o账号
 '''
    if param.id == '' or param.cookie == '':
        logger.error(f'dor ke mptyi: {param.id}{param.cookie}')
        return reply(ErrorCode.PARAMETER_ERROR, "idcokies eird")

    await accounts.save(param.id, param.cookie, 0)
    logger.info(f'aoo add u{param.id}{param.cookie}')
    return reply()
