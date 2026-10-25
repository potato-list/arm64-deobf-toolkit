# -*- coding: utf-8 -*-
"""探针: 抓跳到 0x990CFFFFFFFCC256 的那条 br 指令, 回溯计算过程。"""
import os, sys, struct, collections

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

BAD_TGT = 0x990CFFFFFFFCC256
RING = collections.deque(maxlen=128)
HIT = [0]
_orig_exec = arm_interp.ARMInterp._exec


def exec2(self, ins, pc):
    m = ins["m"]
    # Track all br/blr instructions with their target
    if m == "br":
        tgt = self._r(ins["ops"][0][1]) if ins["ops"][0][0] == "reg" else 0
        if tgt == BAD_TGT and HIT[0] < 1:
            HIT[0] += 1
            print("=== BAD BR @0x%X: tgt=0x%X ===" % (pc, tgt))
            print("  ins: %s" % ins["txt"])
            print("  x0=0x%X x1=0x%X x8=0x%X x9=0x%X" %
                  (self.regs[0], self.regs[1], self.regs[8], self.regs[9]))
            print("  x13=0x%X x14=0x%X x15=0x%X x16=0x%X x17=0x%X" %
                  (self.regs[13], self.regs[14], self.regs[15],
                   self.regs[16], self.regs[17]))
            print("  x29=0x%X x30=0x%X sp=0x%X" %
                  (self.regs[29], self.regs[30], self.sp))
            print("--- last 128 insns ---")
            for ev in RING:
                print("  " + ev)
    if m == "blr":
        tgt = self._r(ins["ops"][0][1]) if ins["ops"][0][0] == "reg" else 0
        if tgt == BAD_TGT and HIT[0] < 1:
            HIT[0] += 1
            print("=== BAD BLR @0x%X: tgt=0x%X ===" % (pc, tgt))
            print("--- last 128 insns ---")
            for ev in RING:
                print("  " + ev)

    RING.append("0x%X: %s x8=0x%X x9=0x%X x13=0x%X x14=0x%X x15=0x%X x16=0x%X x17=0x%X" %
                (pc, ins["txt"],
                 self.regs[8] & MASK64, self.regs[9] & MASK64,
                 self.regs[13] & MASK64, self.regs[14] & MASK64,
                 self.regs[15] & MASK64, self.regs[16] & MASK64,
                 self.regs[17] & MASK64))
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    ret = runner.run_cf(0x2D1E18, "badbr")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)
