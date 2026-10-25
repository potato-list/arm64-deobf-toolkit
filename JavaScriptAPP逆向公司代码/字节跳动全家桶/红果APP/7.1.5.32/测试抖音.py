import hashlib
import time
# 定义变量
token = "8b2883f94f115f793c3af4974181ce4d"
j = time.time() * 1000
h = "34839810"
c_data = '{"itemId":"","pageSize":5,"pageNumber":1,"machId":"163873_1"}'

# 按照逻辑拼接字符串
input_str = f"{token}&{j}&{h}&{c_data}"

# 进行 MD5 加密
md5_hash = hashlib.md5(input_str.encode(encoding='utf-8')).hexdigest()

print(f"拼接后的字符串: {input_str}")
print(f"MD5 加密结果: {md5_hash}")
