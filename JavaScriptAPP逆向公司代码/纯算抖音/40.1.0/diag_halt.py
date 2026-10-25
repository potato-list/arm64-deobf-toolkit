# -*- coding: utf-8 -*-
"""诊断 VM 停机点: 跟踪最后几条指令, 找到 halt 原因。"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn, s16

vm = XPerseusVM(HERE)
vm.load_state(
    os.path.join(HERE, "vm_init_meta.json"),
    os.path.join(HERE, "vm_init_frame.bin"),
    os.path.join(HERE, "vm_init_heap.bin"),
    os.path.join(HERE, "vm_init_pointed_regions.json"),
)
vm.load_bytecode(os.path.join(HERE, "vmrun", "m1_3006A3C0.bin"))

# 跟踪执行, 记录最后 30 条
trace = []
bc = vm.bc
n = len(bc) // 48
vm.halted = False
vm.insn_count = 0
vm.max_insns = 500000

while not vm.halted:
    if vm.frame.pc < 0 or vm.frame.pc >= n:
        print("PC out of range: pc=%d n=%d" % (vm.frame.pc, n))
        break
    if vm.insn_count >= vm.max_insns:
        print("max insns")
        break
    vm.insn_count += 1
    off = vm.frame.pc * 48
    insn = Insn(bc, off)
    h = vm.handlers.get(insn.opcode)

    # 记录
    entry = (vm.frame.pc, insn.opcode, insn.field8 & 0xFFFFFFFF, insn.field16)
    trace.append(entry)
    if len(trace) > 50:
        trace.pop(0)

    if h is None:
        print("!!! HALT: unimplemented opcode 0x%X at pc=%d" % (insn.opcode, vm.frame.pc))
        print("  field8=0x%X field16=0x%X field24=0x%X" % (insn.field8, insn.field16, insn.field24))
        print("  byte0=%d byte1=%d hibyte=%d hiword=0x%X" % (insn.byte0, insn.byte1, insn.hibyte, insn.hiword))
        break
    h(insn)

print("halted=%s pc=%d insns=%d" % (vm.halted, vm.frame.pc, vm.insn_count))
print("\n=== last 30 instructions ===")
for pc, op, f8, f16 in trace[-30:]:
    pm = "PTR" if (op & 0xFF00) in (0x0100, 0x0200, 0x0300) else "PKD"
    print("pc=%4d op=0x%04X %s f8=0x%X f16=0x%X" % (pc, op, pm, f8, f16))

# 检查 pc=667 附近
print("\n=== bc around halt pc=667 ===")
for i in range(665, min(675, n)):
    ins = Insn(bc, i * 48)
    print("pc=%d op=0x%04X f8=0x%X f16=0x%X" % (i, ins.opcode, ins.field8, ins.field16))

# 检查 native_call_log 的 bad mo 详情
print("\n=== bad mo details (first 5) ===")
cnt = 0
for e in vm.native_call_log:
    if len(e) >= 6 and e[-1] == "bad mo":
        tag, a3, field16, mo, kind, note = e
        print("tag=%s a3=%d field16=0x%X mo=0x%X" % (tag, a3, field16, mo))
        cnt += 1
        if cnt >= 5:
            break

print("\n=== unknown kind details (first 5) ===")
cnt = 0
for e in vm.native_call_log:
    if len(e) >= 6 and e[-1] == "unknown kind":
        tag, a3, field16, mo, kind, note = e
        print("tag=%s a3=%d field16=0x%X mo=0x%X kind=%d" % (tag, a3, field16, mo, kind))
        cnt += 1
        if cnt >= 5:
            break
