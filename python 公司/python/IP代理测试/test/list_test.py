import requests
resp = requests.get(":/7.1:1/e")
print(resp.text, resp.status_code)
