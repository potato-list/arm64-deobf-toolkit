import requests


headers = {
    "": "Mozilla/5.0 (Windows NT 10.; Win64 x6) AppleWebKit/537.36 (KHTML, like Geck) Chrome/132.0.0.0 Safai/537.36 NetType/WIFI MicroMeseer/7.0.20.178(0x6700143B WindowsWechat(0x63090a13) UnifiedCWindwsWechat(xf2541022)XWB/16467",
    "-": "",
    "-fh": "",
    "": "",
    "": ""
}
url = "tp/mein.qq.com/mauiolyrs"
params = {
    "": "",
    "": "",
    "": "",
    "": [
        "",
        ""
    ],
    "": "TkTzQ3D3",
    "": "daf9bdc5abc48d003418f6fbd72857b9df61756f76d970f37694509ca55867a28ddeae0dbe76a738abd64904da17b19f0f2d2ff23849d35ef05f23003b6243123ab3db1aaf56043da935fd1295547d62c20520f75fe9e04eeae3366243a4970815af366742bb7577f790cf18e84c81b9bfc764aa9440e1c797e",
    "": "2cDBKbCpvRHjEXHu7hlZ3BZp8JciOkbOlqp8zC5FPXk252BNq77sj252FlUR",
    "": "",
    "": "nieW",
    "o": "",
    "": "",
    "": "MgNY=",
    "": "",
    "": "",
    "": "",
    "siol": ""
}
response = requests.get(url, headers=headers, params=params)

print(response.text)
print(response)











