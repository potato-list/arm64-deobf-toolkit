# -*- coding: utf-8 -*-
"""CF 0x2D20E0 探针 v8: 逐条跟踪 NEON 链 (0x187998-0x1879E4),
捕获每步前后的 v0/v1/v2/v3/v4 和 w1/w2/w16, 定位 0x6540 vs 0x653C 的偏差来源。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
runner = cf_live.install(vm)
vm.populate_method_tables()
vm.stop_on_mismatch = True
vm.max_insns = 2000000

fr = vm.frame
TARGET_CF = 0x2D20E0
it = runner.interp

from collections import deque
_active = [False]

NEON_RANGE = set(range(0x187998, 0x187A10, 4))


def _vregs():
    """Dump v0-v4 as hex"""
    out = {}
    for i in range(5):
        v = it.vregs[i]
        lo = v & 0xFFFFFFFFFFFFFFFF
        hi = (v >> 64) & 0xFFFFFFFFFFFFFFFF
        s0 = v & 0xFFFFFFFF
        s1 = (v >> 32) & 0xFFFFFFFF
        s2 = (v >> 64) & 0xFFFFFFFF
        s3 = (v >> 96) & 0xFFFFFFFF
        out[i] = (s0, s1, s2, s3)
    return out


def _trace(pc, txt):
    if not _active[0]:
        return
    if pc in NEON_RANGE:
        vr = _vregs()
        print("0x%X: %-45s | v0=[%08X,%08X,%08X,%08X] v1=[%08X,%08X,%08X,%08X]"
              " v2=[%08X,%08X,%08X,%08X] v3=[%08X,%08X,%08X,%08X]"
              " v4=[%08X,%08X,%08X,%08X]"
              " | w1=%08X w2=%08X w16=%08X"
              % (pc, txt,
                 vr[0][0], vr[0][1], vr[0][2], vr[0][3],
                 vr[1][0], vr[1][1], vr[1][2], vr[1][3],
                 vr[2][0], vr[2][1], vr[2][2], vr[2][3],
                 vr[3][0], vr[3][1], vr[3][2], vr[3][3],
                 vr[4][0], vr[4][1], vr[4][2], vr[4][3],
                 it.regs[1] & 0xFFFFFFFF,
                 it.regs[2] & 0xFFFFFFFF,
                 it.regs[16] & 0xFFFFFFFF))


it.trace_hook = _trace

_orig_run_cf = cf_live.CFRunner.run_cf


def run_cf(self, cf, tag=""):
    if cf == TARGET_CF:
        _active[0] = True
        try:
            r = _orig_run_cf(self, cf, tag)
        except Exception as e:
            r = None
            print("  [CF EXC] %r" % e)
        _active[0] = False
        os._exit(0)
    return _orig_run_cf(self, cf, tag)


cf_live.CFRunner.run_cf = run_cf

try:
    vm.run()
except Exception as e:
    import traceback
    traceback.print_exc()
