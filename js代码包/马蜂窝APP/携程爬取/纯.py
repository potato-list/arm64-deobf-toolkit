import requests
url = 'https://www.mafengwo.cn/travel-scenic-spot/mafengwo/10584.html'
res = requests.get(url=url).text
print(res)
