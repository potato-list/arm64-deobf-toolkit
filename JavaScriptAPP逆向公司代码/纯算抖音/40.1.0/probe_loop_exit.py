# -*- coding: utf-8 -*-
"""探针: 定位 pc 281-674 循环的退出条件。
1) 前 500K insns 的 (pc, op) 直方图 -> 循环体
2) op 0x92 (cond branch) 比较值记录 -> 哪个条件恒真/恒假
3) 循环区字节码解码"""
import os
import sys
import json
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn
import cf_live

MAXI = 500000

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=True)
runner = cf_live.install(vm)
vm.populate_method_tables()

bc = vm.bc
n = len(bc) // 48
vm.halted = False
vm.insn_count = 0
hist = Counter()
cond_log = []


def traced_run():
    while not vm.halted and vm.insn_count < MAXI:
        pc = vm.frame.pc
        if pc < 0 or pc >= n:
            print("[probe] pc 越界: %d" % pc)
            break
        vm.insn_count += 1
        insn = Insn(bc, pc * 48)
        hist[(pc, insn.opcode)] += 1
        if insn.opcode == 0x92 and len(cond_log) < 80:
            a = vm.frame.r_sec64(insn.byte0)
            b = vm.frame.r_sec64(insn.byte1)
            cond_log.append((pc, insn.byte0, a, insn.byte1, b, a != b))
        h = vm.handlers.get(insn.opcode)
        if h is None:
            print("[probe] 未实现 opcode 0x%X @pc=%d" % (insn.opcode, pc))
            vm.halted = True
            break
        h(insn)


try:
    traced_run()
except Exception as e:
    import traceback
    traceback.print_exc()

print("halted=%s pc=%d insns=%d CF=%d" % (vm.halted, vm.frame.pc, vm.insn_count, runner.calls))

print("\n=== (pc, op) 直方图 top-45 ===")
for (pc, op), cnt in hist.most_common(45):
    print("  pc=%-4d op=0x%-4X cnt=%d" % (pc, op, cnt))

print("\n=== op 0x92 cond 记录 (前 80) ===")
print("pc, slotA, valA, slotB, valB, taken(NE跳)")
for e in cond_log:
    print("  pc=%-4d s%d=0x%X s%d=0x%X taken=%s" % e)

print("\n=== 循环区字节码解码 (直方图 pcs) ===")
pcs = sorted(set(pc for (pc, op), c in hist.items() if c > 100))
for pc in pcs:
    insn = Insn(bc, pc * 48)
    print("  pc=%-4d op=0x%-4X b0=%-3d b1=%-3d hb=%-3d hw=%-6d f8=0x%08X f16=0x%X"
          % (pc, insn.opcode, insn.byte0, insn.byte1, insn.hibyte,
             insn.hiword, insn.field8, insn.field16))
