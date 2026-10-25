# -*- coding: utf-8 -*-
"""插桩 live 运行: 记录 pc 380..430 窗口的 op 执行流 + native 派发 (BL pc/a3/mo/kind)。
目的: 对比 emu 派发序列 (...397, 406, 421...), 定位 live 多出的 BL pc=416 调用。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
cf_live.install(vm)
vm.populate_method_tables()
vm.stop_on_mismatch = True
vm.max_insns = 2000000

fr = vm.frame
LOG_WINDOW = (380, 432)

# --- 包裹所有 handler: 记录 op 执行 (pc 进入窗口才打印) ---
_orig_handlers = dict(vm.handlers)

def _wrap(op, h):
    def wrapped(insn):
        pc = fr.pc
        in_win = LOG_WINDOW[0] <= pc < LOG_WINDOW[1]
        if in_win:
            print("[op] pc=%-4d op=0x%04X f8=0x%X" % (pc, op, insn.field8 & 0xFFFFFFFFFFFF))
        h(insn)
        if in_win:
            print("      -> pc=%d s3=0x%X s6=0x%X s8=0x%X"
                  % (fr.pc, fr.r_sec64(3), fr.r_sec64(6), fr.r_sec64(8)))
    return wrapped

for op, h in _orig_handlers.items():
    vm.handlers[op] = _wrap(op, h)

# --- 包裹派发: 记录 BL pc / a3 / mo / kind ---
_orig_mo = XPerseusVM._dispatch_by_mo

def by_mo(self, mo, tag):
    pc = self.frame.pc
    kind = self.frame.heap_read64(mo + 0x58) if mo and mo >= 0x1000 else -1
    print("[disp] BLpc=%-4d mo=0x%X kind=%d tag=%s" % (pc, mo, kind, tag))
    return _orig_mo(self, mo, tag)

XPerseusVM._dispatch_by_mo = by_mo

_orig_nd = XPerseusVM._native_dispatch_live

def ndl(self, field16, a3, tag):
    print("[ndl ] field16=0x%X a3=%d tag=%s (BLpc=%d)" % (field16, a3, tag, self.frame.pc))
    return _orig_nd(self, field16, a3, tag)

XPerseusVM._native_dispatch_live = ndl

try:
    vm.run()
except Exception as e:
    print("!!! %r" % e)
print("halted=%s pc=%d insns=%d mismatch=%d"
      % (vm.halted, vm.frame.pc, vm.insn_count, vm.mismatch_count))
