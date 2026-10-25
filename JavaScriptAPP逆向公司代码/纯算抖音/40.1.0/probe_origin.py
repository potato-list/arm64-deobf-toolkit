# -*- coding: utf-8 -*-
"""探针: 找出 0xFFFFFFFFFC?????? 类坏值首次出现的指令。"""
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

RING = deque(maxlen=4000)
# 跟踪每个寄存器上次的值, 检测首次出现 0xFFFFFFFFFC?????? 的指令
prev_regs = [0] * 31
first_bad = []


def is_bad(v):
    return (v >> 32) == 0xFFFFFFFF and ((v & 0xFFFFFFFF) >> 24) == 0xFC


def hook(pc, txt):
    global prev_regs
    cur = list(it.regs[:31])
    for i in range(31):
        if is_bad(cur[i]) and not is_bad(prev_regs[i]):
            first_bad.append((len(RING), pc, txt, i, prev_regs[i], cur[i]))
    prev_regs = cur
    RING.append((pc, txt, list(cur), it.regs[30], it.sp))


it.trace_hook = hook


def run_cf_traced(cf, tag=""):
    global prev_regs
    it.sp = cf_live.STACK_TOP
    it.regs = [0] * 31
    it.regs[0] = vm.frame_base
    it.regs[30] = arm_interp.RET_MAGIC
    prev_regs = [0] * 31
    runner.calls += 1
    it._insn_count = 0
    RING.clear()
    first_bad.clear()
    try:
        return it._run(cf)
    except (InterpError, arm_interp.UnknownFunction) as e:
        print("!!! %s" % e)
        print("=== 0xFFFFFFFFFC?????? 首次出现的指令 (前 10 个) ===")
        for idx, (ringpos, pc, txt, rn, old, new) in enumerate(first_bad[:10]):
            print("  #%d ring[%d] 0x%X  %-44s x%d: 0x%X -> 0x%X" %
                  (idx, ringpos, pc, txt, rn, old, new))
            # 打印上下文
            lo = max(0, ringpos - 4)
            hi = min(len(RING), ringpos + 3)
            for j in range(lo, hi):
                p, t, r, lr, sp = RING[j]
                mark = " <==" if j == ringpos else ""
                print("      [%d] 0x%X  %-40s x%d=%X%s" %
                      (j, p, t, rn, r[rn], mark))
            print()
        raise


runner.run_cf = run_cf_traced

vm.max_insns = 2000000
try:
    vm.run()
except Exception as e:
    print("top: %r" % e)
