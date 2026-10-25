# -*- coding: utf-8 -*-
"""解码 main bc pc=74..84 的指令 + 操作数, 定位 slot8=0x3006A590 的写入者。"""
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
    return struct.unpack("<Q", b)[0] if b and len(b) == 8 else None


X25 = 0x3E1E58
BC = int(manifest["bc_base"], 0)  # 0x30061EE0


def insn_at(pc):
    raw = read_va(BC + pc * 48, 48)
    op = struct.unpack_from("<H", raw, 0)[0]
    f8 = struct.unpack_from("<Q", raw, 8)[0]
    f16 = struct.unpack_from("<Q", raw, 16)[0]
    f24 = struct.unpack_from("<Q", raw, 24)[0]
    f32 = struct.unpack_from("<Q", raw, 32)[0]
    return op, f8, f16, f24, f32, raw


def op_at(addr, n=16):
    return read_va(addr, n)


for pc in range(74, 85):
    op, f8, f16, f24, f32, raw = insn_at(pc)
    h = rq(X25 + 8 * op)
    print("pc=%-4d op=0x%03X handler=0x%X f8=0x%X f16=0x%X f24=0x%X f32=0x%X"
          % (pc, op, h or 0, f8, f16, f24, f32))
    # native operand 前 16 字节
    if f8:
        ob = op_at(f8)
        if ob:
            a3 = ob[0]
            tb = struct.unpack_from("<Q", ob, 8)[0] if len(ob) >= 16 else 0
            print("      f8op: a3=%d tb=0x%X raw=%s" % (a3, tb, ob.hex()))
