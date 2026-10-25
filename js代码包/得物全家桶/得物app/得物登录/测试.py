import requests
import json


headers = {
    "User-Agent": "duapp/5.81.3(android;13)",
    "Connection": "Keep-Alive",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json; charset=utf-8",
    "ltk": "5WEvZLkXDWAhskDQS5LD1eXmUPtUhyaoMqRwcH4B7",
    "app_build": "5.81.3.10",
    "ipvx": "121.35.101.21",
    "cookieToken": "",
    "webua": "Dalvik/2.1.0 (Linux; U; Android 13; SM-G780G Build/TP1A.220624.014)/duapp/5.81.3(android;13)",
    "duplatform": "android",
    "appId": "duapp",
    "duchannel": "myapp",
    "humeChannel": "",
    "duv": "5.81.3",
    "duloginToken": "",
    "dudeviceTrait": "SM-G780G",
    "dudeviceBrand": "samsung",
    "timestamp": "1767605595919",
    "shumeiid": "202511211011224ff29fe756099276bff94403c65cd63131a03ad17f904aa9",
    "X-Auth-Token": "Bearer eyJhbGciOiJSUzI1NiJ9.eyJpYXQiOjE3Njc2MDU1MTgsImV4cCI6MTc5OTE0MTUxOCwiaXNzIjoiZTE5MWFlNWNjOWUxY2FjOSIsInN1YiI6ImUxOTFhZTVjYzllMWNhYzkiLCJ1dWlkIjoiZTE5MWFlNWNjOWUxY2FjOSIsInVzZXJJZCI6MjcxNjc2NzYzNSwidXNlck5hbWUiOiLlvpfniallci1YOFg3RzREMSIsImlzR3Vlc3QiOnRydWV9.rNqN00XL2mHf0rwk31QNPG9lY8UUFoOxdLxSXHE80BHJYCkYTOlXkpV-jQIIqPc_YEAR3NYHNHlBqHOyyisIt0yQMp_dBRefW3Carj0Ww2BZZ3wjPzwGSDrpEHUC5reHbLBRlVcFVTpeYnhihy7r0kQmq8SpPQSGdAm0OCte_F6yQRQVmVEJlFfQR_KilbfBXGn68hGXbsOzfmQiD5Q4rzw3vr9Si60EDjKG8kdd7NmL7nGBOQqBcIHq03frHC73H7giI6YSNe7NlXNsuICbR1MD1oZEBZZg77u3ZpkmmfGhkacFLqb9TSYZoUtVrZOvAq34M8wOYEtkGtvDuKruLQ",
    "isRoot": "0",
    "emu": "0",
    "isProxy": "1",
    "SK": "9RcPJVG1AFXKa9a2Nd87Z0lZxax7yL4FM14f6ujqpCqTQwtKChfKbDKoEHSZrikha6YZS89qiS6ODwKiIA40JqabFw1s",
    "edk": "6C7D61656D61352E6C7D7D7D616C356D393139696D3D6B6B316D396B696B312E6769616C35",
    "dps": "1",
    "sks": "0,adw2",
    "skt": "adr1",
    "skc": "lPjnlY4IIddSuBBbHBqd4",
    "adi": "4TMOEIaqj-A0oT1sG89kQjD_JNFrzh7vMivf2h1d6ns=",
    "Transfer-Encoding": "chunked"
}
cookies = {
    "HWWAFSESTIME": "1767605517049"
}
url = "https://app.dewu.com/api/v1/app/index/ice/purchase-tab/list"
data = {
    "abTest": [],
    "extMap": {
        "childTabType": "1",
        "tabTitleInfo": "49_男装,1002007_数码家电,1002006_文艺",
        "mixHighType": "0",
        "abTestKeys": "v574_newtab_toy,v574_toytab_iconpic,v574_IP_iconpic,Toy_click_response,newtab_toy_moreinfo,newtab_toy_feed_Alg_v574,576_IP_all_upgrade,newtab_toy_moreinfo_v575.5,v577_toy_filter",
        "563_TabCardVideo": "0"
    },
    "loginToken": "",
    "newSign": "724299835950c216f78f08f3cd6942bd",
    "newbieType": 0,
    "platform": "android",
    "timestamp": "1767605595919",
    "v": "5.81.3"
}
data = json.dumps(data, separators=(',', ':'))
response = requests.post(url, headers=headers, cookies=cookies, data=data)

print(response.text)
print(response)


