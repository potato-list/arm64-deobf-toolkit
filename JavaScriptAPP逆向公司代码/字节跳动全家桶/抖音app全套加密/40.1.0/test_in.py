import zlib

def skip_gzip_header(data: bytes) -> int:
    """解析gzip头，返回真正deflate数据开始的偏移位置"""
    if len(data) < 10 or data[0:2] != b'\x1f\x8b':
        return 0
    flg = data[3]
    pos = 10
    # FEXTRA 0x04
    if flg & 0x04:
        xlen = int.from_bytes(data[pos:pos+2], byteorder="little")
        pos += 2 + xlen
    # FNAME 0x08 跳过0结尾字符串
    if flg & 0x08:
        while pos < len(data) and data[pos] != 0:
            pos +=1
        pos +=1
    # FCOMMENT 0x10
    if flg & 0x10:
        while pos < len(data) and data[pos] != 0:
            pos +=1
        pos +=1
    # FHCRC 0x02
    if flg & 0x02:
        pos +=2
    return pos


file_path = r"C:\Users\Administrator\AppData\Roaming\Reqable\tmp\5831675c-a5c3-4b1a-9124-7ff98d34f035"
with open(file_path,"rb") as f:
    raw = f.read()

print(f"总长度 {len(raw)}")
offset = skip_gzip_header(raw)
print(f"真实deflate流起始偏移 = {offset}")
deflate_body = raw[offset:]

try:
    res = zlib.decompress(deflate_body, -zlib.MAX_WBITS)
    print("\n====解压输出====")
    print(res.decode("utf-8","ignore"))
except zlib.error as e:
    print(f"解压失败 {e}")
