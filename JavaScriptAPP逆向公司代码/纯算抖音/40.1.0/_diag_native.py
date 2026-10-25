# -*- coding: utf-8 -*-
"""诊断 pc=24..245 死循环: hook native 派发, 看回边由谁决定。"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xperseus_pure as XP
from xperseus_pure import XPerseusVM, Insn, MASK32, MASK64, s32

vm = XPerseusVM(HERE)
vm.load_state(
    os.path.join(HERE, "vm_init_meta.json"),
    os.path.join(HERE, "vm_init_frame.bin"),
    os.path.join(HERE, "vm_init_heap.bin"),
    os.path.join(HERE, "vm_init_pointed_regions.json"),
)
vm.max_insns = 2000

fr = vm.frame
n = len(vm.bc) // 48

# ---- 解析 pc=245 (op 0x022E) 的 f8/f16 operand ----
print("=== operand_table_base = 0x%X (bc len=0x%X) ===" % (vm.operand_table_base, len(vm.bc)))
for pc in (200, 227, 245):
    ins = Insn(vm.bc, pc * 48)
    print("pc=%d op=0x%04X f8=0x%X f16=0x%X f24=0x%X"
          % (pc, ins.opcode, ins.field8 & MASK64, ins.field16 & MASK64, ins.field24 & MASK64))
    for name, ptr in (("f8", ins.field8), ("f16", ins.field16), ("f24", ins.field24)):
        if not ptr:
            print("   %s: NULL" % name)
            continue
        raw = vm._read_qword_at(ptr) if name == "f8" else None
        op = vm._read_operand(ptr)
        tb = vm._read_qword_at((ptr & MASK64) + 8)
        print("   %s @0x%X: operand bytes=%s b0=%d b1=%d b2=%d hiw=%d | qword@+0=0x%X qword@+8(tb)=0x%X"
              % (name, ptr & MASK64, op.raw.hex(), op.byte0, op.byte1, op.byte2,
                 op.hiword, raw if raw is not None else 0, tb))

# ---- hook native dispatch ----
log = []
orig_dispatch = vm._native_dispatch
def hooked(field16, a3, tag, check_snap=None):
    pc = fr.pc
    save_slot = fr.frame_mem[0] if fr.frame_mem else 0
    before_save = fr.r_sec64(save_slot)
    tb = vm._F16_TRANSLATE.get(field16, field16)
    entry = vm._dispatch_table.get((field16, a3)) or vm._dispatch_table.get((tb, a3))
    # 关键槽快照
    slots_before = {i: fr.r_sec64(i) for i in range(0, 16)}
    orig_dispatch(field16, a3, tag, check_snap=check_snap)
    after_save = fr.r_sec64(save_slot)
    log.append((pc, tag, field16 & MASK64, a3, entry, save_slot,
                before_save & MASK64, after_save & MASK64,
                fr.pc, slots_before))
vm._native_dispatch = hooked

# 手动单步
steps = 0
loop_count = 0
while not vm.halted and steps < 2000:
    if fr.pc < 0 or fr.pc >= n:
        print("PC OOB:", fr.pc); break
    off = fr.pc * 48
    insn = Insn(vm.bc, off)
    h = vm.handlers.get(insn.opcode)
    if h is None:
        print("UNIMPL op=0x%X pc=%d" % (insn.opcode, fr.pc)); break
    pc_before = fr.pc
    h(insn)
    if pc_before == 245:
        loop_count += 1
    steps += 1

print("\n=== native dispatch log (total %d calls, loop back-edges=%d) ===" % (len(log), loop_count))
for (pc, tag, f16, a3, entry, save_slot, bsave, asave, pc_after, sb) in log[:40]:
    is_m1, cf, mo = entry if entry else (None, None, None)
    kind = "M1" if is_m1 else ("M0" if is_m1 is False else "??")
    print("pc=%-4d %-12s f16=0x%08X a3=%-3d -> %s cf=0x%X mo=0x%X | slot%d 0x%X->0x%X pc_after=%d"
          % (pc, tag, f16, a3, kind, cf or 0, mo or 0,
             save_slot, bsave & 0xFFFFFFFF, asave & 0xFFFFFFFF, pc_after))
