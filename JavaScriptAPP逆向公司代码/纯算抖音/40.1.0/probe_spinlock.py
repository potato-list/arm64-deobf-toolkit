# -*- coding: utf-8 -*-
"""探针: 反汇编 0x281C00-0x281D00 看完整函数。"""
import os
import sys
import struct
import capstone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)

md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_LITTLE_ENDIAN)
md.detail = False

def disasm_range(start, count, label=""):
    if label:
        print("=== %s ===" % label)
    try:
        raw = vm.frame.heap_read(start, count * 4)
    except Exception as e:
        print("  read err: %s" % e)
        return
    for ins in md.disasm(raw, start):
        print("  0x%X: %08X  %s\t%s" % (ins.address,
              struct.unpack("<I", ins.bytes)[0], ins.mnemonic, ins.op_str))
        count -= 1
        if count <= 0:
            break

disasm_range(0x281C00, 50, "0x281C00-0x281CC8 (spinlock 函数)")

# 看 x0 指向什么 (frame_base+0x138)
print("\n>>> x0 (frame_base) 当前值: 0x%X" % vm.frame_base)
print(">>> [x0+0x138] = [0x%X]:" % (vm.frame_base + 0x138))
try:
    v = struct.unpack("<I", vm.frame.heap_read(vm.frame_base + 0x138, 4))[0]
    print("  = 0x%X (spinlock 在等这个变非零?)" % v)
except Exception as e:
    print("  read err: %s" % e)
