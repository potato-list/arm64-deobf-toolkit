# -*- coding: utf-8 -*-
"""探测 dispatch 解引用链: 从镜像验证 mo = ?(*(...) + 8*a3) 的正确层数,
并 dump 0x3E41D8 kind 表。"""
import os, json, struct, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "main_entry")
with open(os.path.join(IMG, "manifest.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)
regions = []
for r in manifest["regions"]:
    begin = int(r["begin"], 0)
    buf = zlib.decompress(open(os.path.join(IMG, r["file"]), "rb").read())
    regions.append([begin, buf])


def read_va(va, n):
    for base, buf in regions:
        if base <= va < base + len(buf):
            off = va - base
            return buf[off:off + n]
    return None


def rq(va):
    b = read_va(va, 8)
    return struct.unpack("<Q", b)[0] if b and len(b) == 8 else 0


def r32(va):
    b = read_va(va, 4)
    return struct.unpack("<I", b)[0] if b and len(b) == 4 else 0


KIND_TABLE = 0x3E41D8
print("=== kind 表 @0x3E41D8 (前 8 项) ===")
for i in range(8):
    print("  kind[%d] = 0x%X" % (i, rq(KIND_TABLE + 8 * i)))

# op22 (field16=0x3006A4E0, a3=17, 主 frame pc=64): 期望 mo 对应 trace M0in
print("\n=== op22 链探测 field16=0x3006A4E0 a3=17 ===")
f16 = 0x3006A4E0
d1 = rq(f16)
print("  *(f16)          = 0x%X" % d1)
if d1:
    d2 = rq(d1)
    print("  *(*(f16))       = 0x%X" % d2)
    if d2:
        mo3 = rq(d2 + 8 * 17)
        print("  三层: mo=*(*(f16))+8*17 = 0x%X kind=0x%X cf=0x%X" % (
            mo3, rq(mo3 + 0x58) if mo3 else 0, rq(mo3) if mo3 else 0))
    mo2 = rq(d1 + 8 * 17)
    print("  二层: mo=*(f16)+8*17    = 0x%X kind=0x%X cf=0x%X" % (
        mo2, rq(mo2 + 0x58) if mo2 else 0, rq(mo2) if mo2 else 0))
mo1 = rq(f16 + 8 * 17)
print("  一层: mo=*(f16+8*17)    = 0x%X kind=0x%X cf=0x%X" % (
    mo1, rq(mo1 + 0x58) if mo1 else 0, rq(mo1) if mo1 else 0))

# ptr-native 链探测 (0x107D2B10 run pc=500, a3=10, tb=0x3007FD90)
# x0 = f8+8 槽地址; *(x0)=h1; mo = *(h1 + 8*a3)?  还是 *( *(x0) ... )?
print("\n=== M1 方法 0x3006A3C0 头部 ===")
mo = 0x3006A3C0
print("  cnt=0x%X mo4=0x%X ibc=0x%X kind=0x%X" % (
    r32(mo), r32(mo + 4), rq(mo + 8), rq(mo + 0x58)))
