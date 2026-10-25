import requests
import json
import re
import subprocess
import time
import random
import string
from functools import partial
def generate_callback():
    letters = string.digits
    random_str = ''.join(random.choice(letters) for i in range(17))
    return f'jsonp_{random_str}'


def generate_t_value():
    # 生成固定部分
    prefix = "FFFF0N00000000000555"
    # 生成时间戳部分
    timestamp = int(time.time() * 1000)
    # 生成随机小数部分
    random_part = random.random()
    # 组合各部分
    return f"{prefix}:{timestamp}:{random_part}"


while True:
    subprocess.Popen = partial(subprocess.Popen,
                               encoding="utf-8",
                               errors="ignore")

    result = subprocess.run(["node", '140代码.js'],capture_output=True,text=True)

    # 错误处理
    if result.returncode != 0:
        print(f"执行 node 脚本失败: {result.stderr}")
        continue

    # 提取数据
    match = re.search(r'###(.*?)###', result.stdout)
    if not match:
        print(f"未找到匹配数据: {result.stdout}")
        time.sleep(5)
        continue

    data = match.group(1)
    # print(f"提取的数据: {data[:100000]}")

    # 生成动态参数
    callback = generate_callback()
    t_value = generate_t_value()
    headers = {
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Connection": "keep-alive",
        "Referer": "https://www.wjx.cn/",
        "Sec-Fetch-Dest": "script",
        "Sec-Fetch-Mode": "no-cors",
        "Sec-Fetch-Site": "cross-site",
        "Sec-Fetch-Storage-Access": "active",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
        "sec-ch-ua": "\"Not)A;Brand\";v=\"8\", \"Chromium\";v=\"138\", \"Google Chrome\";v=\"138\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\""
    }

    url = "https://cf.aliyun.com/nocaptcha/analyze.jsonp"
    params = {
        "a": "FFFF00000000016770EE",
        "t": t_value,
        "n": data,
        "p": "{\"ncSessionID\":\"7dd6112c9527\",\"umidToken\":\"T2gAoTiZ9z4CdiBOx5UWgWI_KWTREQ32IiVVDRpjHHeDzKUD_b3N5Ii1yyXrjNRGG2o=\"}",
        "scene": "activity",
        "asyn": "0",
        "lang": "cn",
        "v": "1099",
        "callback": "jsonp_019881994182649254"
    }

    response = requests.get(url, params=params, headers=headers, timeout=10)
    response.raise_for_status()

    # 处理JSONP响应
    jsonp_content = response.text
    start = jsonp_content.index('(') + 1
    end = jsonp_content.rindex(')')
    json_str = jsonp_content[start:end]
    json_data = json.loads(json_str)
    print(json_data)









































