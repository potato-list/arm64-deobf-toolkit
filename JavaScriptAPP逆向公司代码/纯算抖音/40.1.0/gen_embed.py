"""生成内嵌数据：把 vm_init_*.bin / *.json 压缩 + base64 编码, 输出为 Python 模块片段。"""
import os, zlib, base64, json

base = os.path.dirname(os.path.abspath(__file__))
files = [
    "vm_init_bc.bin",
    "vm_init_frame.bin",
    "vm_init_heap.bin",
    "vm_init_operand_table.bin",
    "vm_init_meta.json",
]

print("# === AUTO-GENERATED EMBEDDED DATA (zlib+base64) ===")
for fn in files:
    p = os.path.join(base, fn)
    if not os.path.exists(p):
        print(f"# MISSING: {fn}")
        continue
    with open(p, "rb") as f:
        raw = f.read()
    comp = zlib.compress(raw, 9)
    b64 = base64.b64encode(comp).decode("ascii")
    var = "_EMB_" + fn.replace(".", "_").replace("-", "_").upper()
    print(f"{var} = {b64!r}")
    print(f"# orig={len(raw)} comp={len(comp)} b64={len(b64)} ratio={len(b64)*100/len(raw):.1f}%")
