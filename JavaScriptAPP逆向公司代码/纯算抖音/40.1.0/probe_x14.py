# -*- coding: utf-8 -*-
"""探针: 跟踪 x14 的写入, 找出 0xFFFFFFFFFC281C24 的来源。"""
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

RING = deque(maxlen=2000)


def hook(pc, txt):
    RING.append((pc, txt, list(it.regs[:30]), it.regs[30], it.sp))


it.trace_hook = hook

BAD = 0xFFFFFFFFFC281C24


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
        # 找到第一次 x14 变成 BAD 的位置
        for i, (pc, txt, r, lr, sp) in enumerate(RING):
            x14 = r[14]
            prev = RING[i - 1][2][14] if i > 0 else 0
            if x14 == BAD and prev != BAD:
                print("=== x14 首次变为 0x%X @ ring[%d] 0x%X ===" % (BAD, i, pc))
                print("  指令: %s" % txt)
                print("  上下文 (前后各 8 条):")
                lo = max(0, i - 8)
                hi = min(len(RING), i + 8)
                for j in range(lo, hi):
                    p, t, rr, l, s = RING[j]
                    mark = " <==" if j == i else ""
                    print("    [%d] 0x%X  %-42s x14=%X%s" %
                          (j, p, t, rr[14], mark))
                break
        raise


runner.run_cf = run_cf_traced

vm.max_insns = 2000000
try:
    vm.run()
except Exception as e:
    print("top: %r" % e)
