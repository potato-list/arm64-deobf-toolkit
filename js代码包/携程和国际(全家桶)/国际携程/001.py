import sys
import requests
import json
import re
import subprocess
import time
import random
import string
from functools import partial
import execjs

subprocess.Popen = partial(subprocess.Popen,
                           encoding="utf-8",
                           errors="ignore")

result = subprocess.run(["node", 'G:\\爬虫核心代码包（新版）\\js代码包\\携程和国际(全家桶)\\国际携程\\国际携程加密.js'], capture_output=True, text=True)
match = re.search(r'###(.*?)###', result.stdout).group(1)
print(match)

url = "https://m.ctrip.com/restapi/soa2/33278/getHotelRoomListInland?_fxpcqlniredt=52271052396555042111"
payload = {
  "head": {
    "cid": "52271052396555042111",
    "ctok": "",
    "cver": "999999",
    "lang": "01",
    "sid": "",
    "syscode": "30",
    "auth": "E95A79E908FD71AF4206C597ACB446189CC95FC11C72711B16A9BF4B31DF10A8",
    "sauth": "",
    "platform": "Applet",
    "aid": "",
    "ouid": "",
    "locale": "zh-CN",
    "pageId": "10650138110",
    "currency": "CNY",
    "timezone": "8",
    "isSSR": False,
    "group": "ctrip",
    "bu": "HBU",
    "extension": [
      {
        "name": "appId",
        "value": "wx0e6ed4f51db9d078"
      },
      {
        "name": "scene",
        "value": "1005"
      }
    ]
  },
  "search": {
    "hotelId": 120744032,
    "checkIn": "2025-07-16",
    "checkOut": "2025-07-17",
    "filters": [
      {
        "subType": "2",
        "filterId": "29|1",
        "title": "1成人",
        "value": "1|1",
        "type": "29"
      }
    ],
    "roomFilters": [
      {
        "subType": "2",
        "filterId": "29|1",
        "title": "1成人",
        "value": "1|1",
        "type": "29"
      }
    ],
    "roomQuantity": 1,
    "scenario": {
      "scenarioType": ""
    },
    "staranetInfo": {},
    "extras": {
      "listToDetailTraceInfo": "vG9Trw5XegBTsUNI+b+aAyNPgjMOvV1Hk8jr95zuYjNgs7ToG8T5ErpA2qirVPUxe/x7wwpSaQyjRItgcJwhljfbU/aPcMQhMlymoJh6DggiUqt33e3Z9FTEmoJ3o3OLQ7vFc9lrmxxbAgi5wAcKtA=="
    }
  }
}
headers = {
  'User-Agent': "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI MiniProgramEnv/Windows WindowsWechat/WMPF WindowsWechat(0x63090c33)XWEB/14185",
  'Content-Type': "application/json",
  # 'phantom-token': "1004-minicommon-U2FsdGVkX1+pMFv18wNpnl8havaPS+xrDNSGdc8UM5TeqDj8oq13DX/wF6ooPBJbZFwyDRGPNwd91KfbxwIOkmkFKmmhMvcEi+rKoniNhj7O9RGXy49sNO5iL8WOkxRFyqssAgR2SLVMr3NlXcGW7xD3nDlmC5LTVR2eyvCUIpUReZZsYUX1LqeGthkKWlx8MhrFTVB41A9j09cH/2kxGHLEbDdhZCMtr6+myt4qgfxwarEXIZFTbavd4MPa4AsOedKxpsPOtEskdoT3Ks+Z0eUD+SYFgfw+BZYMW2F4PH1b1Z0quPZgQioQneVw5XPzNTlnQJXoIYDS27vz967on6p+4FAGR8MOMGgUFpbYMNHCCZ4dMuZzTMwSqO4czr4MHNDOMc1/5Lc19quc0kY/0wgdj4Q+TB7KHqIFRnmo6+Sk+7BZd/P5Ddare/2jN6cZP4xEh3iqvkGsCYNn+poLxHB3QVogKEHEDMVhnrZwYQc6cdssfDY6Z79176C8ldq/OPP+b5tcVRb8S8nYq7fMy+ohhidNm0ILb7llxQ7NULev1I7e2aplEI+406ZhJeFsF3BjyDqp0vYZVlFVtv7zyMIL+V7SpDVSKornzj+XkM4Vb+QB+t67U/Qpx2jf4f/XdlSC5epkptbC5Aj1gXKQkJcj+ie8UV9fZKnne7oF49cfyFhCdxgegriTH1t7pjljZFFO+rw7A2KrbGiWs5kN7URTj+S7we3mR2RnJ7+NajflRKK4nv1og+Ru5KQHX0FwhsX9Fqy5R8ZulROuv6BxA1M0B7d0HzfsBdoQRxBYf33nN9oLstmQT1sj4igAy0PPbv0hh3TdLwhP3aUwX8W47gzNGWDb0kjP5J939e2b4aaKMPrNp8z2xF8Gfy3cBSugNznTal4GVOhTJ4R8tiqbpU6n6OGmk0qEfJPRXtN/hHOTxjsbfJWUDEitOM8xt7AXanMKSgzDKNTyvKqx0khY4zJSd2IZHcGr6aQo4rth6Pw=",
  'x-ctx-ubt-pvid': "20",
  'x-wx-openid': "f0d5c5b2-0199-47dd-a20d-7233c0950ba1",
  'x-wx-include-credentials': "env",
  'x-ctx-locale': "zh-CN",
  'x-ctx-ubt-sid': "1",
  'udl': "708D70C2B179E2F91CC5ED1C2CCE362D",
  'x-ctx-group': "ctrip",
  'x-ctx-personal-recommend': "1",
  'xweb_xhr': "1",
  'x-ctx-ubt-vid': "1752666419986.eeeeL6yShoi7",
  'x-ctx-region': "CN",
  'x-ctx-currency': "CNY",
  'duid': "u=60A7E56F9B2AA5BB733FB47D5C239492&v=0",
  'x-ctx-ubt-pageid': "10650138110",
  'sec-fetch-site': "cross-site",
  'sec-fetch-mode': "cors",
  'sec-fetch-dest': "empty",
  'referer': "https://servicewechat.com/wx0e6ed4f51db9d078/1000/page-frame.html",
  'accept-language': "zh-CN,zh;q=0.9",
  'priority': "u=1, i",
  'Cookie': "Union=OUID=mini1005&AllianceID=263528&SID=1105084&SourceID=55555546; DUID=u=60A7E56F9B2AA5BB733FB47D5C239492&v=0; _udl=708D70C2B179E2F91CC5ED1C2CCE362D; GUID=52271052396555042111; "
}
headers['phantom-token'] = "1004-minicommon-" + match
response = requests.post(url, data=json.dumps(payload), headers=headers).json()
print(response)
sys.exit(0)
title = response["data"]["saleRoomMap"]["OX8Y1J_tile"]["extras"]["orderBook"]["roomBasicInfo"]["hotelName"]
tag = response["data"]["physicRoomMap"]["496905696_OX8Y1J_1_1"]["name"]
price = response["data"]["physicRoomMap"]["496905696_OX8Y1J_1_1"]["roomPhotoBrowseModel"]["imageBrowserModel"]["minRoomPrice"]
ptpt = response["data"]["physicRoomMap"]["496905696_OX8Y1J_1_1"]["roomPhotoBrowseModel"]["imageBrowserModel"]["roomInfoTags"]
print(ptpt)
print(price)
print(title)
print(tag)






















