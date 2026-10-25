# -*- coding: utf-8 -*-
"""反汇编 sub_358E14 (native dispatch) 全函数, 弄清 M0/M1 分支的调用约定。"""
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

va, size = 0x358E14, 0x180
blob = read_va(va, size)
for ins in md.disasm(blob, va):
    print("  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
    if ins.mnemonic == "ret":
        break
