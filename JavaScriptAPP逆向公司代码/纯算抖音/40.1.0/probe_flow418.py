# -*- coding: utf-8 -*-
"""pc=418/419 分歧: dump 指令流 + live/emu native call pc 序列对比。"""
import os
import sys
import json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=False)
bc = vm.bc
REC = vm.POINTER_MODE_RECIPES

print("=== insns 410-425 ===")
for pc in range(410, 426):
    insn = Insn(bc, pc * 48)
    rec = REC.get(insn.opcode)
    delta = rec[0] if rec else "?"
    prims = [p[1] for p in rec[1]] if rec else []
    print("pc=%-4d op=0x%04X f8=0x%-10X f16=0x%-10X f24=0x%-10X delta=%s %s"
          % (pc, insn.opcode, insn.field8, insn.field16, insn.field24,
             delta, prims))

print()
print("=== emu trace native-call pc 序列 (200-430) ===")
seq = []
with open(os.path.join(img_dir, "trace_main_entry.log"), "r",
          encoding="utf-8", errors="replace") as f:
    for line in f:
        if ("-M0in]" in line or "-M1in]" in line or "[358E14]" in line):
            i = line.find("| pc=")
            if i < 0:
                continue
            try:
                pcv = int(line[i + 5:line.find(" ", i + 5)])
            except ValueError:
                continue
            if 200 <= pcv <= 430:
                tag = "M1" if "-M1in]" in line else ("358" if "[358E14]" in line else "M0")
                seq.append((pcv, tag))
for pcv, tag in seq:
    print("%d %s" % (pcv, tag))

print()
print("=== replay table keys pc 200-430 ===")
with open(os.path.join(img_dir, "full_replay_table.json"), "r",
          encoding="utf-8") as f:
    tbl = json.load(f)
ks = []
for k in tbl:
    parts = k.split(":")
    try:
        pcv = int(parts[1])
    except (IndexError, ValueError):
        continue
    if 200 <= pcv <= 430:
        ks.append((pcv, parts[0]))
for pcv, tag in sorted(ks):
    print("%d %s" % (pcv, tag))
