import urllib.parse
import zstandard as zstd

file_path = r"C:\Users\Administrator\AppData\Roaming\Reqable\tmp\ff865fc2-c89f-4754-9096-51a3471b81a1"

try:
    with open(file_path, "rb") as f:
        compressed_data = f.read()

    # 1. 使用 zstd 解压二进制内容
    dctx = zstd.ZstdDecompressor()
    decompressed_data = dctx.decompress(compressed_data)

    # 2. 解码为 utf-8 字符串
    text_content = decompressed_data.decode("utf-8", errors="ignore")
    print("=== 解压后的原始内容 ===")
    print(text_content)

    # 3. 结构化解析键值对
    print("\n=== 解析出的评论参数字典 ===")
    parsed = urllib.parse.parse_qs(text_content)
    for k, v in parsed.items():
        print(f"'{k}': '{v[0]}'")

except Exception as e:
    print(f"解压失败: {e}")























































