import requests


headers = {
    "Content-Type": "application/json",
    "X-Api-Key": "b2d99152e4dc67252bb4666217d182d1"
}
url = 'https://2a26ea0a.r34.cpolar.top/register_device'
data = {
    "model_name": "xiaomi_14",
    "app_version": "douyin_v40",
    "random_suffix": True
}
response = requests.post(url, headers=headers, json=data)

print(response.text)
print(response)

