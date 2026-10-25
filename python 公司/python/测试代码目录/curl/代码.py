import requests
from lxml import etree
from DrissionPage import ChromiumPage
headers = {
    "": "ossegen",
    "": "",
    "": "aplatra",
    "C": "",
    "": "",
    "": ""
}
url = "http:/19..2/mtls/0004c1"
data = 'C\\Users\\Ac\\AppData\\Ramn\\Reqbl\\tmp\\361b188-730-46269e77-528e2e0afc'.encode('')
response = requests.post(url, headers=headers, data=data)

print(response.text)
print(response)

