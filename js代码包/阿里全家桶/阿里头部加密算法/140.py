import sys
import requests
import json
import re
import subprocess
import time
import random
import string

def generate_callback():
    letters = string.digits
    random_str = ''.join(random.choice(letters) for _ in range(17))
    return f'jsonp_{random_str}'

def generate_t_value():
    prefix = "FFFF0N00000000000555"
    timestamp = int(time.time() * 1000)
    random_part = random.random()
    return f"{prefix}:{timestamp}:{random_part}"

while True:
    # call node script
    try:
        result = subprocess.run(["node", "140加密算法.js"], capture_output=True, text=True, timeout=10)
    except Exception as e:
        print(f"执行 node 脚本失败: {e}")
        time.sleep(1)
        continue

    if result.returncode != 0:
        print(f"执行 node 脚本失败: {result.stderr.strip()}")
        time.sleep(1)
        continue

    stdout = result.stdout or ""
    m = re.search(r'###(.*?)###', stdout, re.S)
    if not m:
        print("未能从 node 输出中提取到数据，输出如下（前500字符）:")
        print(stdout[:500])
        time.sleep(1)
        continue
    match = m.group(1)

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
        "n": match,
        "p": "{\"ncSessionID\":\"7dd6112c9527\",\"umidToken\":\"T2gAoTiZ9z4CdiBOx5UWgWI_KWTREQ32IiVVDRpjHHeDzKUD_b3N5Ii1yyXrjNRGG2o=\"}",
        "scene": "activity",
        "asyn": "0",
        "lang": "cn",
        "v": "1099",
        "callback": callback
    }

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
    except Exception as e:
        print(f"请求失败: {e}")
        time.sleep(1)
        continue

    # parse JSONP response robustly
    text = response.text.strip()
    try:
        start = text.index('(') + 1
        end = text.rindex(')')
        json_str = text[start:end]
        json_data = json.loads(json_str)
        print(json_data)
    except Exception as e:
        print("解析 JSONP 失败，响应前500字符：")
        print(text[:500])
        print("错误：", e)

    time.sleep(random.uniform(0.5, 1.5))
