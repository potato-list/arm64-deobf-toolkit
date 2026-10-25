# -*- coding: utf-8 -*-
"""探针: 抓跳到 0x2E2D00 的分支, 确认是哪种跳转形式。"""
import os, sys, struct, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError, UnknownFunction, MASK64

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

RING = collections.deque(maxlen=32)
HIT = [0]
_orig_exec = arm_interp.ARMInterp._exec


def exec2(self, ins, pc):
    m = ins["m"]
    RING.append("0x%X: %s" % (pc, ins["txt"]))
    if pc == 0x2E2D00 and HIT[0] < 1:
        HIT[0] += 1
        print("=== HIT 0x2E2D00 ===")
        print("  ins: %s" % ins["txt"])
        print("  cur_entry=0x%X cur_end=0x%X" % (self.cur_entry, self.cur_end))
        print("  x30=0x%X sp=0x%X" % (self.regs[30], self.sp))
        print("--- last 32 ---")
        for ev in RING:
            print("  " + ev)
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    ret = runner.run_cf(0x2D1E18, "oob")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)
