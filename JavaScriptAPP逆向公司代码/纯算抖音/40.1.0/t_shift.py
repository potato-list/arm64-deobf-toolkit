# -*- coding: utf-8 -*-
"""单测: 算术移位操作数 (add Rm, lsl #n / w 寄存器 32 位移位) + movk lsl #16。"""
import sys
import struct

sys.path.insert(0, r"E:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音\40.1.0")
from arm_interp import ARMInterp

CODE = [
    0xD2800168,  # mov x8, #11
    0x0B080D02,  # add w2, w8, w8, lsl #3   -> 99
    0x91000909,  # add x9, x8, #2           -> 13
    0x9B082108,  # madd x8, x8, x8, x8      -> 132
    0x9B097D08,  # mul x8, x8, x9           -> 1716
    0xD2955569,  # mov x9, #0xAAAB
    0xF2B55549,  # movk x9, #0xAAAA, lsl #16
    0xF2D55549,  # movk x9, #0xAAAA, lsl #32
    0xF2F55549,  # movk x9, #0xAAAA, lsl #48  -> 0xAAAAAAAAAAAAAAAB
    0x9BC97D0A,  # umulh x10, x8, x9        -> 1144
    0xD341FD4A,  # lsr x10, x10, #1         -> 572
    0x8B0A054A,  # add x10, x10, x10, lsl #1 -> 1716
    0xEB0A0108,  # subs x8, x8, x10         -> 0
    0xAA0803E0,  # mov x0, x8
    0xD65F03C0,  # ret
]
blob = b"".join(struct.pack("<I", c) for c in CODE)


class Mem:
    def read(self, a, n):
        return blob[a - 0x1000:a - 0x1000 + n]

    def write(self, a, d):
        raise NotImplementedError


it = ARMInterp(Mem(), lambda t, i, tail: None)
it.max_insns = 100

VERBOSE = "-v" in sys.argv
if VERBOSE:
    def th(pc, txt):
        print("  0x%04X %-32s x8=%-6d x9=0x%016X x10=%-6d w2=%d x0=%d"
              % (pc, txt, it.regs[8], it.regs[9], it.regs[10], it.regs[2], it.regs[0]))
    it.trace_hook = th

it._run(0x1000)
ok = True
if it.regs[2] != 99:
    ok = False
    print("FAIL w2=%d (期望 99) — add w2,w8,w8,lsl #3" % it.regs[2])
if it.regs[0] != 0:
    ok = False
    print("FAIL x0=%d (期望 0) — mod3 派发" % it.regs[0])
print("x9=0x%016X (期望 0xAAAAAAAAAAAAAAAA)" % it.regs[9])
print("x10=%d (期望 1716)" % it.regs[10])
print("ALL OK" if ok else "BROKEN")
