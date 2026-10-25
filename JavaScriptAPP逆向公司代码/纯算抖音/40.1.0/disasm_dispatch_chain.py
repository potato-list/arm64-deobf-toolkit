# -*- coding: utf-8 -*-
"""从镜像反汇编 op22 handler (0x2E87B4) 和 sub_2E6694, 确定真实 mo 解析链。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from disasm_lib import read_va

md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

for lo, hi, tag in ((0x2E8760, 0x2E8830, "op22 handler (2E87B4/2E87C4)"),
                    (0x2E6640, 0x2E66F0, "sub_2E6694 (M0 dispatcher)")):
    print("=== %s 0x%X-0x%X ===" % (tag, lo, hi))
    blob = read_va(lo, hi - lo)
    for ins in md.disasm(blob, lo):
        print("  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
    print()
