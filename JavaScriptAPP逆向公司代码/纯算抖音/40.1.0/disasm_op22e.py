# -*- coding: utf-8 -*-
"""反汇编 op22E (0x2F875C) 与 op159 (0x2F137C) handler 完整 ASM。"""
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


md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

for name, va, size in [
    ("op22E handler", 0x2F875C, 0xC0),
    ("op159 handler", 0x2F137C, 0xC0),
]:
    print("=== %s @0x%X ===" % (name, va))
    for ins in md.disasm(read_va(va, size), va):
        mark = "   <<< BL 358E14" if ins.mnemonic == "bl" and "0x358e14" in ins.op_str else ""
        print("  0x%X: %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
        if ins.mnemonic in ("br", "ret") and ins.address > va + 0x20:
            break
    print()
