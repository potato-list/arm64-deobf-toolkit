# -*- coding: utf-8 -*-
"""探针: 跟踪 SVC trampoline (0x28FEF0+) 到崩溃的指令流。"""
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError, UnknownFunction

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

EV = deque(maxlen=30000)
ARMED = [False]
_orig_exec = arm_interp.ARMInterp._exec


def exec2(self, ins, pc):
    if not ARMED[0] and 0x28FEF0 <= pc <= 0x28FF40:
        ARMED[0] = True
    if ARMED[0]:
        EV.append((pc, ins["txt"], "x30=0x%X" % self.regs[30], "sp=0x%X" % self.sp))
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    ret = runner.run_cf(0x2D1E18, "svcprobe")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)

print("--- 最后 120 条 ---")
for ev in list(EV)[-120:]:
    print("  " + " ".join(str(x) for x in ev))
