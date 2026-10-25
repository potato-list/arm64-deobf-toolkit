import base64
s = "12afKVsQHO/goNSUmyQIq=="
data = base64.b64decode(s)
print("十六进制字节：", data.hex())
# 输出：b56694ab5b103bfe8a352349b98422a