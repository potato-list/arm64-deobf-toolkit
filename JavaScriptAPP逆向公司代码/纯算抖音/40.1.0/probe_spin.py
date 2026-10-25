# -*- coding: utf-8 -*-
"""探针: 定位 CF 执行中的死循环 (pc 直方图)。"""
import os
import sys
from collections import Counter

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

HIST = Counter()
TAIL = []
_orig_exec = arm_interp.ARMInterp._exec


def exec2(self, ins, pc):
    HIST[pc >> 4] += 1
    TAIL.append(pc)
    if len(TAIL) > 64:
        TAIL.pop(0)
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2

try:
    ret = runner.run_cf(0x2D1E18, "spin")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)

print("--- pc 热点 (>>4 粒度, top 20) ---")
for base, n in HIST.most_common(20):
    print("  0x%X000: %d" % (base, n))
print("--- 最后 64 个 pc ---")
print(" ".join("%X" % p for p in TAIL))
