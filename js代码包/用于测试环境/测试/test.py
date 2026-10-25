import requests
import json


headers = {
    "sec-ch-ua-platform": "\"Windows\"",
    "Referer": "https://s.ydb7.com/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 Edg/141.0.0.0",
    "Accept": "application/json, text/plain, */*",
    "sec-ch-ua": "\"Microsoft Edge\";v=\"141\", \"Not?A_Brand\";v=\"8\", \"Chromium\";v=\"141\"",
    "Content-Type": "application/json",
    "sec-ch-ua-mobile": "?0"
}
url = "https://s.ydb7.com/api/makuo-steps"
data = {
    "account": "2843528951@qq.com",
    "password": "xuluya123",
    "steps": "98000"
}
data = json.dumps(data, separators=(',', ':'))
response = requests.post(url, headers=headers, data=data)

print(response.text)
print(response)



