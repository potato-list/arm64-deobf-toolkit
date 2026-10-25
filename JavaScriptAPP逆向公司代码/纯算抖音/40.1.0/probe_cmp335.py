# -*- coding: utf-8 -*-
"""对比 compound 指令操作数: 412/418/422 + 335 + emu pc=338/421 的 a3 归属。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=False)
fr = vm.frame
bc = vm.bc
REC = vm.POINTER_MODE_RECIPES

tb_main = 0x3006A4E0
t2 = fr.heap_read64(tb_main)
print("table base *0x3006A4E0 = 0x%X" % t2)


def dump_cmp(pc):
    insn = Insn(bc, pc * 48)
    rec = REC.get(insn.opcode)
    if not rec:
        print("pc=%-4d op=0x%04X (非compound)" % (pc, insn.opcode))
        return
    delta = rec[0]
    pre = pc + delta - 1
    line = "pc=%-4d op=0x%04X delta=%d pre=%-4d" % (pc, insn.opcode, delta, pre)
    for fname, fval in (("f8", insn.field8), ("f16", insn.field16),
                        ("f24", insn.field24)):
        if fval and fval > 0x1000:
            raw = fr.heap_read(fval, 16)
            a3 = raw[0]
            tb = int.from_bytes(raw[8:16], "little")
            mo = fr.heap_read64(tb + 8 * a3) if tb and tb > 0x1000 else 0
            cf = fr.heap_read64(mo) if mo and mo > 0x1000 else 0
            line += ("\n    %s @0x%X: %s a3=%d tb=0x%X mo=0x%X CF=0x%X"
                     % (fname, fval, raw.hex(), a3, tb, mo, cf))
        else:
            line += "\n    %s = 0x%X (imm)" % (fname, fval)
    print(line)


for pc in (335, 336, 337, 338, 412, 413, 414, 415, 416, 417, 418, 419, 420,
           421, 422, 423, 424):
    dump_cmp(pc)

# emu pc=421 的 a3=23: 查主表槽 20-25
print()
for k in range(20, 26):
    mo = fr.heap_read64(t2 + 8 * k)
    cf = fr.heap_read64(mo) if mo > 0x1000 else 0
    kind = fr.heap_read64(mo + 0x58) if mo > 0x1000 else 0
    print("table[%d] mo=0x%X kind=0x%X CF=0x%X" % (k, mo, kind, cf))
