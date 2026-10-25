# -*- coding: utf-8 -*-
"""探针: 监视 0x48000CC8 的写入 (函数指针被破坏)。"""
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

WATCH = 0x48000CC8
RING = deque(maxlen=60)
WroteAt = []
LASTPC = [0]
LASTTXT = [""]


def hook(pc, txt):
    LASTPC[0] = pc
    LASTTXT[0] = txt
    RING.append((pc, txt, list(it.regs[:16]), it.regs[30], it.sp))


it.trace_hook = hook

# 包装 mem.write 监视
_orig_write = it.mem.write


def write_watch(addr, data):
    if WATCH - 64 <= addr < WATCH + 64:
        WroteAt.append((LASTPC[0], LASTTXT[0], addr, bytes(data),
                        list(it.regs[:16]), it.regs[30]))
    return _orig_write(addr, data)


it.mem.write = write_watch


def run_cf_traced(cf, tag=""):
    it.sp = cf_live.STACK_TOP
    it.regs = [0] * 31
    it.regs[0] = vm.frame_base
    it.regs[30] = arm_interp.RET_MAGIC
    runner.calls += 1
    it._insn_count = 0
    RING.clear()
    WroteAt.clear()
    try:
        return it._run(cf)
    except (InterpError, arm_interp.UnknownFunction) as e:
        print("!!! %s" % e)
        print("--- 写入 0x%X 附近的现场 (按 PC) ---" % WATCH)
        for pc, txt, addr, data, r, lr in WroteAt:
            print("  0x%X  %-40s -> [0x%X]=%s  x0=%X x1=%X x2=%X x8=%X lr=%X" %
                  (pc, txt, addr, data.hex(), r[0], r[1], r[2], r[8], lr))
        print("--- 崩溃前最后 %d 条 ---" % len(RING))
        for pc, txt, r, lr, sp in RING:
            print("  0x%X  %-44s x0=%X x1=%X x8=%X x9=%X lr=%X sp=%X" %
                  (pc, txt, r[0], r[1], r[8], r[9], lr, sp))
        raise


runner.run_cf = run_cf_traced

vm.max_insns = 2000000
try:
    vm.run()
except Exception as e:
    print("top: %r" % e)
