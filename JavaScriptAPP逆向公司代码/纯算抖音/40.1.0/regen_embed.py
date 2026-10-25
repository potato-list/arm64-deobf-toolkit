"""重新生成 xperseus_embed.py, 确保 UTF-8 编码无 BOM。"""
import os, zlib, base64, json

base = os.path.dirname(os.path.abspath(__file__))
files = [
    ("_EMB_VM_INIT_BC_BIN",          "vm_init_bc.bin"),
    ("_EMB_VM_INIT_FRAME_BIN",       "vm_init_frame.bin"),
    ("_EMB_VM_INIT_HEAP_BIN",        "vm_init_heap.bin"),
    ("_EMB_VM_INIT_OPERAND_TABLE_BIN","vm_init_operand_table.bin"),
    ("_EMB_VM_INIT_META_JSON",       "vm_init_meta.json"),
]

lines = ["# -*- coding: utf-8 -*-",
        '"""X-Perseus VM 内嵌静态数据 (zlib+base64 编码, 自动生成, 勿手改)。"""',
        "import base64, zlib, json",
        "",
        ""]

for var, fn in files:
    p = os.path.join(base, fn)
    with open(p, "rb") as f:
        raw = f.read()
    comp = zlib.compress(raw, 9)
    b64 = base64.b64encode(comp).decode("ascii")
    lines.append(f"{var} = {b64!r}")
    lines.append(f"# orig={len(raw)} comp={len(comp)} b64={len(b64)} ratio={len(b64)*100/len(raw):.1f}%")
    lines.append("")

lines.extend([
    "",
    "def _decode(b64_str):",
    '    """zlib decompress + base64 decode -> raw bytes"""',
    "    return zlib.decompress(base64.b64decode(b64_str))",
    "",
    "def _decode_json(b64_str):",
    '    """decode + utf-8 json parse"""',
    "    return json.loads(_decode(b64_str).decode('utf-8'))",
    "",
    "# 便捷访问器 (惰性解码, 缓存结果)",
    "_CACHE = {}",
    "def bc_bytes():",
    "    if 'bc' not in _CACHE: _CACHE['bc'] = _decode(_EMB_VM_INIT_BC_BIN)",
    "    return _CACHE['bc']",
    "",
    "def frame_bytes():",
    "    if 'frame' not in _CACHE: _CACHE['frame'] = _decode(_EMB_VM_INIT_FRAME_BIN)",
    "    return _CACHE['frame']",
    "",
    "def heap_bytes():",
    "    if 'heap' not in _CACHE: _CACHE['heap'] = _decode(_EMB_VM_INIT_HEAP_BIN)",
    "    return _CACHE['heap']",
    "",
    "def operand_bytes():",
    "    if 'operand' not in _CACHE: _CACHE['operand'] = _decode(_EMB_VM_INIT_OPERAND_TABLE_BIN)",
    "    return _CACHE['operand']",
    "",
    "def meta_dict():",
    "    if 'meta' not in _CACHE: _CACHE['meta'] = _decode_json(_EMB_VM_INIT_META_JSON)",
    "    return _CACHE['meta']",
    "",
])

out_path = os.path.join(base, "xperseus_embed.py")
with open(out_path, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines))
print(f"Wrote {out_path}: {os.path.getsize(out_path)} bytes")

# 自检
import importlib.util
spec = importlib.util.spec_from_file_location("xperseus_embed", out_path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print(f"bc: {len(mod.bc_bytes())} bytes")
print(f"frame: {len(mod.frame_bytes())} bytes")
print(f"heap: {len(mod.heap_bytes())} bytes")
print(f"operand: {len(mod.operand_bytes())} bytes")
print(f"meta keys: {list(mod.meta_dict().keys())[:8]}")
