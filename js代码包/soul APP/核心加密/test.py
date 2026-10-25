import requests
import json  # 统一导入，避免代码分散
import sys
headers = {
    "User-Agent": "cn.soulapp.android/b25cff Mozilla/5.0 (Linux; Android 13; SM-G780G Build/TP1A.220624.014; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/144.0.7559.59 Mobile Safari/537.36 SoulBegin-Android-6.6.0-wifi-SoulEnd",
    "Accept-Encoding": "gzip",
    "clienttraceid": "c17696753182931092a0l5Y1lOUG5yaENodUl5MEpNOUVkQT09",
    "content-encoding": "gzip",
    "tk": "AnUWDV5JdW3YBhvfkWRJ3fT4evRGCQxj",
    "di": "aXr3DFBio20DAOK61fkhNJ8I",
    "sdi": "U00tRzc4MEcQUSpxAvssHA__88cb870bd462b0a6c0018c2dec58b584",
    "aid": "10000003",
    "av": "6.6.0",
    "avc": "26012005",
    "at": "19c08de64a7",
    "os": "android",
    "sla": "dE1vSGF4bzBvYWVPTzVGa0s5Vnhpdz09",
    "slb": "ckFleVp6Y1VodTlid3FDRFc4TkFqS25waFZ0VWhJVS9FWEhqeEZQUVVaUEc5cE1kK3FXaE9BPT0=",
    "cs": "028f80b9fa3a7816b46711479a0ab7d777ac"
}
url = "https://api-user.soulapp.cn/v6/planet/config"
params = {
    "bi": "[\"19c08de6415\",-1,\"samsung\",\"Android\",33,13,\"SM-G780G\",\"samsung\",480,\"1080*2267\",\"yyb\",\"WIFI\",\"zh_CN_#Hans\"]",
    "bik": "32755",
    "countMap": "e30=",
    "firstLoveBellState": "1",
    "lastSwitchCard": "eyIiOiIifQ==",
    "pageId": "Plant_Main",
    "targetGender": "FEMALE"
}

# 1. 发送请求获取响应
response = requests.get(url, headers=headers, params=params)
# 2. 解析为Python字典（可修改）
result_dict = response.json()
print(result_dict)
sys.exit(0)
# 3. 核心修改：精准定位coreCards[0]，同步修改数值+描述（关键！）
target_card = result_dict["data"]["coreCards"][0]  # 直接定位第一个卡片（灵魂匹配）
print(target_card)
new_times = 99  # 你要修改的目标次数，可自定义（如99、999等）
target_card["matchRemainTimes"] = new_times  # 修改「实际数值字段」（核心）
target_card["desc"] = f"今日剩余{new_times}次"  # 修改「展示描述字段」（与数值同步）

# 4. 格式化打印修改后的结果，中文正常显示
print(json.dumps(result_dict, ensure_ascii=False, indent=2))
print("\n响应状态码：", response)