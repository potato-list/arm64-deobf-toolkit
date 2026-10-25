# -*- coding: utf-8 -*-
"""CF 0x2D20E0 探针 v7: 在 ushl v0.2s (0x187998) 和最终 orr x16,x16,x17 (0x187A00)
抓 v0/v1/w14/w1/x16/x17, 定位 0x6540 vs 0x653C 偏差。"""
import os
import sys
import struct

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


def _rv(name):
    """读 vreg 原始 128 位 (2 x uint64)"""
    raw = it._rv(name)
    lo = raw & 0xFFFFFFFFFFFFFFFF
    hi = (raw >> 64) & 0xFFFFFFFFFFFFFFFF
    return lo, hi


def _s_lane(lo, hi, idx):
    """取 .2s lane idx 的 32 位值"""
    if idx == 0:
        return lo & 0xFFFFFFFF
    return (lo >> 32) & 0xFFFFFFFF


def _trace(pc, txt):
    if not _active[0]:
        return
    if pc == 0x187998:  # ushl v0.2s, v0.2s, v1.2s
        w14 = it.regs[14] & 0xFFFFFFFF
        v0lo, v0hi = _rv("v0")
        v1lo, v1hi = _rv("v1")
        print("=== 0x187998 ushl v0.2s, v0.2s, v1.2s ===")
        print("  w14=0x%08X" % w14)
        print("  v0.s[0]=0x%08X v0.s[1]=0x%08X"
              % (_s_lane(v0lo, v0hi, 0), _s_lane(v0lo, v0hi, 1)))
        print("  v1.s[0]=0x%08X v1.s[1]=0x%08X"
              % (_s_lane(v1lo, v1hi, 0), _s_lane(v1lo, v1hi, 1)))
        # 手算 ushl
        for lane in range(2):
            a = _s_lane(v0lo, v0hi, lane)
            b = _s_lane(v1lo, v1hi, lane)
            sb = b - (1 << 32) if b >> 31 else b
            if sb >= 0:
                r = (a << sb) & 0xFFFFFFFF if sb < 32 else 0
            else:
                amt = -sb
                r = (a >> amt) & 0xFFFFFFFF if amt < 32 else 0
            print("  lane%d: %08X << %d = %08X" % (lane, a, sb, r))
    elif pc == 0x18799C:  # uzp1 (just after ushl)
        v0lo, v0hi = _rv("v0")
        print("=== post-ushl v0: lo=0x%016X hi=0x%016X ===" % (v0lo, v0hi))
        print("  v0.s[0]=0x%08X v0.s[1]=0x%08X"
              % (_s_lane(v0lo, v0hi, 0), _s_lane(v0lo, v0hi, 1)))
    elif pc == 0x1879AC:  # fmov w1, s0
        v0lo, v0hi = _rv("v0")
        w1 = it.regs[1] & 0xFFFFFFFF
        print("=== 0x1879AC fmov w1, s0 ===")
        print("  v0.s[0]=0x%08X  w1=0x%08X"
              % (_s_lane(v0lo, v0hi, 0), w1))
    elif pc == 0x187A04:  # and x17, x16, #0xffff
        x16 = it.regs[16]
        x17 = it.regs[17]
        print("=== 0x187A04 and x17, x16, #0xffff ===")
        print("  x16=0x%016X  x17=0x%04X" % (x16, x17 & 0xFFFF))
    elif pc == 0x187A0C:  # orr x17, x0, x17
        x0 = it.regs[0]
        x17 = it.regs[17]
        print("=== 0x187A0C orr x17, x0, x17 ===")
        print("  x0=0x%016X  x17=0x%016X  result=0x%016X"
              % (x0, x17, x0 | x17))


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
