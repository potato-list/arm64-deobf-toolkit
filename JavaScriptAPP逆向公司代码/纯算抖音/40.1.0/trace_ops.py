# -*- coding: utf-8 -*-
"""追踪 VM 前 100 条指令的 pc 和 opcode。"""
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

# 猴补丁 run: 打印前 200 条
orig_handlers = vm.handlers

def make_traced_run():
    bc = vm.bc
    n = len(bc) // 48
    vm.insn_count = 0
    vm.halted = False
    while not vm.halted:
        if vm.frame.pc < 0 or vm.frame.pc >= n:
            break
        if vm.insn_count >= 200:
            break
        vm.insn_count += 1
        off = vm.frame.pc * 48
        insn = Insn(bc, off)
        h = orig_handlers.get(insn.opcode)
        if vm.insn_count <= 100 or insn.opcode == 0xF2 or not h:
            print("insn=%3d pc=%3d op=0x%03X %s" % (
                vm.insn_count, vm.frame.pc, insn.opcode,
                "OK" if h else "MISS"))
        if h is None:
            print("  HALT: missing opcode")
            break
        h(insn)

make_traced_run()
print("final: insn=%d pc=%d halted=%s" % (vm.insn_count, vm.frame.pc, vm.halted))
