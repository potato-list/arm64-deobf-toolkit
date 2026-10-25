# -*- coding: utf-8 -*-
"""反汇编 0xBD (RETURN) handler + sub_2E6694 的 M0out 尾部 + kind3/4 trampoline,
确认 M0/M1 返回时 frame.pc 的恢复语义。"""
import os, json, struct, zlib
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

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


md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

# 0xBD handler 地址
h_bd = rq(0x3E1E58 + 8 * 0xBD)
print("op 0xBD handler = 0x%X" % h_bd)
for ins in md.disasm(read_va(h_bd, 0x60), h_bd):
    print("  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
    if ins.mnemonic in ("br", "ret"):
        break

print("\n=== sub_2E6694 M0out 尾部 (0x2E66B4+) ===")
for ins in md.disasm(read_va(0x2E66B4, 0x40), 0x2E66B4):
    print("  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
    if ins.mnemonic == "ret":
        break

print("\n=== kind3 = 0x2E68B8 ===")
for ins in md.disasm(read_va(0x2E68B8, 0x60), 0x2E68B8):
    print("  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
    if ins.mnemonic == "ret":
        break

print("\n=== kind4 = 0x2E6994 ===")
for ins in md.disasm(read_va(0x2E6994, 0x60), 0x2E6994):
    print("  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
    if ins.mnemonic == "ret":
        break

print("\n=== kind2 = 0x2E67A8 (M2?) ===")
for ins in md.disasm(read_va(0x2E67A8, 0x80), 0x2E67A8):
    print("  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
    if ins.mnemonic == "ret":
        break
