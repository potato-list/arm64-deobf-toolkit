import functools
import hashlib
import time
import requests
import execjs
def base64_encode(inputs, s):
    s_box = {
        "s0": "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=",
        "s1": "Dkdpgh4ZKsQB80/Mfvw36XI1R25+WUAlEi7NLboqYTOPuzmFjJnryx9HVGcaStCe=",
        "s2": "Dkdpgh4ZKsQB80/Mfvw36XI1R25-WUAlEi7NLboqYTOPuzmFjJnryx9HVGcaStCe=",
        "s3": "ckdp1h4ZKsUB80/Mfvw36XIgR25+WQAlEi7NLboqYTOPuzmFjJnryx9HVGDaStCe",
        "s4": "Dkdpgh2ZmsQB80/MfvV36XI1R45-WUAlEixNLwoqYTOPuzKFjJnry79HbGcaStCe"
    }
    s = s_box[s]
    bin_str = []
    for i in inputs:
        x = str(bin(ord(i))) if isinstance(i, str) else str(bin(i))
        x_ = x.replace('0b', '')
        bin_str.append('{:0>8}'.format(x_))
    outputs = ""
    nums = 0
    while bin_str:
        temp_list = bin_str[:3]
        if (len(temp_list) != 3):
            nums = 3 - len(temp_list)
            while len(temp_list) < 3:
                temp_list += ['0' * 8]
        temp_str = "".join(temp_list)
        temp_str_list = []
        for i in range(0, 4):
            temp_str_list.append(int(temp_str[i * 6:(i + 1) * 6], 2))
        if nums:
            temp_str_list = temp_str_list[0:4 - nums]
        for i in temp_str_list:
            outputs += s[i]
        bin_str = bin_str[3:]
    outputs += nums * '='
    return outputs

def rc4(key: str, data: str):
    def convert_key(s):
        return [ord(c) for c in s]
    key = convert_key(key)
    S = list(range(256))
    j = 0
    for i in range(256):
        j = (j + S[i] + key[i % len(key)]) % 256
        S[i], S[j] = S[j], S[i]
    i = j = 0
    result = []
    for char in data:
        i = (i + 1) % 256
        j = (j + S[i]) % 256
        S[i], S[j] = S[j], S[i]
        xor_value = S[(S[i] + S[j]) % 256]
        char_ = ord(char) if isinstance(char, str) else char
        result.append(xor_value ^ char_)
    return result
def encrypt_ua(ua):
    key="\u0000\u0000\u000e"
    encrypted_data = rc4(key, ua)
    encrypted_data = base64_encode(encrypted_data, "s0")
    return encrypted_data
def md5_2(data):
    if data == '':  # 对应post
        return list(bytes.fromhex("59adb24ef3cdbe0297f05b395827453f"))
    one = md5(data)
    return list(md5(one))
def md5(value):
    if isinstance(value, str):
        value = value.encode('utf-8')
    return hashlib.md5(value).digest()
def get_x_array(url, user_agent):
    params = url.split('?')[-1]  # get  参数
    data = ""  # post 参数
    canvas = 233489322  # canvas指纹 _0x5bc542(3735928559)
    timestamp = int(time.time())
    # timestamp=1731468822
    print("时间",timestamp)
    arr19 = [64, 0, 0, 14]
    arr19 += [None for _ in range(19 - len(arr19))]
    params_md5 = md5_2(params)
    # print("params_md5=",params_md5)
    data_md5 = md5_2(data)
    # print("data_md5=",data_md5)
    ua_md5 = md5(encrypt_ua(user_agent))
    # print("ua_md5=",list(ua_md5))
    arr19[4] = params_md5[-2]
    arr19[5] = params_md5[-1]
    arr19[6] = data_md5[-2]
    arr19[7] = data_md5[-1]
    arr19[8] = ua_md5[-2]
    arr19[9] = ua_md5[-1]
    arr19[10] = (timestamp >> 24) & 255
    arr19[11] = (timestamp >> 16) & 255
    arr19[12] = (timestamp >> 8) & 255
    arr19[13] = (timestamp >> 0) & 255
    arr19[14] = (canvas >> 24) & 255
    arr19[15] = (canvas >> 16) & 255
    arr19[16] = (canvas >> 8) & 255
    arr19[17] = (canvas >> 0) & 255
    arr19[18] = functools.reduce(lambda jian, hou: jian ^ hou, arr19[:-1], 0)
    arr19=arr19+[255]
    return arr19
def get_x_bogus(str1):
    b64str = 'Dkdpgh4ZKsQB80/Mfvw36XI1R25-WUAlEi7NLboqYTOPuzmFjJnryx9HVGcaStCe='
    str1='\x02ÿ'+str1
    xbogus=""
    for r in range(7):
        n1=ord(str1[0+r*3])
        n2=ord(str1[1+r*3])
        n3=ord(str1[2+r*3])
        n1=n1<<16
        n2=n2<<8
        n1=n1+n2
        num=n1+n3
        index=num&0xfc0000
        index=index>>18
        xbogus+=b64str[index]
        index=num&0x3f000
        index=index>>12
        xbogus+=b64str[index]
        index=num&0xfc0
        index=index>>6
        xbogus+=b64str[index]
        index=num&0x3f
        xbogus+=b64str[index]
    return xbogus

def f1(t):
    e="ÿ"
    n=[i for i in range(256)]
    o=0
    for s in range(256):
        o = (o + n[s] + ord(e[s % len(e)])) % 256
        r = n[s]
        n[s] = n[o]
        n[o] = r
    u = 0;o = 0;a=""
    for l in range(len(t)):
        u = (u + 1) % 256
        o = (o + n[u]) % 256
        r = n[u]
        n[u] = n[o]
        n[o] = r
        a += chr(255 & (ord(t[l]) ^ n[(n[u] + n[o]) % 256]))
    return a
def f2(a):
    t=[]
    for i in range(19):
        t.append(a[i*2%19])
    a=t
    t=[0]*19
    for i in range(19):
        t[i * 2 % 19] = a[i]
    t = ''.join(chr(i) for i in t)
    s = f1(t)
    return s
def main(url,ua):
    arr19=get_x_array(url,ua)
    str1=f2(arr19)
    xbogus=get_x_bogus(str1)
    print(xbogus)
    url=url+"&X-Bogus="+xbogus
    return url
if __name__ == '__main__':
    while True:
        url='https://www.tiktok.com/api/post/item_list/?WebIdLastTime=1731461207&aid=1988&app_language=zh-Hans&app_name=tiktok_web&browser_language=zh-CN&browser_name=Mozilla&browser_online=true&browser_platform=Win32&browser_version=5.0%20%28Windows%20NT%2010.0%3B%20Win64%3B%20x64%29%20AppleWebKit%2F537.36%20%28KHTML%2C%20like%20Gecko%29%20Chrome%2F130.0.0.0%20Safari%2F537.36&channel=tiktok_web&cookie_enabled=true&count=35&coverFormat=2&cursor=0&data_collection_enabled=false&device_id=7436970355115804998&device_platform=web_pc&focus_state=true&from_page=user&history_len=27&is_fullscreen=false&is_page_visible=true&language=zh-Hans&odinId=7436955019557897235&os=windows&priority_region=&referer=&region=SG&screen_height=1080&screen_width=1920&secUid=MS4wLjABAAAAhln3G3wQ7Z2Fe5r4aujYRGK57UYQqzS6Wm6TlNC3AW4&msToken=Ei5XvLzJq0xSD5I7wyUSzuFwY22zjyTdgay4-dqcOShGUfVOkZMfAX4t7tCuAsl0VVLfOqo04XLkYW-AYPfJhDfIreihpacmAwN8fc1GTsc4iBzQrTe5obc6t7cUmQHM_RGYPkgfFHc-ycXSztFTCGY='
        headers = {
            'accept': '*/*',
            'accept-language': 'zh-CN,zh;q=0.9',
            'referer': 'https://www.tiktok.com',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
        }
        ua=headers['user-agent']
        url=main(url,ua)
        res=requests.get(url,headers=headers)
        print(res)






















