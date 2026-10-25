# -*- coding: utf-8 -*-
"""读取 op22E@pc=78 的 f16 操作数, 确定 load64 的 byte0/byte1/hiword。"""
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

# pc=78 op22E: f8=0x30062DE8, f16=0x30062DB8
# f16 operand (4 bytes at 0x30062DB8)
f16_ptr = 0x30062DB8
f8_ptr = 0x30062DE8

ob = read_va(f16_ptr, 4)
print("f16 operand @0x%X: %s" % (f16_ptr, ob.hex() if ob else "MISSING"))
if ob:
    byte0 = ob[0]
    byte1 = ob[1]
    hiword = struct.unpack_from("<h", ob, 2)[0]
    print("  byte0=%d byte1=%d hiword=%d (0x%X)" % (byte0, byte1, hiword, hiword & 0xFFFF))

# f8 operand (16 bytes at 0x30062DE8)
ob8 = read_va(f8_ptr, 16)
print("f8 operand @0x%X: %s" % (f8_ptr, ob8.hex() if ob8 else "MISSING"))
if ob8:
    a3 = ob8[0]
    tb = struct.unpack_from("<Q", ob8, 8)[0]
    print("  a3=%d tb=0x%X" % (a3, tb))

# 查看 load64 目标: sec64_a[byte0] 的值 + hiword -> 读出的值
# 从 trace 知 :80 之前 slot6=0x3006a560, slot8=0x3006a590
# 如果 byte0=6, byte1=8, 那么读 *(u64*)(0x3006A560 + hiword)
if ob:
    src_val = 0x3006A560  # slot6 value from trace
    addr = src_val + hiword
    val = rq(addr)
    print("  load64: *(u64*)(sec64_a[%d]=0x%X + %d) = *(0x%X) = 0x%X" % (byte0, src_val, hiword, addr, val if val else 0))
    # 也试 slot8 作为 src
    src8 = 0x3006A590
    addr2 = src8 + hiword
    val2 = rq(addr2)
    print("  load64 (if src=8): *(u64*)(0x%X + %d) = *(0x%X) = 0x%X" % (src8, hiword, addr2, val2 if val2 else 0))
