# -*- coding: utf-8 -*-
"""验证 live 派发语义: op22 单/双解引用, op22E 操作数结构。"""
import os, sys, json, struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zlib

with open(os.path.join(HERE, "main_entry", "manifest.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)

heap = {}
for r in manifest["regions"]:
    begin = int(r["begin"], 0)
    blob = zlib.decompress(open(os.path.join(HERE, "main_entry", r["file"]), "rb").read())
    heap[begin] = blob


def _find(a):
    for base in sorted(heap):
        buf = heap[base]
        if base <= a < base + len(buf):
            return base, buf
    return None, None


def rq(a):
    base, buf = _find(a)
    if base is None:
        return None
    return struct.unpack_from("<Q", buf, a - base)[0]


def r32(a):
    base, buf = _find(a)
    if base is None:
        return None
    return struct.unpack_from("<I", buf, a - base)[0]


def r8(a):
    base, buf = _find(a)
    if base is None:
        return None
    return buf[a - base]


def r16(a):
    base, buf = _find(a)
    if base is None:
        return None
    return struct.unpack_from("<H", buf, a - base)[0]


TB = 0x3006A4E0
print("=== 表内容 (单解引用: mo = *(TB + 8*a3)) ===")
# (pc, a3, emu_mo) 来自 trace M0in
cases = [(64, 17, 0x300467A0), (77, 47, 0x3004B070), (80, 48, 0x3004B140),
         (107, 52, 0x3004B480), (209, 56, 0x3004B7C0), (220, 57, 0x3004B890),
         (225, 9, 0x30046120), (311, 65, 0x30061E60)]
for pc, a3, emu_mo in cases:
    mo1 = rq(TB + 8 * a3)
    tb2 = rq(TB)
    mo2 = rq(tb2 + 8 * a3) if tb2 and tb2 >= 0x1000 else None
    ok1 = "OK " if mo1 == emu_mo else "BAD"
    k1 = rq(mo1 + 0x58) if mo1 and mo1 >= 0x1000 else None
    print("pc=%-4d a3=%-3d single mo=0x%X %s kind=%s | emu=0x%X | double tb2=0x%s mo2=0x%s"
          % (pc, a3, mo1 or 0, ok1, k1, emu_mo,
             ("0x%X" % tb2) if tb2 else "None", ("0x%X" % mo2) if mo2 else "None"))

print()
print("=== op22E@78 操作数结构 ===")
f8, f16 = 0x30062DE8, 0x30062DB8
print("a3=*(u32*)f8        = %d (emu=48)" % (r32(f8) or 0))
print("tb=*(u64*)(f8+8)    = 0x%X (emu=0x3006A4E0)" % (rq(f8 + 8) or 0))
A, B, off = r8(f16), r8(f16 + 1), r16(f16 + 2)
print("op16@f16: A=%d B=%d off=%d" % (A, B, off))
# op22E@75 (M1 子程序): f8=0x3004CD88 f16=0x3004CD58
f8b, f16b = 0x3004CD88, 0x3004CD58
print("op22E@75: a3=%d tb=0x%X A=%d B=%d off=%d" % (
    r32(f8b) or 0, rq(f8b + 8) or 0, r8(f16b), r8(f16b + 1), r16(f16b + 2)))

print()
print("=== 主字节码槽 76-82 (ibc=0x30061EE0) ===")
IBC = 0x30061EE0
for pc in range(76, 83):
    a = IBC + pc * 48
    op = r16(a)
    b0, b1, hb, h3 = r8(a + 8), r8(a + 9), r8(a + 10), r8(a + 11)
    f8v = r32(a + 8)
    f16v = rq(a + 16)
    f24v = rq(a + 24)
    print("pc=%-3d op=0x%04X b0=%-3d b1=%-3d hb=%-3d f8=0x%X f16=0x%X f24=0x%X"
          % (pc, op, b0, b1, hb, f8v, f16v, f24v))

print()
print("=== Program B (ibc=0x3004BF10) mo=0x30061E60 ===")
mo_b = 0x30061E60
cnt_b = r32(mo_b)
ibc_b = rq(mo_b + 8)
print("cnt=%d ibc=0x%X" % (cnt_b, ibc_b))
print("B 槽 73-77:")
for pc in range(73, 78):
    a = ibc_b + pc * 48
    op = r16(a)
    f8v = r32(a + 8)
    f16v = rq(a + 16)
    print("pc=%-3d op=0x%04X f8=0x%X f16=0x%X" % (pc, op, f8v, f16v))
