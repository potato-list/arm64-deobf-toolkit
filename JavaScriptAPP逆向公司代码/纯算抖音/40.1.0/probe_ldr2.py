# -*- coding: utf-8 -*-
"""探针: 跟踪 0x180570 ldr x1, [x9, x8, lsl #3] 地址计算。"""
import os, sys, struct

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

SEEN = [0]
_orig_resolve = arm_interp.ARMInterp._resolve_addr
_orig_exec = arm_interp.ARMInterp._exec


def resolve2(self, op, pc):
    _, base, off, rm, ext, amt, pre, post = op
    basev = self._r(base)
    rmv = 0
    if rm is not None:
        rmv = self._r(rm)
        rmv_raw = rmv
        if ext == "lsl":
            rmv <<= amt
        elif ext == "sxtw":
            rmv &= 0xFFFFFFFF
            if rmv >> 31:
                rmv -= 1 << 32
            rmv <<= amt
        elif ext == "uxtw":
            rmv &= 0xFFFFFFFF
            rmv <<= amt
    addr = (basev + off + (0 if post else rmv)) & MASK64
    if pc == 0x180570 and SEEN[0] < 3:
        SEEN[0] += 1
        print("\n=== LDR @0x180570 #%d ===" % SEEN[0])
        print("  op tuple: %s" % (op,))
        print("  base(%s)=0x%X off=%d rm(%s)=0x%X ext=%s amt=%d"
              % (base, basev, off, rm, self._r(rm) if rm else 0, ext, amt))
        print("  rmv(raw)=0x%X rmv(shifted)=0x%X" %
              (rmv_raw if rm else 0, rmv))
        print("  addr=0x%X" % addr)
        try:
            val = struct.unpack("<Q", self.mem.read(addr, 8))[0]
            print("  *addr(8B)=0x%X" % val)
        except Exception as e:
            print("  read err: %s" % e)
    return addr, None


def exec2(self, ins, pc):
    if pc == 0x180570 and SEEN[0] < 3:
        print("\n--- EXEC @0x180570 ---")
        print("  ins: %s" % ins["txt"])
        print("  ops: %s" % ins["ops"])
        print("  x9=0x%X x8=0x%X x8&32=0x%X" %
              (self.regs[9], self.regs[8], self.regs[8] & 0xFFFFFFFF))
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._resolve_addr = resolve2
arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    ret = runner.run_cf(0x2D1E18, "ldr2probe")
    print("ret=%r" % ret)
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)
except Exception as e:
    import traceback
    traceback.print_exc()
