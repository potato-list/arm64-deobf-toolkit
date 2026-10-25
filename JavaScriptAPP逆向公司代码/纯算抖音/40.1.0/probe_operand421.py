# -*- coding: utf-8 -*-
"""诊断 pc=421/338 ptr_native: 操作数 a3/tb 双解引用 vs emu trace (a3=23@421, a3=5@338)。"""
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
n = len(bc) // 48

for pc in (338, 421, 506):
    insn = Insn(bc, pc * 48)
    print("pc=%d op=0x%04X f8=0x%X f16=0x%X f24=0x%X ptrmode=%s"
          % (pc, insn.opcode, insn.field8, insn.field16, insn.field24,
             insn.is_pointer_mode))
    if insn.field8 and insn.field8 > 0x1000:
        raw = fr.heap_read(insn.field8, 16)
        a3 = raw[0]
        tb = int.from_bytes(raw[8:16], "little")
        print("   operand@f8: %s  a3=%d tb=0x%X" % (raw.hex(), a3, tb))
        if tb:
            tb2 = fr.heap_read64(tb)
            print("   *tb = 0x%X" % tb2)
            if tb2 and tb2 > 0x1000:
                # dump 表槽 a3-2..a3+2
                for k in range(max(a3 - 2, 0), a3 + 3):
                    mo = fr.heap_read64(tb2 + 8 * k)
                    print("   table[%d] = 0x%X" % (k, mo))
                mo = fr.heap_read64(tb2 + 8 * a3)
                if mo and mo > 0x1000:
                    cf = fr.heap_read64(mo + 8)
                    kind = fr.heap_read64(mo + 0x58)
                    print("   -> mo=0x%X kind=0x%X CF=0x%X" % (mo, kind, cf))
