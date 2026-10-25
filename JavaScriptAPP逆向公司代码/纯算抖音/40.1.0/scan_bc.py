# -*- coding: utf-8 -*-
"""扫描 bytecode 前 N 条指令的 opcode, 检查哪些未注册。"""
import os, sys, struct
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn

vm = XPerseusVM(HERE)
meta = vm.load_state(
    os.path.join(HERE, "vm_init_meta.json"),
    os.path.join(HERE, "vm_init_frame.bin"),
    os.path.join(HERE, "vm_init_heap.bin"),
    os.path.join(HERE, "vm_init_pointed_regions.json"),
)

bc = vm.bc
n = len(bc) // 48
print("bc insns=%d" % n)

missing = []
for pc in range(min(n, 1064)):
    insn = Insn(bc, pc * 48)
    h = vm.handlers.get(insn.opcode)
    tag = "OK" if h else "MISS"
    if not h:
        missing.append((pc, insn.opcode))
    if pc < 80 or not h:
        print("pc=%4d op=0x%03X %s" % (pc, insn.opcode, tag))

print("\n=== 未注册 opcode (前1064条) ===")
for pc, op in missing:
    print("  pc=%4d op=0x%03X" % (pc, op))
print("总计: %d 条未注册" % len(missing))
