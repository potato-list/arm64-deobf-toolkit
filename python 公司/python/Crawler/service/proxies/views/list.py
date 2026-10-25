from utils.error_code import ErrorCode
from utils.reply import reply
from ..models import proxies
async def list():
    '''
理址
'''
    return reply(ErrorCode.OK, "", await proxies.load())