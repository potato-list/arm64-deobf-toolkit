# -*- coding: utf-8 -*-
"""探针: 围绕 0x187A10 dump trace, 看 x0 来源。"""
import os
import sys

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

TRACE = []


def hook(pc, txt):
    TRACE.append((pc, txt, list(it.regs[:20]), it.regs[30], it.sp))


it.trace_hook = hook


def run_cf_traced(cf, tag=""):
    it.sp = cf_live.STACK_TOP
    it.regs = [0] * 31
    it.regs[0] = vm.frame_base
    it.regs[30] = arm_interp.RET_MAGIC
    runner.calls += 1
    it._insn_count = 0
    TRACE.clear()
    try:
        return it._run(cf)
    except (InterpError, arm_interp.UnknownFunction) as e:
        print("!!! %s" % e)
        # 找 0x18790C (lsl w15, w15, #0x10) 的来源
        for i, (pc, _, _, _, _) in enumerate(TRACE):
            if pc == 0x18790C:
                print("=== 0x18790C @ trace[%d] ===" % i)
                lo = max(0, i - 30)
                hi = min(len(TRACE), i + 5)
                for j in range(lo, hi):
                    p, t, r, lr, sp = TRACE[j]
                    mark = " <==" if j == i else ""
                    print("[%d] 0x%X  %-42s x0=%X x13=%X x14=%X x15=%X x16=%X x17=%X%s" %
                          (j, p, t, r[0], r[13], r[14], r[15], r[16], r[17], mark))
                break
        # 找 0x187A10
        for i, (pc, _, _, _, _) in enumerate(TRACE):
            if pc == 0x187A10:
                print("=== 0x187A10 @ trace[%d] ===" % i)
                lo = max(0, i - 25)
                hi = min(len(TRACE), i + 5)
                for j in range(lo, hi):
                    p, t, r, lr, sp = TRACE[j]
                    mark = " <==" if j == i else ""
                    print("[%d] 0x%X  %-42s x0=%X x14=%X x15=%X x16=%X x17=%X%s" %
                          (j, p, t, r[0], r[14], r[15], r[16], r[17], mark))
                break
        raise


runner.run_cf = run_cf_traced

vm.max_insns = 2000000
try:
    vm.run()
except Exception as e:
    print("top: %r" % e)
