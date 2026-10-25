# -*- coding: utf-8 -*-
"""诊断2: 操作数指针的实际值/对齐/48字节内容。"""
import os, sys, json, struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
manifest = vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
bc_base = int(manifest["bc_base"], 0)


def rd(addr, n):
    try:
        return bytes(vm.frame.heap_read(addr, n))
    except Exception:
        return None


print("bc_base=0x%X" % bc_base)
for op, idx in ((0x123, 149), (0x120, 687), (0x1A2, 143), (0x267, 25), (0x199, 81), (0x292, 169)):
    blob = rd(bc_base + idx * 48, 48)
    f8, f16, f24, f32, f40 = struct.unpack_from("<QQQQQ", blob, 8)
    print("\n== op=0x%03X insn=%d ==" % (op, idx))
    for name, ptr in (("f8", f8), ("f16", f16), ("f24", f24), ("f32", f32)):
        if not ptr:
            continue
        rel = ptr - bc_base
        data = rd(ptr, 48)
        print("  %s ptr=0x%X rel=0x%X (rel%%48=%d)" % (name, ptr, rel, rel % 48))
        if data:
            print("     48B: %s" % data.hex())

# M1 table 区域
print("\n== M1 table @0x3006A4E0 前 0x60 字节 ==")
d = rd(0x3006A4E0, 0x60)
if d:
    for i in range(0, 0x60, 8):
        print("  +0x%02X: 0x%016X" % (i, struct.unpack_from("<Q", d, i)[0]))
print("\n== 0x3006A528 附近 ==")
d = rd(0x3006A500, 0x40)
if d:
    for i in range(0, 0x40, 8):
        print("  0x%X: 0x%016X" % (0x3006A500 + i, struct.unpack_from("<Q", d, i)[0]))
# 解引用 0x30043A20
d = rd(0x30043A20, 32)
print("\n== *0x30043A20 (32B) ==")
if d:
    print("  " + d.hex())
    print("  ascii: %r" % d)
