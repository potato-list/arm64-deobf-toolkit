# -*- coding: utf-8 -*-
"""聚焦 0x2AF@210 的 f16-load64 part: 记录读写的地址与值;
再对比 live CF 在堆上的写入差异。"""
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

insn210 = Insn(vm.bc, 210 * 48)
print("op2AF@210 f16=0x%X f8=0x%X" % (insn210.field16, insn210.field8))
f16op = vm._read_operand(insn210.field16)
f8op = vm._read_operand(insn210.field8)
print("f16 operand raw=%s -> byte0=%d byte1=%d hiword=%d (load64: s[%d] = *(s[%d]+0x%X))"
      % (f16op.raw.hex(), f16op.byte0, f16op.byte1, f16op.hiword,
         f16op.byte1, f16op.byte0, f16op.hiword))
print("f8  operand raw=%s -> byte0=%d byte1=%d hiword=%d (cmp s[%d] vs s[%d], off=%d)"
      % (f8op.raw.hex(), f8op.byte0, f8op.byte1, f8op.hiword,
         f8op.byte0, f8op.byte1, f8op.hiword))

# 包裹 _prim_load64: 打印 pc=210 时实际读写
_orig_load64 = XPerseusVM._prim_load64

def load64(self, op):
    r = _orig_load64(self, op)
    if self.frame.pc in (209, 210, 211, 212):
        base = self.frame.r_sec64(op.byte0)
        print("[load64@pc=%d] base=s%d=0x%X off=0x%X -> *addr=0x%X -> s%d"
              % (self.frame.pc, op.byte0, base, op.hiword,
                 self.frame.heap_read64(base + op.hiword), op.byte1))
    return r

XPerseusVM._prim_load64 = load64

# 包裹 cond_br_eq: 打印决策
_orig_br = XPerseusVM._prim_cond_br_eq

def cond_br(self, op):
    a = self.frame.r_sec64(op.byte0)
    b = self.frame.r_sec64(op.byte1)
    if 205 <= self.frame.pc <= 215:
        print("[cond_br@pc=%d] cmp s%d=0x%X vs s%d=0x%X -> %s (off=%d)"
              % (self.frame.pc, op.byte0, a, op.byte1, b,
                 "TAKEN" if a == b else "not", op.hiword))
    return _orig_br(self, op)

XPerseusVM._prim_cond_br_eq = cond_br

# 209 派发详情: live CF 是否成功
_orig_mo = XPerseusVM._dispatch_by_mo

def by_mo(self, mo, tag):
    if self.frame.pc == 209:
        print("[disp@209] mo=0x%X tag=%s" % (mo, tag))
    return _orig_mo(self, mo, tag)

XPerseusVM._dispatch_by_mo = by_mo

try:
    vm.run()
except Exception as e:
    print("!!! %r" % e)
print("halted=%s pc=%d insns=%d mismatch=%d"
      % (vm.halted, vm.frame.pc, vm.insn_count, vm.mismatch_count))
