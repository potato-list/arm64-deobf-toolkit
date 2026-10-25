# -*- coding: utf-8 -*-
"""全 bc 扫描: 找 (a3=23, tb=0x3006A4E0) 的 compound, 按 delta 算 pre;
顺带 dump live 可能走的 418 上下文 (405-420 全 compound)。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=False)
fr = vm.frame
bc = vm.bc
n = len(bc) // 48
REC = vm.POINTER_MODE_RECIPES

print("=== 全 bc: f8 操作数 a3=23 且 tb=0x3006A4E0 的 compound ===")
for pc in range(n):
    insn = Insn(bc, pc * 48)
    rec = REC.get(insn.opcode)
    if not rec or "native_call" not in [p[1] for p in rec[1]]:
        continue
    f8 = insn.field8
    if not f8 or f8 <= 0x1000:
        continue
    raw = fr.heap_read(f8, 16)
    a3 = raw[0]
    tb = int.from_bytes(raw[8:16], "little")
    if a3 == 23 and tb == 0x3006A4E0:
        delta = rec[0]
        print("pc=%-4d op=0x%04X delta=%d pre=%d (a3=23)"
              % (pc, insn.opcode, delta, pc + delta - 1))

print()
print("=== pc 405-420 所有指令 ===")
for pc in range(405, 421):
    insn = Insn(bc, pc * 48)
    rec = REC.get(insn.opcode)
    tag = ""
    if rec:
        tag = "compound delta=%d pre=%d %s" % (
            rec[0], pc + rec[0] - 1, [p[1] for p in rec[1]])
    print("pc=%-4d op=0x%04X f8=0x%-10X f16=0x%-10X %s"
          % (pc, insn.opcode, insn.field8, insn.field16, tag))
