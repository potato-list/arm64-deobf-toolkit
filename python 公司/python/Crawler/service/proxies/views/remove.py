from utils.error_code import ErrorCode
from utils.reply import reply
from ..models import proxies
from pydantic import BaseModel
from lib.logger import logger
from typing import List

class Param(BaseModel):
    ids: List[int]

async def remove(param: Param):
    '''

'''
    failed_list = []
    for id in param.ids:
        result = await proxies.remove(id)
        if(not result):
            failed_list.append(id)
            logger.error(f"repyid, id: {id}")
    data = None
    if(len(failed_list) > 0):
        data = {"": failed_list}
    return reply(data = data)