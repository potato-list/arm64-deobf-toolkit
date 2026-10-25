import requests

cookies = {
    '_clck': 'zio3b3%5E2%5Eg04%5E0%5E2112',
}

headers = {
    'accept': 'application/json, text/plain, */*',
    'accept-language': 'zh-CN,zh;q=0.9',
    'content-type': 'application/json',
    'origin': 'https://s.ydb7.com',
    'priority': 'u=1, i',
    'referer': 'https://s.ydb7.com/',
    'sec-ch-ua': '"Microsoft Edge";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 Edg/141.0.0.0',
    # 'cookie': '_clck=zio3b3%5E2%5Eg04%5E0%5E2112',
}

json_data = {
    'account': '2843528951@qq.com',
    'password': 'xuluya123',
    'steps': '98000',
}

response = requests.post('https://s.ydb7.com/api/makuo-steps', cookies=cookies, headers=headers, json=json_data)

# Note: json_data will not be serialized by requests
# exactly as it was in the original request.
#data = '{"account":"2843528951@qq.com","password":"xuluya123","steps":"29999"}'
#response = requests.post('https://s.ydb7.com/api/makuo-steps', cookies=cookies, headers=headers, data=data)