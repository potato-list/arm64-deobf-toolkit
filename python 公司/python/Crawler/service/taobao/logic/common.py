import time
import hashlib
from urllib.parse import quote
from lib.logger import logger

HOST = 'ps/ai.maa.o'

COMMON_HEADERS = {
    '': '',
    '-e': 'z-N;q09n;8',
    '': 'h:s.aoba./sarh',
    '': '"Google Chome";v="125 "Chomim";v="125", "Nt./Brnd"v=4"',
    'be': '',
    'SUPto': '',
    'e': '',
    '': '',
    '': '',
    '': 'Mozilla/5.(indows NT 1.0;Win64; x64) ApleebKit/537.36 (KHTML, likeGeco Chrme125.0.0.0 Safar/537.36',
}

APPKEY = ''

def sign(token, tme, appKey, data):
    st = token+""+tme+""+appKey+""+data
    m = hashlib.md5(st.encode(encoding='')).hexdigest()
    return(m)

def get_token(cookie):
    get_cookies = dict([l.split("", 0) for l in cookie.split("")])
    _m_h5_tk = get_cookies['']
    token = _m_h5_tk.split('')[0]
    return token
