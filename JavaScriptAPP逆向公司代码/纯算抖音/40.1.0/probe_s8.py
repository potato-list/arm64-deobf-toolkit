# -*- coding: utf-8 -*-
"""逐指令追踪 s8 在 pc 70..85 区间的变化, 定位谁清了 s8。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
cf_live.install(vm)
vm.populate_method_tables()
vm.stop_on_mismatch = True
vm.max_insns = 2000000

fr = vm.frame
bc = vm.bc
n = len(bc) // 48
vm.halted = False
vm.insn_count = 0

prev8 = None
while not vm.halted and vm.insn_count < 2000000:
    pc = vm.frame.pc
    if pc < 0 or pc >= n:
        break
    insn = Insn(bc, pc * 48)
    s8_before = fr.r_sec64(8)
    h = vm.handlers.get(insn.opcode)
    if h is None:
        print("pc=%d op=0x%X 未实现" % (pc, insn.opcode))
        break
    h(insn)
    vm.insn_count += 1
    s8_after = fr.r_sec64(8)
    if 70 <= pc <= 85 or s8_before != s8_after:
        if 70 <= pc <= 85 or (prev8 is not None and s8_after != prev8):
            print("insn=%-3d pc=%-4d op=0x%-3X s8: 0x%X -> 0x%X"
                  % (vm.insn_count, pc, insn.opcode, s8_before, s8_after))
    prev8 = s8_after
    if vm.mismatch_count:
        print("=== MISMATCH 停止 ===")
        break
