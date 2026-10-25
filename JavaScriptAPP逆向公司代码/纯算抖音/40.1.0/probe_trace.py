# -*- coding: utf-8 -*-
"""探针: 抓 0x2D1E18 崩溃前的最后 N 条指令 (环形缓冲)。"""
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

RING = deque(maxlen=40)


def hook(pc, txt):
    RING.append((pc, txt, list(it.regs[:16]), it.regs[30], it.sp))


it.trace_hook = hook

# 覆盖 run_cf: 用带 trace 的 interp
orig_run = runner.run_cf


def run_cf_traced(cf, tag=""):
    it.sp = cf_live.STACK_TOP
    it.regs = [0] * 31
    it.regs[0] = vm.frame_base
    it.regs[30] = arm_interp.RET_MAGIC
    runner.calls += 1
    it._insn_count = 0
    RING.clear()
    try:
        return it._run(cf)
    except (InterpError, arm_interp.UnknownFunction) as e:
        print("!!! %s" % e)
        print("--- 崩溃前最后 %d 条 ---" % len(RING))
        for pc, txt, r, lr, sp in RING:
            try:
                print("  0x%X  %-44s x0=%X x1=%X x8=%X x9=%X lr=%X sp=%X" %
                      (pc, txt, r[0], r[1], r[8], r[9], lr, sp))
            except Exception:
                print("  0x%X  %s" % (pc, txt))
        raise


runner.run_cf = run_cf_traced
runner.interp = it

vm.max_insns = 2000000
try:
    vm.run()
except Exception as e:
    print("top: %r" % e)
