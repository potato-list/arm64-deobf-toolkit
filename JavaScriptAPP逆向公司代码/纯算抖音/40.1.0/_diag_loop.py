# -*- coding: utf-8 -*-
"""诊断静态模式 VM 死循环: 追踪 pc 序列与关键槽位。"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn

vm = XPerseusVM(HERE)
meta = vm.load_state(
    os.path.join(HERE, "vm_init_meta.json"),
    os.path.join(HERE, "vm_init_frame.bin"),
    os.path.join(HERE, "vm_init_heap.bin"),
    os.path.join(HERE, "vm_init_pointed_regions.json"),
)
vm.max_insns = 400

n = len(vm.bc) // 48
trace = []
pc_hist = []
orig_run = vm.run

# 手动单步, 记录每步
fr = vm.frame
steps = 0
while not vm.halted and steps < 400:
    if fr.pc < 0 or fr.pc >= n:
        print("PC OOB:", fr.pc)
        break
    off = fr.pc * 48
    insn = Insn(vm.bc, off)
    h = vm.handlers.get(insn.opcode)
    if h is None:
        print("UNIMPL op=0x%X pc=%d" % (insn.opcode, fr.pc))
        break
    pc_before = fr.pc
    # 记录关键槽位 (前 16 个 sec64_a)
    slots = tuple(fr.sec64_a[i] & 0xFFFFFFFFFFFFFFFF for i in range(8))
    h(insn)
    trace.append((steps, pc_before, insn.opcode, insn.byte0, insn.byte1,
                  insn.hibyte, insn.hiword, insn.field8, insn.field16,
                  fr.pc, slots))
    pc_hist.append(pc_before)
    steps += 1

# 打印最后 60 步
print("=== last 60 steps (total %d) ===" % steps)
for t in trace[-60:]:
    sid, pc, op, b0, b1, hb, hw, f8, f16, pc_after, slots = t
    print("step=%-4d pc=%-4d op=0x%04X b0=%-3d b1=%-3d hb=%-3d hw=0x%04X f8=0x%08X f16=0x%08X -> pc=%-4d | s0..s7=%s"
          % (sid, pc, op, b0, b1, hb, hw & 0xFFFF, f8 & 0xFFFFFFFF,
             f16 & 0xFFFFFFFF, pc_after,
             " ".join("%X" % (s & 0xFFFF) for s in slots)))

# pc 频率
from collections import Counter
c = Counter(pc_hist)
print("\n=== pc frequency (top 15) ===")
for pc, cnt in c.most_common(15):
    off = pc * 48
    op = struct.unpack_from("<H", vm.bc, off)[0]
    print("pc=%-5d x%-5d op=0x%04X" % (pc, cnt, op))
