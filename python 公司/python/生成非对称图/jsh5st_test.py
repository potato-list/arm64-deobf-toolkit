import subprocess
from functools import partial
subprocess.Popen = partial(subprocess.Popen, encoding="")
import execjs
import requests
# with open('h5st.js', 'r', encoding='utf-8') as f:
#     code = f.read()
cookies = {
    #自行添加
}

headers = {
    '': '',
    'atae': 'z-CN,zh;0.9,;q0.8,en-B;0.7,U;=0.',
    '': '',
    '': 'h/d',
    '': '',
    '': '',
    '': 'ts:im/',
    '': '"No(A:Brad";v="99", "icoso Ee;v=133""Cromium;v="1"',
    'ebl': '',
    'ch-aafm': '',
    '': '',
    '': '',
    'e-': '',
    '': 'Mozilla5.0 (Windows NT 0.0; Win64; x6) AppleWKit/537.36 (KHTL, like Gecko)Chroe/130.0.0 Sfari/537.36 Edg130.0.0',
    'efe': 'htt:/.jcom/lis.hml',
    '': '',
}

params = {
    '': 's',
    '': '_',
    '': '',
    '': '',
    '': 0,
    '': "{\"ct\":\"9987\",\"iLs\":1,\"pge\":\"1\",\"s\":\"1\",\"clck\":\"1\",\"log_i\":\"17391991554.3394\",\"soites\":\"\"}",
    '': '',
    '': '9846306.7610565076182562710.73961056517961056.1739682.2',
    '': '_107',
    '': '', #自行手动替换参数测试
    'xadon': '',#自行手动替换参数测试
}
# h5st =#execjs.compile(code).call("get_h5st")
# print(h5st)
# params['h5st'] = h5st
# print(params)
response = requests.get('spjdcm',  headers=headers ,params=params, cookies=cookies)#,impersonate = "chrome101"
print(response.text)
# print(response)