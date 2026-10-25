# -*- coding: utf-8 -*-
"""探针: 抓第一次进入 0x28FEB0-0x28FF90 (死代码蹦床) 之前的执行轨迹。"""
import os
import sys
import struct
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError, UnknownFunction, MASK64

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

RING = deque(maxlen=64)
HIT = [False]
_orig_exec = arm_interp.ARMInterp._exec


def exec2(self, ins, pc):
    if not HIT[0] and 0x28FEB0 <= pc <= 0x28FF90:
        HIT[0] = True
        print("=== 进入蹦床区: pc=0x%X %s" % (pc, ins["txt"]))
        print("    x0=0x%X x29=0x%X x30=0x%X sp=0x%X" %
              (self.regs[0], self.regs[29], self.regs[30], self.sp))
        print("--- 前 64 条 ---")
        for ev in list(RING):
            print("  " + " ".join(str(x) for x in ev))
    if pc == 0x186FEC:
        print("=== br x15 派发点 ===")
        print("    x15=0x%016X x16=0x%016X x1=0x%016X x2=0x%X" %
              (self.regs[15], self.regs[16], self.regs[1], self.regs[2]))
        print("    w17=0x%X x4=0x%X x13=0x%X x14=0x%X" %
              (self.regs[17] & 0xFFFFFFFF, self.regs[4], self.regs[13],
               self.regs[14]))
        print("    [x29-8]=0x%016X" % struct.unpack(
            "<Q", it.mem.read((self.regs[29] - 8) & MASK64, 8))[0])
    RING.append((pc, ins["txt"]))
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    ret = runner.run_cf(0x2D1E18, "enterprobe")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)
    print("--- 异常前 64 条 ---")
    for ev in list(RING)[-64:]:
        print("  " + " ".join(str(x) for x in ev))
