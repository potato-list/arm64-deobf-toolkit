# -*- coding: utf-8 -*-
"""聚焦 op 0x2AF@210 分支: 读操作数、记录比较槽值与走向;
对比 emu :220 before-map 找出 live 漂移槽。"""
import os
import sys
import json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
cf_live.install(vm)
vm.populate_method_tables()
vm.stop_on_mismatch = True
vm.max_insns = 2000000

fr = vm.frame

# --- 1) 操作数: 0x2AF@210 的 f8 = 绝对地址, 读 16 字节 ---
insn210 = Insn(vm.bc, 210 * 48)
opaddr = insn210.field8
print("op2AF@210 operand addr=0x%X raw=%s" % (opaddr, fr.heap_read(opaddr, 16).hex()))

# --- 2) emu :220 before-map (分支走向正确时 BL-220 的槽状态) ---
b = json.load(open(os.path.join(HERE, "full_replay_table_before.json"), encoding="utf-8"))
emu_before_220 = b.get("0x107D91D0:220", {})
print("emu before-220:", emu_before_220)

# --- 3) 包裹 _exec_compound: 在 op2AF@210 决策时打印槽值 ---
_orig_cmp = getattr(vm, "_cmp_branch", None)

# 找 0x2AF 的 handler
h2af = vm.handlers.get(0x02AF)
print("handler 0x2AF:", h2af)

_state = {"at210": False, "done": False}
_h2af_orig = h2af

def h2af_wrapped(insn):
    pc = fr.pc
    # 决策前槽值
    vals = {s: fr.r_sec64(s) for s in range(0, 24)}
    nz = {s: v for s, v in vals.items() if v}
    print("[2AF@%d] 决策前 slots: %s" % (pc, nz))
    _h2af_orig(insn)
    print("[2AF@%d] 决策后 pc=%d" % (pc, fr.pc))
    _state["done"] = True

vm.handlers[0x02AF] = h2af_wrapped

# --- 4) 209 派发后、210 执行前的槽状态 vs emu before-220 ---
_orig_replay = XPerseusVM._try_full_replay

def replay(self, tag="", slot_snap=None, slot_lo=0, slot_hi=0, check_snap=None):
    r = _orig_replay(self, tag, slot_snap, slot_lo, slot_hi, check_snap)
    pc = self.frame.pc
    if pc == 209 and not _state["done"]:
        live_slots = {s: self.frame.r_sec64(s) for s in range(24)}
        nz = {s: v for s, v in live_slots.items() if v}
        print("[after-209-replay pc=%d tag=%s hit=%s] live slots: %s" % (pc, tag, r, nz))
        # 与 emu before-220 差异
        for s, w in emu_before_220.items():
            si = int(s)
            want = int(w, 0)
            got = live_slots.get(si)
            mark = "OK " if got == want else "DIFF"
            print("   s%-2d emu=0x%X live=%s %s" % (si, want, ("0x%X" % got) if got is not None else "?", mark))
    return r

XPerseusVM._try_full_replay = replay

try:
    vm.run()
except Exception as e:
    print("!!! %r" % e)
print("halted=%s pc=%d insns=%d mismatch=%d"
      % (vm.halted, vm.frame.pc, vm.insn_count, vm.mismatch_count))
