# -*- coding: utf-8 -*-
"""收集所有缺失 opcode: 跳过未实现的 (pc+=1) 而非 halt。"""
import os, sys, struct
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn, MASK32

vm = XPerseusVM(HERE)
meta = vm.load_state(
    os.path.join(HERE, "vm_init_meta.json"),
    os.path.join(HERE, "vm_init_frame.bin"),
    os.path.join(HERE, "vm_init_heap.bin"),
    os.path.join(HERE, "vm_init_pointed_regions.json"),
)

missing = Counter()

# 猴补丁 _exec_compound: 缺 recipe 时 pc+=1 而非 halt
_orig_exec = XPerseusVM._exec_compound

def _patched_exec(self, insn):
    recipe = self.POINTER_MODE_RECIPES.get(insn.opcode)
    if recipe is None:
        missing[insn.opcode] += 1
        self.frame.pc = (self.frame.pc + 1) & MASK32
        return
    _orig_exec(self, insn)

XPerseusVM._exec_compound = _patched_exec

# 猴补丁 run: 缺 handler 时 pc+=1 而非 halt
def patched_run(self):
    bc = self.bc
    n = len(bc) // 48
    self.insn_count = 0
    while not self.halted:
        if self.frame.pc < 0 or self.frame.pc >= n:
            break
        if self.insn_count >= self.max_insns:
            print("[VM] 超过最大指令数 %d" % self.max_insns)
            break
        self.insn_count += 1
        off = self.frame.pc * 48
        insn = Insn(bc, off)
        h = self.handlers.get(insn.opcode)
        if h is None:
            missing[insn.opcode] += 1
            self.frame.pc += 1
            continue
        h(insn)
    print("=== 缺失 opcode 统计 ===")
    for op, cnt in missing.most_common():
        print("  op=0x%03X x%d" % (op, cnt))
    print("总缺失 opcode 种类: %d" % len(missing))
    print("总指令数: %d, halt=%s, pc=%d" % (self.insn_count, self.halted, self.frame.pc))

vm.run = lambda: patched_run(vm)
vm.max_insns = 5000000
vm.run()
