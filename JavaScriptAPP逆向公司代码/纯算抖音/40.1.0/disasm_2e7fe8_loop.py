# -*- coding: utf-8 -*-
"""从 main_entry 内存镜像反汇编 sub_2E7FE8 主 VM 循环 (取指/PC 语义)。"""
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

lo = 0x2E7FE8
blob = read_va(lo, 0x2E81A0 - lo)
n = 0
for ins in md.disasm(blob, lo):
    m = ins.mnemonic
    o = ins.op_str
    # 只打印与 PC/取指/分支相关的行 + 前后文
    print("0x%X: %-8s %s" % (ins.address, m, o))
    n += 1
    if n > 200:
        break
