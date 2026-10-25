# -*- coding: utf-8 -*-
"""探针: 全量 trace 写文件, 重点看 0x1825A0 附近 (首次写坏值到表)。"""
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
BAD_VAL = 0xFFFFFFFFFC3FBA50  # x16 at 0x1825A0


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
        # 找 0x1825A0 的位置
        target = 0x1825A0
        idx = None
        for i, (pc, _, _, _, _) in enumerate(TRACE):
            if pc == target:
                idx = i
                break
        print("!!! %s" % e)
        if idx is not None:
            print("=== 0x1825A0 @ trace[%d] ===" % idx)
            lo = max(0, idx - 15)
            hi = min(len(TRACE), idx + 5)
            for j in range(lo, hi):
                p, t, r, lr, sp = TRACE[j]
                mark = " <==" if j == idx else ""
                print("[%d] 0x%X  %-44s x14=%X x16=%X x17=%X x10=%X x11=%X%s" %
                      (j, p, t, r[14], r[16], r[17], r[10], r[11], mark))
        # 也找 0x18259C
        for key in (0x18259C, 0x186F08, 0x1898C0, 0x18A148):
            idx2 = None
            for i, (pc, _, _, _, _) in enumerate(TRACE):
                if pc == key:
                    idx2 = i
                    break
            if idx2 is not None:
                print("--- 0x%X @ trace[%d] ---" % (key, idx2))
                lo = max(0, idx2 - 6)
                hi = min(len(TRACE), idx2 + 3)
                for j in range(lo, hi):
                    p, t, r, lr, sp = TRACE[j]
                    mark = " <==" if j == idx2 else ""
                    print("  [%d] 0x%X  %-42s x14=%X x16=%X x17=%X%s" %
                          (j, p, t, r[14], r[16], r[17], mark))
        raise


runner.run_cf = run_cf_traced

vm.max_insns = 2000000
try:
    vm.run()
except Exception as e:
    print("top: %r" % e)
