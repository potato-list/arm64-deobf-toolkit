# -*- coding: utf-8 -*-
"""临时: 解码主字节码 pc 390..430, 查看 406..421 之间的 op 流与分支。"""
import os, sys, json, struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
img = os.path.join(HERE, "main_entry")
man = vm.load_mem_image(img, live_dispatch=False)

# Insn 解析: 直接用 vm 的 Insn 类 (48B/insn)
from xperseus_pure import Insn
bc_base = int(man["bc_base"], 0)
for pc in range(209, 226):
    ins = Insn(vm.bc, pc * 48)
    print("pc=%-4d op=0x%04X f8=0x%X f16=0x%X f24=0x%X f32=0x%X f40=0x%X ptrmode=%s"
          % (pc, ins.opcode, ins.field8, ins.field16, ins.field24,
             ins.field32, ins.field40, ins.is_pointer_mode))
