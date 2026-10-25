# -*- coding: utf-8 -*-
"""从内存镜像反汇编 sub_2E66D0 (M1 trampoline) 和 sub_2E7FE8 (VM 执行入口) prolog,
弄清子 VM frame 的分配/初始化方式 (不读 so)。"""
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
md.detail = False

TARGETS = [
    ("sub_2E66D0 (M1 trampoline)", 0x2E66D0, 0x140),
    ("sub_2E7FE8 (VM run entry)", 0x2E7FE8, 0x100),
    ("sub_2E6694 (M0 in)", 0x2E6694, 0x60),
    ("sub_2E66B4 (M0 out)", 0x2E66B4, 0x60),
]

for name, va, size in TARGETS:
    blob = read_va(va, size)
    print("=== %s @0x%X ===" % (name, va))
    for ins in md.disasm(blob, va):
        print("  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
        if ins.mnemonic in ("b", "br") and ins.address > va + 0x10:
            break
    print()
