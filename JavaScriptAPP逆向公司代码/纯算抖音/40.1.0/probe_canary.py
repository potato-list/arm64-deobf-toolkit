# -*- coding: utf-8 -*-
"""探针: 反汇编 CF 0x2D1E18 的 canary 相关指令。"""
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

# CF 0x2D1E18 (op22 失败的函数)
print("\n>>> CF 0x2D1E18 前 80 条:")
disasm_range(0x2D1E18, 80, "CF 0x2D1E18 prologue+body")

# 搜索 mrs tpidr_el0 模式: d53bd040 (mrs x0, tpidr_el0) .. d53bd05f (mrs x31)
# canary ldr: 0x28 offset
print("\n>>> 在 0x2D1E18..0x2D2200 搜索 mrs/tpidr 指令:")
for addr in range(0x2D1E18, 0x2D2200, 4):
    try:
        raw = vm.frame.heap_read(addr, 4)
    except Exception:
        continue
    w = struct.unpack("<I", raw)[0]
    # mrs X?, tpidr_el0 = 0xD53BD040 | (Rt << 0)
    if (w & 0xFFFFFFE0) == 0xD53BD040:
        rt = w & 0x1F
        print("  0x%X: %08X  mrs x%d, tpidr_el0" % (addr, w, rt))
    # mrs X?, nzcv = 0xD53B4200 | (Rt << 0)
    if (w & 0xFFFFFFE0) == 0xD53B4200:
        rt = w & 0x1F
        print("  0x%X: %08X  mrs x%d, nzcv" % (addr, w, rt))

print("\n>>> 搜索 __stack_chk_fail 调用 (bl):")
for addr in range(0x2D1E18, 0x2D2200, 4):
    try:
        raw = vm.frame.heap_read(addr, 4)
    except Exception:
        continue
    w = struct.unpack("<I", raw)[0]
    if (w & 0xFC000000) == 0x94000000:  # bl
        off = w & 0x03FFFFFF
        if off & 0x02000000:
            off |= 0xFC000000
            off = -(0x1000000 - (off & 0x1FFFFFF))
        tgt = (addr + (off << 2)) & 0xFFFFFFFF
        # 看是否跳到 shim 区
        if 0x70000000 <= tgt < 0x70010000:
            print("  0x%X: bl 0x%X (shim)" % (addr, tgt))

print("\n>>> TLS canary (0x20000028) 当前值:")
try:
    cv = struct.unpack("<Q", vm.frame.heap_read(0x20000028, 8))[0]
    print("  TLS[0x28] = 0x%016X" % cv)
except Exception as e:
    print("  read err: %s" % e)

print("\n>>> scratch 0x48000CD8 (x19+0x28 被改后读的位置) 当前值:")
try:
    cv = struct.unpack("<Q", vm.frame.heap_read(0x48000CD8, 8))[0]
    print("  scratch[0x48000CD8] = 0x%016X" % cv)
except Exception as e:
    print("  read err: %s" % e)
