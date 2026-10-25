# -*- coding: utf-8 -*-
"""探针: 找设置 x30=0x2E2D00 的指令, 以及 ret 时 cur_entry/cur_end 状态。"""
import os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError, UnknownFunction, MASK64, RET_MAGIC

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

RING = collections.deque(maxlen=64)
HIT = [0]
_orig_exec = arm_interp.ARMInterp._exec


def exec2(self, ins, pc):
    m = ins["m"]
    RING.append((pc, ins["txt"], self.regs[30], self.cur_entry, self.cur_end))
    # Track when x30 becomes 0x2E2D00
    if m in ("ret", "br") and HIT[0] < 1:
        tgt = self.regs[30] if m == "ret" else self._r(ins["ops"][0][1])
        if tgt == 0x2E2D00:
            HIT[0] += 1
            print("=== TARGET 0x2E2D00 via %s @0x%X ===" % (m, pc))
            print("  ins: %s" % ins["txt"])
            print("  cur_entry=0x%X cur_end=0x%X" % (self.cur_entry, self.cur_end))
            print("  x30=0x%X sp=0x%X depth=%d" % (self.regs[30], self.sp, self.depth))
            print("--- last 64 ---")
            for ev in RING:
                print("  0x%X: %s  x30=0x%X entry=0x%X end=0x%X" % ev)
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    ret = runner.run_cf(0x2D1E18, "rettrace")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)
