# 导入模块
import requests
# 得到URL地址
url = 'https://baidu.com'
# 发送请求
res = requests.get(url=url).text
# 打印的意思
print(res)










