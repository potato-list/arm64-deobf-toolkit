# -*- coding: utf-8 -*-
"""检查内存镜像中的关键状态: guard byte, singleton, dispatch table."""
import os, sys, json, struct, zlib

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


def r32(va):
    b = read_va(va, 4)
    return struct.unpack("<I", b)[0] if b and len(b) == 4 else None


def r8(va):
    b = read_va(va, 1)
    return b[0] if b else None


print("=== 关键状态检查 ===")

# 1. Guard byte at 0x46AC70
gb = r8(0x46AC70)
print("byte_46AC70 (guard) = 0x%02X" % (gb or 0))

# 2. Singleton object at 0x46AC78 (first 64 bytes)
print("\nunk_46AC78 (singleton, first 64 bytes):")
if read_va(0x46AC78, 64):
    for i in range(0, 64, 16):
        b = read_va(0x46AC78 + i, 16)
        words = " ".join("%08x" % w for w in
                         (int.from_bytes(b[j:j + 4], "little") for j in range(0, 16, 4)))
        print("  0x%X: %s" % (0x46AC78 + i, words))
else:
    print("  <not in memory image>")

# 3. off_3F2968 (dispatch table base pointer)
tb = rq(0x3F2968)
print("\noff_3F2968 (table base ptr) = 0x%X" % (tb or 0))
if tb:
    # Check first few table entries
    print("  table entries at base:")
    for i in range(8):
        v = rq(tb + i * 8)
        if v is not None:
            print("    [%d] @0x%X = 0x%X" % (i, tb + i * 8, v))

# 4. Check static data at 0x3D0AE0 (the table address from probe)
print("\ntable @0x3D0AE0 (from probe):")
for i in range(8):
    v = rq(0x3D0AE0 + (i - 4) * 8)
    if v is not None:
        print("  [0x3D0AE0 + %d] = 0x%X" % ((i - 4) * 8, v))

# 5. unk_128AB7 (the seed data for memcpy)
print("\nunk_128AB7 + 0xB0 (dest[22] static):")
v22 = rq(0x128AB7 + 0xB0)
v23 = rq(0x128AB7 + 0xB8)
print("  dest[22] static = 0x%016X" % (v22 or 0))
print("  dest[23] static = 0x%016X" % (v23 or 0))
