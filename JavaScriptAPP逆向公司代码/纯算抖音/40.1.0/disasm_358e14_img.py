# -*- coding: utf-8 -*-
"""从 main_entry 内存镜像反汇编 sub_358E14 / sub_358E6C (不读 .so)。
目的: 确定 native dispatch 的确切解引用链 (x0 的用法)。"""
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
    regions.append((begin, buf))


def read_va(va, n):
    for base, buf in regions:
        if base <= va < base + len(buf):
            off = va - base
            return buf[off:off + n]
    return b""


md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

for lo, hi, tag in ((0x358E14, 0x358E6C, "sub_358E14"),
                    (0x358E6C, 0x358F20, "sub_358E6C")):
    print("=== %s 0x%X-0x%X ===" % (tag, lo, hi))
    blob = read_va(lo, hi - lo)
    for ins in md.disasm(blob, lo):
        print("  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
    print()
