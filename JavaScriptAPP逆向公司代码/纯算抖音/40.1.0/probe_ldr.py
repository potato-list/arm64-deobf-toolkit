# -*- coding: utf-8 -*-
"""探针: 抓 0x180570 ldr x1,[x9,x8,lsl#3] 的实际解析与计算。"""
import os, sys, struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError, UnknownFunction

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

SEEN = [0]
_orig_exec = arm_interp.ARMInterp._exec


def exec2(self, ins, pc):
    if pc == 0x180570 and SEEN[0] < 3:
        SEEN[0] += 1
        print("=== LDR @0x180570 #%d ===" % SEEN[0])
        print("  ins txt: %s" % ins["txt"])
        print("  ins ops: %s" % ins["ops"])
        print("  x8=%d x9=0x%X" % (self.regs[8], self.regs[9]))
        # Manual resolve
        if len(ins["ops"]) > 1 and ins["ops"][1][0] == "mem":
            _, base, off, rm, ext, amt, pre, post = ins["ops"][1]
            print("  mem_op: base=%s off=%d rm=%s ext=%s amt=%d" % (base, off, rm, ext, amt))
            basev = self._r(base)
            rmv = self._r(rm) if rm else 0
            print("  basev=0x%X rmv=%d" % (basev, rmv))
            if ext == "lsl":
                rmv_shifted = rmv << amt
                print("  after lsl #%d: rmv=%d" % (amt, rmv_shifted))
                print("  addr=0x%X" % (basev + off + rmv_shifted))
        # After execution
        result = _orig_exec(self, ins, pc)
        print("  after exec: x1=0x%X" % self.regs[1])
        # Read from computed address
        try:
            addr = self.regs[9] + (self.regs[8] << 3)
            val = struct.unpack("<Q", self.mem.read(addr, 8))[0]
            print("  expected x1 (from 0x%X): 0x%X" % (addr, val))
        except Exception as e:
            print("  read err: %s" % e)
        return result
    if pc == 0x180574 and SEEN[0] <= 3:
        print("  BR @0x180574: x1=0x%X" % self.regs[1])
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    ret = runner.run_cf(0x2D1E18, "ldrtrace")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)
