import json
import os
import re
import urllib.request
import uuid
import ddddocr
import execjs
import requests
import random
import hashlib
from urllib.parse import urlparse

det = ddddocr.DdddOcr(det=False, ocr=False, show_ad=False)
Js_code = execjs.compile(open('易盾.js', encoding='utf-8').read())


def md5_hash_string(text):
    md5 = hashlib.md5()

    # 更新哈希对象，需要将字符串编码为字节
    md5.update(text.encode('utf-8'))

    # 获取十六进制哈希值
    return md5.hexdigest()


def get_domain_from_url(url):
    parsed_url = urlparse(url)
    return parsed_url.netloc


def get_track(dis=0):
    track = []
    x = random.randint(0, 10)  # 移动X坐标
    y = random.randint(-5, 5)  # 移动y坐标
    pass_time = random.randint(10, 90)  # 移动时间
    move_dis = x  # 移动距离
    track.append([x, y, pass_time])

    # 模拟开始拖动时会产生0-3个类似的x相同的轨迹
    for _ in range(random.randint(0, 3)):
        pass_time += random.randint(2, 5)  # 移动时间
        y = random.randint(-1, 1)
        track.append([x, y, pass_time])

    # 开始模拟轨迹，一般开始拖动时会很快，越接近目标点越慢
    while move_dis < dis:
        if move_dis > dis * 0.95:
            offset = random.randint(-1, 1)
        elif move_dis > dis * 0.85:
            offset = random.randint(0, 1)
        elif move_dis > dis * 0.75:
            offset = random.randint(1, 2)
        elif move_dis > dis * 0.6:
            offset = random.randint(2, 4)
        else:
            offset = random.randint(5, 8)

        pass_time += random.randint(30, 48)
        move_dis += offset
        y = random.choice([y, random.randint(-5, 5)])  # 移动y坐标
        track.append([move_dis, y, pass_time])

    # 模拟停止时会产生0-3个类似的x相同的轨迹
    for _ in range(random.randint(0, 3)):
        pass_time += random.randint(2, 5)  # 移动时间
        y = random.randint(-1, 1)
        track.append([move_dis, y, pass_time])

    return track, dis


def get_jsonp(text):
    jsonp_str = re.search(r"\((.*)\)", text, re.S).group(1)
    return json.loads(jsonp_str)


def get_config(id, referer):
    headers = {
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Connection": "keep-alive",
        "Referer": "https://id.163.com/",
        "Sec-Fetch-Dest": "script",
        "Sec-Fetch-Mode": "no-cors",
        "Sec-Fetch-Site": "same-site",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
        "sec-ch-ua": "\"Not;A=Brand\";v=\"24\", \"Chromium\";v=\"128\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\""
    }
    url = "https://c.dun.163.com/api/v2/getconf"
    params = {
        "referer": referer,
        "zoneId": "",
        "id": id,
        "ipv6": "false",
        "runEnv": "10",
        "iv": "4",
        "loadVersion": "2.5.3",
        "callback": "__JSONP_pvwcpyb_0"
    }
    response = requests.get(url, headers=headers, params=params)
    return get_jsonp(response.text)


def get_up():
    headers = {
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Connection": "keep-alive",
        "Origin": "https://id.163.com",
        "Referer": "https://id.163.com/",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-site",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
        "content-type": "text/plain",
        "sec-ch-ua": "\"Not;A=Brand\";v=\"24\", \"Chromium\";v=\"128\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\""
    }
    url = "https://ir-sdk.dun.163.com/v4/j/up"
    data = {
        "p": "YD00192283058223",
        "v": "2.0.10_yanzhengma",
        "vk": "d44593ca",
        "n": md5_hash_string(str(uuid.uuid4())),
        "d": "lZaylduLUBYUtjUV/X8I2WBzG5EhN8Igwob+sMUJ96/c5dT9vaZlLi+Ue5F2Mzdu3r56VKQ/3aPtC8CMjxBHNdI9Bq09qBNScKzG+uDJSzTM6RmaaBytICJf6KqIC9EY0n8dasY1d/+nV6Q5yrDZ93m6A8DGhAiqQDtYUtCrra6QTvwO8Gnb2LK/Rwe+r.bQKMqHiopQ3mQRuid9x5jFUoAUXGbMJZC1IM52F5X5oNQEjXpvuyY86Xz18lDj+JII20BJvMEgOR/wooafmOTyJRs9Fi+3m94YJ2iap5T4L6ueXLfDWiMpS5Q89l9feo8pZzwXTSvQ4NdUO0wa5q..Nt+kHBRaKOSETxmclpWxbLVL85O5YnbdiD4y9A+lsDzAMQKNFJbXuMuqOzzE1nnK5O6x8RMpf/pAvKAbYLFH+9p0Nn.IKCgYcKRMw25S/eMXBmioWtjfx2W3PyRgWxa1DB8KOJceroIcBkyrsgg5WAMVe6KaeTzFDHEPkAYOv3KH+vFkjVU1iqnP9OmBmobts9eCMvttbSZKh/LGNFzl+j+Yj9bZTjcygmKqQQdp4/Su8fzRJvGrevBJ5wfcqrFE3.YkMPuSfXpN6egXN9L2AL1Ip/5XjaMiIuZR59trx1m6nqI5.YPs.v5uXmCDGX8D8YdQdbI+n1QeCuLNZT0Pr21cqipXv8quMx30BU1wW1Lt9POC86ZSU8sXug.2DLojpYQKqIpt3D+QVKlMPBcvUVZkwL18zoWgmincPwr.8mOND2KE/CQPs65uS5+An.XMsv3mFLPYgD1GWpvvJXj8bDCmOwDvmo.m4x40jlcBfVgWKpMtx445FtDl6HS3VexlnJmNeJYDrN8mhIzJ1FTxHaW1kGMdnO6OG8R4VpeFIoxU.2NHJRy2z2ZJ+vQNCEFqM.cRuY1CEmvFYR1w3fJHYOLxm1X0wur9azJTOe2yNwtbI+B+xW+YhYGiswaJ5SNa+b5ze8mKtlRvBKzAwIx9li63Uq9emY+q5CGXNLOdth93oTuinC2p5f1ZaTP3JToZQ0wqF0dn5ZIhSg9mjWtBHLELJH8ooTH3MYdU+Yl94C/LWW5K.SOALUpBHepHN9gz+rOMSBeRTgnvoz/Iu/lQtVYCbWKQV/iq9N51nMv8XaiuQHX/EPZEzOS8dnlwoHrhZRsJpgLgHcesndZTfvTKb3sgL3n2IqyC0gHSY8YGWAqaUf4VhrdLWFAjSaUJSw9ctsJu4dXZRlR4p5X1OkYe4QHehYmzGPjZgAtX1M9aBmOPXJUb3g98gWQ9uqi6JRW6MZH4V54yBSb08iBHEY5b.QdEbSTNtVCpxp1KLexd4V2PHH3eVoA6M2qTOJ8uCz6.LYBhI6MSKT8Mz9wkehm.9GtflS5dxHrbi4DrgbZjeSz3v3RXRwWU8BwFOAClgvrCsF0NCdj.+w3EsEK9MRE2cv4k/XFVjsJEtOeM3Aj5aZs+PNoIz.1pQDAdZE2V4d5M2yvieyO06xES/rrhp9+4aGyV/4WUjpvVQnX.9TFacth1Depxl.CIdXptJUMbnkWQzws6VMwNFrIwf96WcLLZsjG8ff518n12XCIbr36wpab5wca3Hbo+oTy8yYHC5wrJ0QkORsbSugDK5bVtEmU2ncALu9//T6mMdBVSWtruqSobubkQ6l/8TXZk.GEbsp.6c8CQO+eQoOv8/4GaTdZAFJtumwjnalqie8F2nvWcYXQ0F/SsAZm5/xSdPoGtOLputMqYmnK8nwTBGSR2d1Yq/eAi.RjDdw22+TZMngwiOhw0K2AmIIlg40i56avym.E48dHkDbPelwV9WTUkEXbFII4F/rwRxQn0KT13QseU5VzNIsJ0ZqHA0.2Q29HgiPu9cdqjDXNf9enybCscxYxKIvv8hTqd+6N9jcGNAx/29GvbO6WFByKUOPqTXdm3gY5FLu3RCg10B/wzLSWwRwB6EC.bREolBivOlSmwcxIUVOfqRxWDG.MPZOv4/i0VfUsutFmN4psob9qc2zfv0GTLKLtLwUiaL55mjeqQHDDE/cLRtcFYFfurnW2gtiu/ErcNdRtkjJ1aW0iiOBcpRwEvM30bZQfxhbCs/qQfVq/5LIGkNCrcV6Ljrn1B8/3DFnMeJodvlAFaYnfQMjI00aC/.mryAlUmcRcYs.8ZfEk.o/esFTtNZqUVJMk.yZWBZN2mijJr+sQijN.100W9XPFySi1ib9Cp4w0r8/Jr+eQKfLNJ5uEWb3dDY0n+misZargHKKAgRfqoK.JQO1jzW2M.wxgTWkI2T21aDL5xaeZeH1/e6dd.X9q.4eDZIlKhQgv+j8hlHUFBiN5m/gJkyGmAht0pJ.6W.dnnc1.lpU1mKcsd.GJcSeIxglII5thyNdszUYgL88Y7"
    }
    data = json.dumps(data, separators=(',', ':'))
    response = requests.post(url, headers=headers, data=data)
    return response.json()


def get_images_token(id, referer, dt, fp, irToken):
    headers = {
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Connection": "keep-alive",
        "Referer": "https://id.163.com/",
        "Sec-Fetch-Dest": "script",
        "Sec-Fetch-Mode": "no-cors",
        "Sec-Fetch-Site": "same-site",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
        "sec-ch-ua": "\"Not;A=Brand\";v=\"24\", \"Chromium\";v=\"128\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\""
    }
    url = "https://c.dun.163.com/api/v3/get"
    params = {
        "referer": referer,
        "zoneId": "CN31",
        "dt": dt,
        "irToken": irToken,
        "id": id,
        "fp": fp,
        "https": "true",
        "type": "",
        "version": "2.28.5",
        "dpr": "1",
        "dev": "1",
        "cb": Js_code.call('get_cb'),
        "ipv6": "false",
        "runEnv": "10",
        "group": "",
        "scene": "",
        "lang": "zh-CN",
        "sdkVersion": "",
        "loadVersion": "2.5.3",
        "iv": "4",
        "user": "",
        "width": "320",
        "audio": "false",
        "sizeType": "10",
        "smsVersion": "v3",
        "token": "",
        "callback": "__JSONP_d1mma0r_0"
    }
    response = requests.get(url, headers=headers, params=params)
    return get_jsonp(response.text)


def get_click(id, referer, dt, data, token):
    headers = {
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Connection": "keep-alive",
        "Referer": "https://id.163.com/",
        "Sec-Fetch-Dest": "script",
        "Sec-Fetch-Mode": "no-cors",
        "Sec-Fetch-Site": "same-site",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
        "sec-ch-ua": "\"Not;A=Brand\";v=\"24\", \"Chromium\";v=\"128\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\""
    }
    url = "https://c.dun.163.com/api/v3/check"
    params = {
        "referer": referer,
        "zoneId": "CN31",
        "dt": dt,
        "id": id,
        "token": token,
        "data": data,
        "width": "280",
        "type": "2",
        "version": "2.28.5",
        "cb": Js_code.call('get_cb'),
        "user": "",
        "extraData": "",
        "bf": "0",
        "runEnv": "10",
        "sdkVersion": "",
        "loadVersion": "2.5.3",
        "iv": "4",
        "callback": "__JSONP_o7tp5ka_4"
    }
    response = requests.get(url, headers=headers, params=params)
    return get_jsonp(response.text)


referer = 'https://id.163.com/mail/retrievepassword'
id = '05a5f109b9684b879f2bad59b2127724'
response = get_config(id, referer)['data']
dt = response['dt']
response = get_up()['data']
host = get_domain_from_url(referer)
fp = execjs.compile(open('易盾.js', encoding='utf-8').read()).call('getFp', host)
irToken = response['tk']
response = get_images_token(id, referer, dt, fp, irToken)['data']
token = response['token']
type = response['type']
if type == 2:
    print('滑块识别')
    background_bytes = requests.get(response['bg'][0]).content
    target_bytes = requests.get(response['front'][0]).content
    dis = det.slide_match(target_bytes, background_bytes, simple_target=True)['target'][0]
    trace, dis = get_track(dis)
    data = Js_code.call("get_slide", token, dis, trace)
    response = get_click(id, referer, dt, data, token)
    print(response)
    if response['data']['result'] == True:
        response['data']['validate'] = Js_code.call('get_cap', response['data']['validate'], fp)
    print(response)
























