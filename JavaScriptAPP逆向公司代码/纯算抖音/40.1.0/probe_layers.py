# -*- coding: utf-8 -*-
"""探针 v4: RUN 0x3A3688 时刻父层边界 + 关键函数 cache end。"""
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError, UnknownFunction

WATCH = 0x3A3688

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

snap = []
hits = []
_orig_run = arm_interp.ARMInterp._run


def run2(self, entry):
    if entry == WATCH and len(hits) < 2:
        hits.append((self.cur_entry, self.cur_end, self.regs[30], self.sp))
        snap.append({a: (f["insns"][0]["addr"], f["end"], len(f["insns"]))
                     for a, f in self.cache.funcs.items()
                     if a in (0x3A3650, 0x3A3688, 0x3A374C, 0x3A78D4, 0x3C6160)})
    return _orig_run(self, entry)


arm_interp.ARMInterp._run = run2

try:
    ret = runner.run_cf(0x2D1E18, "probe")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)

print("--- RUN 0x3A3688 时刻: 父层 (entry,end,x30,sp) ---")
for h in hits:
    print("  parent entry=0x%X end=0x%X x30=0x%X sp=0x%X" % h)
print("--- cache 状态 (entry: first, end, ninsns) ---")
for a, f in snap[-1].items() if snap else []:
    print("  0x%X: first=0x%X end=0x%X n=%d" % (a, f[0], f[1], f[2]))
