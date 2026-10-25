# -*- coding: utf-8 -*-
"""诊断: 纯算 VM 在 pc=9 op=0x250 空转的根因。trace 前 60 条 + pc=9 前后细节。"""
import os, sys, struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn

vm = XPerseusVM(HERE)
vm.load_state(
    os.path.join(HERE, "vm_init_meta.json"),
    os.path.join(HERE, "vm_init_frame.bin"),
    os.path.join(HERE, "vm_init_heap.bin"),
    os.path.join(HERE, "vm_init_pointed_regions.json"),
)
vm.max_insns = 60

# pc=9 指令详情
ins9 = Insn(vm.bc, 9 * 48)
print("insn[9]: opcode=0x%X byte0=%d byte1=%d hiword=0x%X ptr_mode=%s" %
      (ins9.opcode, ins9.byte0, ins9.byte1, ins9.hiword, ins9.is_pointer_mode))
print("  field8=0x%X field16=0x%X field24=0x%X field32=0x%X field40=0x%X" %
      (ins9.field8, ins9.field16, ins9.field24, ins9.field32, ins9.field40))
print("  recipe:", vm.POINTER_MODE_RECIPES.get(ins9.opcode))
print("  frame[0](save_slot)=%d  sec64_a[3]=0x%X" %
      (vm.frame.frame_mem[0], vm.frame.r_sec64(3)))

# f8/f16 operand 内容
for fname, fval in (("field8", ins9.field8), ("field16", ins9.field16)):
    op = vm._read_operand(fval)
    print("  operand@%s 0x%X: raw=%s byte0=%d byte1=%d hiword=0x%X" %
          (fname, fval, op.raw.hex(), op.byte0, op.byte1, op.hiword))

# 前后指令
for pc in range(0, 16):
    ins = Insn(vm.bc, pc * 48)
    print("insn[%2d] op=0x%04X f8=0x%X f16=0x%X" %
          (pc, ins.opcode, ins.field8, ins.field16))

# 短跑 trace
trace = []
orig_exec = XPerseusVM._exec_compound
orig_h = {}
for op, h in vm.handlers.items():
    orig_h[op] = h

def wrap(op, h):
    def w(insn, _h=h, _op=op):
        before = vm.frame.pc
        _h(insn)
        after = vm.frame.pc
        if len(trace) < 60:
            trace.append((before, _op, after))
    return w

vm.handlers = {op: wrap(op, h) for op, h in orig_h.items()}
vm.run()
print("\n--- trace (before_pc, op, after_pc) ---")
for i, (b, op, a) in enumerate(trace):
    print("[%2d] pc=%d op=0x%04X -> pc=%d" % (i, b, op, a))
