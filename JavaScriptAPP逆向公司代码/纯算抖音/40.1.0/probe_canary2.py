# -*- coding: utf-8 -*-
"""探针: 反汇编 0x3C6040 (实际 canary 失败函数) 的 canary 机制。"""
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

# 0x3C6040 前 120 条 (cur_entry=0x3C6040, cur_end=0x3CE040, 范围 0x800 = 512 条)
print("\n>>> 0x3C6040 前 120 条 (canary 失败函数):")
disasm_range(0x3C6040, 120, "0x3C6040 prologue+body")

# 搜索 0x3C6040..0x3CE040 范围内的 mrs tpidr_el0 和 stack_chk_fail
print("\n>>> 搜索 0x3C6040..0x3CE040 范围内的 mrs/stack_chk_fail:")
for addr in range(0x3C6040, 0x3CE040, 4):
    try:
        raw = vm.frame.heap_read(addr, 4)
    except Exception:
        continue
    w = struct.unpack("<I", raw)[0]
    # mrs X?, tpidr_el0
    if (w & 0xFFFFFFE0) == 0xD53BD040:
        rt = w & 0x1F
        print("  0x%X: %08X  mrs x%d, tpidr_el0" % (addr, w, rt))
    # bl 指令跳到 shim 区
    if (w & 0xFC000000) == 0x94000000:
        off = w & 0x03FFFFFF
        if off & 0x02000000:
            off = off - 0x04000000
        tgt = (addr + (off << 2)) & 0xFFFFFFFF
        if 0x70000000 <= tgt < 0x70010000:
            print("  0x%X: bl 0x%X (shim)" % (addr, tgt))

# 也要搜 0x28 偏移的 ldr (canary 读取)
print("\n>>> 0x3C6040..0x3CE040 内 ldr [xN, #0x28]:")
for addr in range(0x3C6040, 0x3CE040, 4):
    try:
        raw = vm.frame.heap_read(addr, 4)
    except Exception:
        continue
    w = struct.unpack("<I", raw)[0]
    # ldr xN, [xM, #0x28]: 0xF940XXXX with imm12=0x28>>3=5 => 0xF9400280|(5<<10)
    # 0b1111_1001_01_0_imm12 Rn Rt  = F940 + (5<<10) + (Rn<<5) + Rt
    # imm12 = 0x28/8 = 5
    base = 0xF9400000 | (5 << 10)
    if (w & 0xFFC003E0) == (base & 0xFFC003E0):  # match opc+imm12+Rn, any Rt
        rt = w & 0x1F
        rn = (w >> 5) & 0x1F
        print("  0x%X: %08X  ldr x%d, [x%d, #0x28]" % (addr, w, rt, rn))
