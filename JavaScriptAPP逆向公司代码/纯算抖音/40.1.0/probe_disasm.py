# -*- coding: utf-8 -*-
"""探针: 反汇编关键地址附近的指令, 验证 trace 文本正确。"""
import os, sys, struct, capstone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)

md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_LITTLE_ENDIAN)

def disasm_range(start, count):
    """从内存镜像读取并反汇编 count 条指令从 start 开始。"""
    raw = vm.mem.read(start, count * 4)
    for ins in md.disasm(raw, start):
        print("  0x%X: %08X  %s\t%s" % (ins.address,
              struct.unpack("<I", ins.bytes)[0], ins.mnemonic, ins.op_str))
        count -= 1
        if count <= 0:
            break

# 关键区域: 0x187880 - 0x187930
print("=== 0x187880 - 0x187930 ===")
disasm_range(0x187880, 28)

# 也看一下 0x182590 附近 (VM dispatch ADD)
print("\n=== 0x182580 - 0x1825B0 ===")
disasm_range(0x182580, 12)

# 0x1879A0 - 0x187A20
print("\n=== 0x1879A0 - 0x187A20 ===")
disasm_range(0x1879A0, 16)
