import urllib.parse
import base64

# 以第二组 Arg 13 为例
url_encoded_str = "JBObeledxptc%2F8VTCb43f3qqSqhColmqTKlJrlmqWbhLrEKrT6NPrEyiWatKq0qrSqtKq0qrSqtKq0q4TLhKuEqrWatKq0q4SrhLuEu4S7hLuEu4SLhKuEq4SrhKuEq4SrhKuEq4H7hKuEq4SqtKq0qrWatKq0qrWatZrkOvWatZuEm4QrhJuEq4StMY3lmrWbtau0m7WrtKuErEO%2FwJ2jvaO9M72U7aMvw7piX%2FJawRohfLSOMrowzXTsRLqCXaHdo72jvaO9o72jvaO9o72jvaO9o72jvaO9o7xEutJaslqULEO6wJ0juvCaYlqUPEO%2Fki4RzaD9827wPcOasNpiWoS8Q7zEnxO6wNwk%2FJDaYlqEjEKNRV3i3QIq0o0RXUKMpHpiU%3D"

# 1. 先进行 URL 解码（把 %2F %3D 等符号还原）
base64_str = urllib.parse.unquote(url_encoded_str)

# 2. Base64 解码得到原始二进制
binary_data = base64.b64decode(base64_str)
# 3. 打印出十六进制查看规律
print(binary_data.hex())


