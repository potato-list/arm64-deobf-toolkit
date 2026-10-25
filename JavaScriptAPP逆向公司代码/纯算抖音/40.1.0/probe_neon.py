# -*- coding: utf-8 -*-
"""探针: 检查 NEON 块 (0x187984-0x1879B0) 执行结果。"""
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

NEON_RANGE = (0x187900, 0x1879C0)
NEON_LOG = []


def hook(pc, txt):
    if NEON_RANGE[0] <= pc < NEON_RANGE[1]:
        NEON_LOG.append((pc, txt, list(it.vregs[:8])))


it.trace_hook = hook


def run_cf_traced(cf, tag=""):
    it.sp = cf_live.STACK_TOP
    it.regs = [0] * 31
    it.regs[0] = vm.frame_base
    it.regs[30] = arm_interp.RET_MAGIC
    runner.calls += 1
    it._insn_count = 0
    NEON_LOG.clear()
    try:
        return it._run(cf)
    except (InterpError, arm_interp.UnknownFunction) as e:
        print("!!! %s" % e)
        print("=== NEON 块执行 (%d 条) ===" % len(NEON_LOG))
        for pc, txt, vr in NEON_LOG:
            v0hi, v0lo = (vr[0] >> 64) & ((1 << 64) - 1), vr[0] & ((1 << 64) - 1)
            v1hi, v1lo = (vr[1] >> 64) & ((1 << 64) - 1), vr[1] & ((1 << 64) - 1)
            print("  0x%X  %-44s v0=%016X%016X v1=%016X%016X" %
                  (pc, txt, v0hi, v0lo, v1hi, v1lo))
        raise


runner.run_cf = run_cf_traced

vm.max_insns = 2000000
try:
    vm.run()
except Exception as e:
    print("top: %r" % e)
