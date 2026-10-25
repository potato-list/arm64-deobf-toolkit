# -*- coding: utf-8 -*-
"""定向: 在 pc=215 (op99 比较 sec64_a[20] vs sec64_a[0]) 前后 dump 槽位 + 堆读。
追溯 sec64_a[20] 的来源 (pc=213 op125 读 heap[sec64_a[20]+0x10])。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
runner = cf_live.install(vm)
vm.populate_method_tables()
vm.max_insns = 2000000

_state = {"done": False}
_hits = []


def _dump_slots(label):
    fr = vm.frame
    s = {i: fr.r_sec64(i) for i in range(24)}
    nz = {i: hex(v) for i, v in s.items() if v}
    print("[%s] pc=%d insns=%d slotsNZ=%s" % (label, vm.frame.pc, vm.insn_count, nz))
    return s


_orig_run = vm.run


def run_wrapped():
    bc = vm.bc
    n = len(bc) // 48
    vm.halted = False
    vm.insn_count = 0
    while not vm.halted:
        if vm.frame.pc < 0 or vm.frame.pc >= n:
            break
        if vm.insn_count >= vm.max_insns:
            break
        vm.insn_count += 1
        off = vm.frame.pc * 48
        insn = Insn(bc, off)
        pc = vm.frame.pc
        op = insn.opcode
        # 在 pc=213 (op125 读堆) 前后, pc=215 (op99 比较) 前后 dump
        if pc == 213 and op == 0x7D:
            s = _dump_slots("BEFORE pc=213 op125")
            print("  sec64_a[20]=0x%X -> 读 heap[0x%X+0x10]=heap[0x%X]"
                  % (s[20], s[20], s[20] + 0x10))
            try:
                hv = int.from_bytes(vm.frame.heap_read(s[20] + 0x10, 8), "little")
                print("  heap[0x%X] = 0x%X" % (s[20] + 0x10, hv))
            except Exception as e:
                print("  heap read fail: %r" % e)
        if pc == 215 and op == 0x63:
            s = _dump_slots("BEFORE pc=215 op99 cmp")
            print("  sec64_a[20]=0x%X  sec64_a[0]=0x%X  equal=%s"
                  % (s[20], s[0], s[20] == s[0]))
            print("  hiword=%d -> if eq: pc += %d -> pc=%d"
                  % (insn.hiword, insn.hiword, pc + insn.hiword + 1))
            _state["done"] = True
        h = vm.handlers.get(op)
        if h is None:
            print("[HALT] op 0x%X pc=%d" % (op, pc))
            break
        try:
            h(insn)
        except Exception as e:
            print("[HALT] exc op=0x%X pc=%d: %r" % (op, pc, e))
            break
        if _state["done"]:
            break
    print("=== STOP insns=%d pc=%d ===" % (vm.insn_count, vm.frame.pc))


vm.run = run_wrapped
try:
    vm.run()
except Exception as e:
    print("!!! run exc: %r" % e)
    import traceback
    traceback.print_exc()
