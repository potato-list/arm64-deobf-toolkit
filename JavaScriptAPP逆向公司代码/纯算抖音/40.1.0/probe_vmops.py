# -*- coding: utf-8 -*-
"""探针: 跟踪 VM dispatch 中的 ADD/OR 操作的源操作数。
ADD @0x182598: table[w12] = table[w14] + table[w13]
OR  @0x183C1C: table[w12] = table[w11] | table[w13]
"""
import os, sys, struct
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError, MASK64

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

SEEN_ADD = [0]
SEEN_OR = [0]
RING = deque(maxlen=80)

_orig_exec = arm_interp.ARMInterp._exec


def is_sign_ext_32(v):
    """Check if v looks like a sign-extended 32-bit value."""
    hi = (v >> 32) & 0xFFFFFFFF
    lo = v & 0xFFFFFFFF
    return hi == 0xFFFFFFFF and (lo >> 31)


def dump_table(x4, indices):
    """Dump table entries for given indices."""
    out = []
    for idx in indices:
        addr = x4 + idx * 8
        try:
            val = struct.unpack("<Q", it.mem.read(addr, 8))[0]
            mark = " *SIGN_EXT*" if is_sign_ext_32(val) else ""
            out.append("  tbl[%d]@0x%X = 0x%016X%s" % (idx, addr, val, mark))
        except:
            out.append("  tbl[%d]@0x%X = <err>" % (idx, addr))
    return "\n".join(out)


def exec2(self, ins, pc):
    RING.append((pc, ins["txt"], list(self.regs[:20]), self.regs[30], self.sp))

    # ADD operation: x16 = table[w14] + table[w13]
    if pc == 0x182598 and SEEN_ADD[0] < 5:
        SEEN_ADD[0] += 1
        x4 = self.regs[4]
        w13 = self.regs[13] & 0x1F
        w14 = self.regs[14] & 0x1F
        w12 = self.regs[12] & 0x1F
        x11 = self.regs[11]
        x16 = self.regs[16]
        result = (x16 + x11) & MASK64
        print("\n=== ADD @0x182598 #%d ===" % SEEN_ADD[0])
        print("  tbl[%d]=0x%X tbl[%d]=0x%X -> tbl[%d]=0x%X" % (w14, x16, w13, x11, w12, result))
        if is_sign_ext_32(x16) or is_sign_ext_32(x11):
            print("  !!! SIGN_EXT SOURCE: x16=%s x11=%s" %
                  ("YES" if is_sign_ext_32(x16) else "NO",
                   "YES" if is_sign_ext_32(x11) else "NO"))
            # Dump all table entries to find sign-extended ones
            print(dump_table(x4, range(16)))

    # OR operation: x14 = table[w11] | table[w13]
    if pc == 0x183C1C and SEEN_OR[0] < 5:
        SEEN_OR[0] += 1
        x4 = self.regs[4]
        w11 = self.regs[11] & 0x1F
        w13 = self.regs[13] & 0x1F
        w12 = self.regs[12] & 0x1F
        x14 = self.regs[14]
        x16 = self.regs[16]
        result = (x16 | x14) & MASK64
        print("\n=== OR @0x183C1C #%d ===" % SEEN_OR[0])
        print("  tbl[%d]=0x%X tbl[%d]=0x%X -> tbl[%d]=0x%X" %
              (w11, x16, w13, x14, w12, result))
        if is_sign_ext_32(x16) or is_sign_ext_32(x14):
            print("  !!! SIGN_EXT SOURCE: x16=%s x14=%s" %
                  ("YES" if is_sign_ext_32(x16) else "NO",
                   "YES" if is_sign_ext_32(x14) else "NO"))
            print(dump_table(x4, range(16)))

    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    runner.run_cf(0x2D1E18, "vmopsprobe")
    print("ret=%r" % "ok")
except (InterpError, arm_interp.UnknownFunction) as e:
    print("ERR: %r" % e)
except Exception as e:
    import traceback
    traceback.print_exc()
