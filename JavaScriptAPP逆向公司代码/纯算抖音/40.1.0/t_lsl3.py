# -*- coding: utf-8 -*-
"""Test LDR X1, [X9, X8, LSL #3] parsing & execution in arm_interp (direct exec)."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arm_interp
from arm_interp import ARMInterp, MASK64, _md, _parse_one, _split_ops

# Fake mem: 256 bytes, with a vtable at offset 0
class FakeMem:
    def __init__(self):
        self.buf = bytearray(256)
        # entry[0] @ 0x00 = 0x00180758
        struct.pack_into("<Q", self.buf, 0x00, 0x00180758)
        # entry[1] @ 0x08 = 0x2D4BAC (for the off-by-4 case)
        struct.pack_into("<Q", self.buf, 0x08, 0x2D4BAC)
        # entry[4] @ 0x20 = 0x2D4BE4 (the expected value for idx=4)
        struct.pack_into("<Q", self.buf, 0x20, 0x2D4BE4)
    def read(self, addr, n):
        return bytes(self.buf[addr:addr+n])
    def write(self, addr, data):
        self.buf[addr:addr+len(data)] = data

mem = FakeMem()

# Capstone disasm to verify parsing
code = bytes.fromhex("217968f8")  # ldr x1, [x9, x8, lsl #3]
ins_list = list(_md.disasm(code, 0x0))
ins = ins_list[0]
print("capstone:", ins.mnemonic, repr(ins.op_str))
ops = [_parse_one(p) for p in _split_ops(ins.op_str)]
print("parsed ops:", ops)
print("mem operand details:")
for i, op in enumerate(ops):
    if op[0] == "mem":
        _, base, off, rm, ext, amt, pre, post = op
        print("  base=%s off=%d rm=%s ext=%s amt=%d pre=%s post=%s" %
              (base, off, rm, ext, amt, pre, post))

# Build instruction record
insn = {"addr": 0x0, "m": ins.mnemonic, "ops": ops,
        "txt": ins.mnemonic + " " + ins.op_str}

# Now execute via ARMInterp
class DispatchStub:
    def __call__(self, tgt, interp, is_tail):
        return None

it = ARMInterp(mem, DispatchStub())
it.regs[9] = 0  # X9 = 0 (so vtable base is at offset 0)
it.regs[8] = 4  # X8 = 4 (idx=4, so address should be 0 + 4*8 = 0x20)
it._exec(insn, 0x0)
print("After exec: x1=0x%X (expected 0x2D4BE4)" % it.regs[1])
if it.regs[1] == 0x2D4BE4:
    print("PASS: LSL #3 correctly applied")
else:
    print("FAIL: x1=0x%X (looks like LSL #3 was not applied)" % it.regs[1])
    if it.regs[1] == 0x2D4BAC00000000:
        print("  -> matches the bug pattern (read from address+4 instead of +32)")
