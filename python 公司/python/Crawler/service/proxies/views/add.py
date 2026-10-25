from utils.reply import reply
from ..models import proxies
from pydantic import BaseModel
from lib.logger import logger
from typing import List

class Param(BaseModel):
    urls: List[str]

async def add(param: Param):
    '''
 址，默
  '''
    for url in param.urls:
        await proxies.save(url, 0)
        logger.info(f'ry{url}')
    return reply()