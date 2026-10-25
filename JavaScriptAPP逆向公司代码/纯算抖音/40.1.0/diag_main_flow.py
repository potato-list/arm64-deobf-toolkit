# -*- coding: utf-8 -*-
"""诊断: 跟踪主 VM 的 PC 执行轨迹, 找出循环点。"""
import os, sys, struct
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn

vm = XPerseusVM(HERE)
vm.load_state(
    os.path.join(HERE, "vm_init_meta.json"),
    os.path.join(HERE, "vm_init_frame.bin"),
    os.path.join(HERE, "vm_init_heap.bin"),
    os.path.join(HERE, "vm_init_pointed_regions.json"),
)

# 标记: 主 VM 运行时跟踪 PC
vm._main_pc_trace = []
_orig_run = vm.run

bc = vm.bc
n = len(bc) // 48
vm.halted = False
vm.insn_count = 0
vm.max_insns = 200000  # 减少, 只看前面的

main_pc_counts = Counter()
main_pc_seq = []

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

    # 记录主 VM PC
    pc_before = vm.frame.pc
    main_pc_counts[pc_before] += 1
    if len(main_pc_seq) < 500:
        main_pc_seq.append((pc_before, insn.opcode))

    if h is None:
        print("!!! HALT: unimplemented opcode 0x%X at pc=%d" % (insn.opcode, vm.frame.pc))
        break
    h(insn)

print("halted=%s pc=%d insns=%d" % (vm.halted, vm.frame.pc, vm.insn_count))
print("\n=== top 20 most executed PCs ===")
for pc, cnt in main_pc_counts.most_common(20):
    op = struct.unpack_from("<H", bc, pc * 48)[0]
    print("pc=%4d op=0x%04X count=%d" % (pc, op, cnt))

print("\n=== first 100 PC sequence ===")
for i, (pc, op) in enumerate(main_pc_seq[:100]):
    print("%3d: pc=%4d op=0x%04X" % (i, pc, op))

# 检查 native 调用
from collections import Counter
cnt = Counter()
for e in vm.native_call_log:
    tag, note = e[0], (e[-1] if isinstance(e[-1], str) and not e[-1].isdigit() else "")
    cnt[(tag, note)] += 1
print("\n=== native calls ===")
for k, v in cnt.most_common(20):
    print("NATIVE %s x%d" % (k, v))
