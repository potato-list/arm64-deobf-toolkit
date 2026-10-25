import requests
from concurrent.futures import ThreadPoolExecutor
url = 'https://baidu.com'
res = requests.get(url=url).text
print(res)



