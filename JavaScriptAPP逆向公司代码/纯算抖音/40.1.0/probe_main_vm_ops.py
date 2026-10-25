# -*- coding: utf-8 -*-
"""区分主 bc / 嵌套 bc 的 op22 行: 主 bc=0x30061EE0, 其 compound 操作数块
跟 bc 同期分配 (0x3006xxxx)。列出 emu 主 VM 真实 op22 序列 + bc 674-760 指令。"""
import os
import sys
import re

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=False)
fr = vm.frame
bc = vm.bc
REC = vm.POINTER_MODE_RECIPES

# bc 660-770 的指令类型
print("=== bc pcs 660-770 (compound 标注) ===")
for pc in range(660, 771):
    insn = Insn(bc, pc * 48)
    rec = REC.get(insn.opcode)
    tag = ""
    if rec:
        tag = "compound %s" % [p[1] for p in rec[1]]
    print("pc=%-4d op=0x%04X f8=0x%-10X f16=0x%-10X %s"
          % (pc, insn.opcode, insn.field8, insn.field16, tag))

# emu trace: op22 行按 f8 高位分组统计
pat = re.compile(r"\[CF op22\S*\] h=0x(\S+) pc=(\d+) op=0x([0-9A-Fa-f]+) "
                 r"f8=0x([0-9A-Fa-f]+)")
from collections import Counter
groups = Counter()
main_vm_lines = []
with open(os.path.join(img_dir, "trace_main_entry.log"), "r",
          encoding="utf-8", errors="replace") as f:
    for line in f:
        m = pat.search(line)
        if not m:
            continue
        pc = int(m.group(2))
        f8 = int(m.group(4), 16)
        grp = "0x3004xxxx" if 0x30040000 <= f8 < 0x30050000 else \
              "0x3006xxxx" if 0x30060000 <= f8 < 0x30070000 else \
              "0x300Axxxx" if 0x300A0000 <= f8 < 0x300B0000 else \
              "other"
        groups[grp] += 1
        if 0x30060000 <= f8 < 0x30070000:
            main_vm_lines.append((pc, f8))

print()
print("=== op22 行按操作数区分组 ===")
for k, v in groups.most_common():
    print("%s: %d" % (k, v))

print()
print("=== 主 VM (f8 in 0x3006xxxx) op22 pc 序列 ===")
pcs = [p for p, f8 in main_vm_lines]
print(pcs)
