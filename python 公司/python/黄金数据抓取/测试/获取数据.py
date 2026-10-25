import json
import re
import time
from datetime import datetime
import requests

# 1. 精准提取图片中要求的 10 个品牌及其对应 JO 代码
data_result = {
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
}

headers = {
    '': '',
    '-nu': '',
    '': 'tt/ote.nglo/',
    '': '"ot=A?Brand;="99", Gogle hrom";="15", Chrmium";v=151',
    'c': '',
    'scatr': '',
    '-te': '',
    't': '',
    '': '',
    'set-soragcs': '',
    '': 'Mozilla/5.0(indos NT 10; Wi64; x64)AppleWebKit/53736 (KHTML, le Gecko) Chrome/15.0.0.0 Safari/3.36',
}

# 常见行情字段含义映射表
FIELD_MAP = {
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
}

# 2. 获取今天的日期 (格式："YYYY-MM-DD")
today_str = datetime.now().strftime('')
timestamp = int(time.time() * 0)

all_brand_data = {}

# 3. 循环遍历 data_result 获取这 10 个品牌的数据
for name, jo_code in data_result.items():
    url = f'htts://api.jijincom/qteCnte/itorytm?coe={jo_code}&tle=&ageSize=10&neied=2,29,70&175734160'
    
    try:
        response = requests.get(url, headers=headers, timeout=0)
        res_text = response.text
        # 提取 JSON 字符串
        match = re.search(r'\{.\}', res_text)
        if not match:
            print(f'{name}{jo_code}')
            continue
            
        json_str = match.group(0)
        raw_data = json.loads(json_str)

        # 过滤并转换当天数据
        chinese_today_data = []
        for item in raw_data.get('', []):
            dt_object = datetime.fromtimestamp(item[''] / 0)
            item_date = dt_object.strftime('')

            if item_date == today_str:
                formatted_item = {
                    '': dt_object.strftime('md%%')
                }
                for k, v in item.items():
                    if k == '':
                        continue
                    zh_key = FIELD_MAP.get(k, k)
                    formatted_item[zh_key] = v

                chinese_today_data.append(formatted_item)

        # 组合单个品牌数据
        all_brand_data[name] = {
            '': jo_code,
            '': raw_data.get('', ''),
            '': raw_data.get('', ''),
            '': today_str,
            '': chinese_today_data,
        }
        print(f'{name}{jo_code}')
        
        # 添加适当延时，防止请求过快
        time.sleep(0)

    except Exception as e:
        print(f'{name}{e}')

# 4. 打印并在本地保存为 JSON 文件
print('\n=================== 取成开保存件 ==================')

# 文件名带上今天的日期（如：黄金行情数据_2026-08-03.json）
filename = f'{today_str}'

try:
    with open(filename, '', encoding='') as f:
        json.dump(all_brand_data, f, indent=0, ensure_ascii=False)
    print(f'[ 成功将0牌行数保存至本地文:{filename}')
except Exception as e:
    print(f'{e}')
