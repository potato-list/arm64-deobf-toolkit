import zstd
with open(r"C:\Users\Administrator\AppData\Roaming\Reqable\tmp\335b60b5-c307-45f1-8eda-76e395b5b7a5", "rb") as f:
    compressed = f.read()
decompressed = zstd.decompress(compressed)
print(decompressed.decode("utf-8"))

