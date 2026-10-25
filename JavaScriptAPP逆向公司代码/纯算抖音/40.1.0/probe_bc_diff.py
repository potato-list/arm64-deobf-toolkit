# -*- coding: utf-8 -*-
"""对比 emu trace [CF op22] 行的 opcode/f8 与镜像 bc: 找 bc 内容分歧点。
同时列出 [VM# 2E7FE8] 入口 (是否有新 VM/bc)。"""
import os
import sys
import re

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=False)
bc = vm.bc

pat = re.compile(r"\[CF op22\S*\] h=0x(\S+) pc=(\d+) op=0x([0-9A-Fa-f]+) "
                 r"f8=0x([0-9A-Fa-f]+) f16=0x([0-9A-Fa-f]+)")
vm_pat = re.compile(r"\[VM#(\d+) 2E7FE8\] holder=0x(\S+) bc=0x(\S+)")

n_diff = 0
with open(os.path.join(img_dir, "trace_main_entry.log"), "r",
          encoding="utf-8", errors="replace") as f:
    for line in f:
        m = vm_pat.search(line)
        if m:
            print("VM entry #%s holder=%s bc=%s" % (m.group(1), m.group(2),
                                                    m.group(3)))
            continue
        m = pat.search(line)
        if not m:
            continue
        pc = int(m.group(2))
        op_emu = int(m.group(3), 16)
        f8_emu = int(m.group(4), 16)
        if pc * 48 + 48 > len(bc):
            continue
        insn = Insn(bc, pc * 48)
        if insn.opcode != op_emu or insn.field8 != f8_emu:
            n_diff += 1
            if n_diff <= 30:
                print("DIFF pc=%-4d emu op=0x%04X f8=0x%X | img op=0x%04X "
                      "f8=0x%X" % (pc, op_emu, f8_emu, insn.opcode,
                                   insn.field8))
print("total DIFF = %d" % n_diff)
