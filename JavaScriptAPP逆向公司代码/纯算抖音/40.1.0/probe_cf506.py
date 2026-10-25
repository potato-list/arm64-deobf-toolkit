# -*- coding: utf-8 -*-
"""定向探针: pc=506 的 CF 0x2D20E0 (内层 VM 0x1816FC 出口跳 0x48000DF0 -> udf)。
抓 dispatch 到 0x48000DF0 时刻的全部寄存器 + 栈, 定位垃圾指针来源。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp as _ai

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
runner = cf_live.install(vm)
vm.populate_method_tables()
vm.stop_on_mismatch = True
vm.max_insns = 2000000

fr = vm.frame
TARGET_CF = 0x2D20E0          # pc=506 M0 CF
it = runner.interp

from collections import deque
_tail = deque(maxlen=120)
_orig_trace = it.trace_hook


def _trace(pc, txt):
    _tail.append((pc, txt))
    if _orig_trace is not None:
        _orig_trace(pc, txt)


it.trace_hook = _trace

_orig_dispatch = it.dispatch


def _dispatch(tgt, interp, is_tail):
    if tgt == 0x48000DF0:
        print("=== dispatch -> 0x48000DF0 (tail=%s) insn=%d depth=%d cur=0x%X"
              % (is_tail, it._insn_count, it.depth, it.cur_entry))
        for i in range(0, 31, 4):
            row = " ".join("x%d=0x%X" % (j, interp.regs[j])
                           for j in range(i, min(i + 4, 31)))
            print("   " + row)
        print("   sp=0x%X x29=0x%X x30=0x%X" % (interp.sp, interp.regs[29],
                                                interp.regs[30]))
        # 栈顶 0x80 字节
        try:
            lo = (interp.sp - 0x40) & ~7
            for a in range(lo, interp.sp + 0x40, 8):
                v = int.from_bytes(fr.heap_read(a, 8), "little")
                mark = ""
                if v == 0x48000DF0:
                    mark = "   <== TARGET"
                elif 0x40000 <= v < 0x470000:
                    mark = "   (so)"
                elif 0x48000000 <= v < 0x49000000:
                    mark = "   (stack)"
                elif 0x30000000 <= v < 0x31000000:
                    mark = "   (heap)"
                print("   [sp%+#6x] 0x%08X: 0x%016X%s"
                      % (a - interp.sp, a, v, mark))
        except Exception as e:
            print("   stack dump fail: %r" % e)
    return _orig_dispatch(tgt, interp, is_tail)


it.dispatch = _dispatch

_orig_run_cf = cf_live.CFRunner.run_cf
_done = [False]


def run_cf(self, cf, tag=""):
    if cf == TARGET_CF and not _done[0]:
        _done[0] = True
        _tail.clear()
        try:
            r = _orig_run_cf(self, cf, tag)
        except Exception as e:
            r = None
            print("  [CF EXC] %r" % e)
        print("[CF 0x%X %s] ret=%s insns=%d"
              % (cf, tag, r, self.interp._insn_count))
        print("  last insns:")
        for pc, txt in list(_tail)[-60:]:
            print("   0x%X: %s" % (pc, txt))
        # 不再继续跑, 单次定向即可
        os._exit(0)
    return _orig_run_cf(self, cf, tag)


cf_live.CFRunner.run_cf = run_cf

try:
    vm.run()
except Exception as e:
    import traceback
    traceback.print_exc()
