# -*- coding: utf-8 -*-
"""capstone 原文反汇编 (arm_interp 视角)。"""
import os
import sys
import capstone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
mem = vm.frame

md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_LITTLE_ENDIAN)


def dis(addr, n, tag):
    print("--- %s 0x%X ---" % (tag, addr))
    b = mem.heap_read(addr, n * 4)
    for ins in md.disasm(b, addr):
        print("  0x%X: %s %s" % (ins.address, ins.mnemonic, ins.op_str))


dis(0x3A37E8, 10, "sub_3A374C tail")
dis(0x180540, 16, "0x180540")
