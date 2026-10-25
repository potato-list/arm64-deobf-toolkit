# -*- coding: utf-8 -*-
"""探针: pc=312 (op 0x2AF: load64 + cond_br_eq) 的操作数与比较值。
对比 emu replay before 表 (:311 键) 找差异源。"""
import os
import sys
import struct
import json
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn
import cf_live

MAXI = 300000

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=True)
runner = cf_live.install(vm)
vm.populate_method_tables()

bc = vm.bc
n = len(bc) // 48
vm.halted = False
vm.insn_count = 0

hr = vm.frame.heap_read


def opdump(addr):
    """读 operand 结构: b0,b1,hb,hi3 @+0..3, hiword(u16) @?  -- 按 Insn 字段猜测"""
    d = hr(addr, 16)
    return d


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


hits = []
seen = 0
log311 = []

while not vm.halted and vm.insn_count < MAXI:
    pc = vm.frame.pc
    if pc < 0 or pc >= n:
        break
    vm.insn_count += 1
    insn = Insn(bc, pc * 48)

    if pc == 311:
        # op22: 记录 a3 与 BL 时刻
        log311.append(vm.frame.pc)

    if pc == 312 and seen < 6:
        seen += 1
        f16 = insn.field16
        f8 = insn.field8
        d16 = hr(f16, 16)
        d8 = hr(f8, 16)
        # cond_br operand (f8): byte0, byte1, hiword(s16)
        # 结构与 Insn 一致: b0@0, b1@1, hb@2, hi3@3, hiword? -> 试 +4 或 +6
        b0a, b1a = d8[0], d8[1]
        hw_a = struct.unpack_from("<H", d8, 4)[0]
        # load64 operand (f16)
        b0l, b1l = d16[0], d16[1]
        hw_l = struct.unpack_from("<H", d16, 4)[0]
        a = vm.frame.r_sec64(b0a)
        b = vm.frame.r_sec64(b1a)
        # load64 语义预演: src = r_sec64(b0l); val = *(u64*)(src + s16(hw_l))
        src = vm.frame.r_sec64(b0l)
        try:
            ld = struct.unpack_from("<Q", hr(src + s16(hw_l), 8), 0)[0]
        except Exception:
            ld = -1
        hits.append(dict(
            it=vm.insn_count, f16="0x%X" % f16, f8="0x%X" % f8,
            ld_op=(b0l, s16(hw_l), "0x%X" % src, "0x%X" % ld),
            ld_dst=b1l, cmp=(b0a, b1a, "0x%X" % a, "0x%X" % b, a == b),
            raw16=d16.hex(), raw8=d8.hex()))

    h = vm.handlers.get(insn.opcode)
    if h is None:
        print("[probe] 未实现 opcode 0x%X @pc=%d" % (insn.opcode, pc))
        vm.halted = True
        break
    h(insn)

print("halted=%s pc=%d insns=%d" % (vm.halted, vm.frame.pc, vm.insn_count))
for i, e in enumerate(hits):
    print("\n[%d] insn=%d" % (i, e["it"]))
    print("  load64 op(f16=%s): slot%d + %d (src=%s) -> val=%s -> slot%d"
          % (e["f16"], e["ld_op"][0], e["ld_op"][1], e["ld_op"][2], e["ld_op"][3], e["ld_dst"]))
    print("  cond_br op(f8=%s): cmp slot%d vs slot%d: a=%s b=%s equal=%s"
          % (e["f8"], e["cmp"][0], e["cmp"][1], e["cmp"][2], e["cmp"][3], e["cmp"][4]))
    print("  raw f16: %s" % e["raw16"])
    print("  raw f8 : %s" % e["raw8"])

# emu before 表 :311 (pc=311 op22 的前置槽状态)
import glob
cands = glob.glob(os.path.join(HERE, "full_replay*.json")) + \
    glob.glob(os.path.join(HERE, "vmrun", "*.json"))
print("\n=== 候选 json ===")
for c in cands:
    print("  %s (%d bytes)" % (os.path.basename(c), os.path.getsize(c)))
