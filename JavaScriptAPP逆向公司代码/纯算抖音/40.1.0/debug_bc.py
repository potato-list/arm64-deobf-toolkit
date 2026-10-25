# -*- coding: utf-8 -*-
"""调试: 检查 pc=39 的 opcode 在运行前后是否变化。"""
import os, sys, struct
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
print("bc type=%s len=%d" % (type(bc).__name__, len(bc)))
print("pc=39 opcode=0x%03X" % Insn(bc, 39 * 48).opcode)
print("pc=39 raw bytes: %s" % bytes(bc[39*48:39*48+12]).hex())

# 手动执行前 39 条指令
vm.max_insns = 39
vm.run()
print("\nAfter run 39 insns: halted=%s pc=%d" % (vm.halted, vm.frame.pc))
print("pc=39 opcode=0x%03X" % Insn(bc, 39 * 48).opcode)
print("pc=%d opcode=0x%03X" % (vm.frame.pc, Insn(bc, vm.frame.pc * 48).opcode))
print("pc=%d raw bytes: %s" % (vm.frame.pc, bytes(bc[vm.frame.pc*48:vm.frame.pc*48+12]).hex()))
