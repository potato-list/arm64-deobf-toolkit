# -*- coding: utf-8 -*-
"""op22E handler 完整反汇编 (0x2F875C 起 0x40 字节)。"""
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from disasm_lib import read_va

md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

for lo, n, tag in ((0x2F875C, 0x40, "op22E full"),
                   (0x2F1380, 0x40, "op1b full (2F13AC site)")):
    print("=== %s 0x%X ===" % (tag, lo))
    blob = read_va(lo, n)
    for ins in md.disasm(blob, lo):
        print("  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
    print()
