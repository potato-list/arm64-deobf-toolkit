# -*- coding: utf-8 -*-
"""追踪 insns 0-45: 谁写了 s10/s11/s12 (首个分歧源)。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn
import cf_live

WATCH = (10, 11, 12, 5, 6, 9)

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
cf_live.install(vm)
vm.populate_method_tables()
vm.max_insns = 100

fr = vm.frame
bc = vm.bc
n = len(bc) // 48
vm.halted = False
vm.insn_count = 0

# 初始槽值 (frame dump)
print("=== 初始槽值 (frame dump) ===")
for s in WATCH:
    print("  s%d = 0x%X" % (s, fr.r_sec64(s)))

print("\n=== 逐指令追踪 (写 WATCH 槽) ===")
while not vm.halted and vm.insn_count < 100:
    pc = vm.frame.pc
    if pc < 0 or pc >= n:
        break
    insn = Insn(bc, pc * 48)
    before = {s: fr.r_sec64(s) for s in WATCH}
    h = vm.handlers.get(insn.opcode)
    if h is None:
        print("pc=%d op=0x%X 未实现" % (pc, insn.opcode))
        break
    h(insn)
    vm.insn_count += 1
    changed = [(s, before[s], fr.r_sec64(s)) for s in WATCH
               if before[s] != fr.r_sec64(s)]
    if changed:
        det = "; ".join("s%d: 0x%X->0x%X" % c for c in changed)
        print("insn=%-3d pc=%-4d op=0x%-4X b0=%-3d b1=%-3d hb=%-3d hw=%-6d f8=0x%08X f16=0x%X | %s"
              % (vm.insn_count, pc, insn.opcode, insn.byte0, insn.byte1,
                 insn.hibyte, insn.hiword, insn.field8, insn.field16, det))
