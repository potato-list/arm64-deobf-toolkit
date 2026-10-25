# -*- coding: utf-8 -*-
"""探针: 找 0xFFFFFFFFFB0CF040 首次写入内存的位置。"""
import os
import sys
import struct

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

BAD = 0xFFFFFFFFFB0C0000
LASTPC = [0]
LASTTXT = [""]
WroteBad = []


def hook(pc, txt):
    LASTPC[0] = pc
    LASTTXT[0] = txt


it.trace_hook = hook

_orig_write = it.mem.write


def write_watch(addr, data):
    # 检测写入 8 字节 = BAD
    if len(data) == 8:
        v = int.from_bytes(data, "little")
        if v == BAD:
            WroteBad.append((LASTPC[0], LASTTXT[0], addr,
                             list(it.regs[:20]), it.regs[30]))
    elif len(data) >= 8:
        for off in range(0, len(data) - 7, 8):
            v = int.from_bytes(data[off:off + 8], "little")
            if v == BAD:
                WroteBad.append((LASTPC[0], LASTTXT[0], addr + off,
                                 list(it.regs[:20]), it.regs[30]))
    return _orig_write(addr, data)


it.mem.write = write_watch


def run_cf_traced(cf, tag=""):
    it.sp = cf_live.STACK_TOP
    it.regs = [0] * 31
    it.regs[0] = vm.frame_base
    it.regs[30] = arm_interp.RET_MAGIC
    runner.calls += 1
    it._insn_count = 0
    WroteBad.clear()
    try:
        return it._run(cf)
    except (InterpError, arm_interp.UnknownFunction) as e:
        print("!!! %s" % e)
        print("=== 写入 0x%X 的现场 (%d 次) ===" % (BAD, len(WroteBad)))
        for pc, txt, addr, r, lr in WroteBad[:5]:
            print("  0x%X  %-44s -> [0x%X]  x0=%X x1=%X x14=%X x15=%X x16=%X lr=%X" %
                  (pc, txt, addr, r[0], r[1], r[14], r[15], r[16], lr))
        raise


runner.run_cf = run_cf_traced

vm.max_insns = 2000000
try:
    vm.run()
except Exception as e:
    print("top: %r" % e)
