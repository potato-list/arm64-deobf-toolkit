# -*- coding: utf-8 -*-
"""诊断: slot8 在 pc=77 full replay (s8=0x3006A590) 后、pc=80 m0 校验前被清零。
监控: w_sec64(slot=8) 全部写入 + full_replay 应用详情 + pc 74-84 指令流。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xperseus_pure as xp
from xperseus_pure import XPerseusVM, VMFrame, Insn

LOG = []


def L(msg):
    LOG.append(msg)
    print(msg)


# ---- watch slot8 写入 ----
orig_w = VMFrame.w_sec64


def w_watch(self, idx, val):
    if (idx & 0xFF) == 8:
        L("[W8] pc=%d slot8 <- 0x%X" % (self.pc, val & xp.MASK64))
    return orig_w(self, idx, val)


VMFrame.w_sec64 = w_watch

# ---- watch full replay 应用 ----
orig_tfr = XPerseusVM._try_full_replay


def tfr_watch(self, tag="", slot_snap=None, slot_lo=0, slot_hi=0, check_snap=None):
    pc = self.frame.pc
    bc = getattr(self, "vm_bc", 0)
    ok = orig_tfr(self, tag, slot_snap, slot_lo, slot_hi, check_snap)
    if ok:
        s8 = self.frame.r_sec64(8)
        snap8 = int.from_bytes(slot_snap[8 * 8:8 * 8 + 8], "little") if slot_snap and len(slot_snap) > 70 else -1
        L("[TFR] bc=0x%X pc=%d tag=%s applied -> s8=0x%X (snap s8=0x%X)"
          % (bc, pc, tag, s8, snap8))
    return ok


XPerseusVM._try_full_replay = tfr_watch

# ---- traced run: 记录 pc 74-90 ----
TRACE_LO, TRACE_HI = 70, 92


def traced_run(self):
    bc = self.bc
    n = len(bc) // 48
    self.halted = False
    self.insn_count = 0
    while not self.halted:
        if self.frame.pc < 0 or self.frame.pc >= n:
            L("VM%03X pc=%d 越界 break" % (id(self) & 0xFFF, self.frame.pc))
            break
        if self.insn_count >= self.max_insns:
            L("VM%03X max_insns stop pc=%d" % (id(self) & 0xFFF, self.frame.pc))
            break
        self.insn_count += 1
        pc = self.frame.pc
        ins = Insn(bc, pc * 48)
        if TRACE_LO <= pc <= TRACE_HI:
            L("VM%03X bc=0x%X pc=%d op=0x%04X f8=0x%X f16=0x%X s8=0x%X"
              % (id(self) & 0xFFF, self.vm_bc & 0xFFFFFFFF, pc, ins.opcode,
                 ins.field8, ins.field16, self.frame.r_sec64(8)))
        if pc == 78 and ins.opcode == 0x22E:
            op16 = self._read_operand(ins.field16)
            base = self.frame.r_sec64(op16.byte0)
            addr = (base + xp.s16(op16.hiword)) & xp.MASK64
            L("[OP78] f16op raw=%s b0=%d b1=%d hiw=%d base=0x%X addr=0x%X val=0x%X"
              % (op16.raw.hex(), op16.byte0, op16.byte1, op16.hiword,
                 base, addr, self.frame.heap_read64(addr)))
            op8 = self._read_operand(ins.field8)
            L("[OP78] f8op raw=%s b0=%d hiw=%d tb=0x%X"
              % (op8.raw.hex(), op8.byte0, op8.hiword,
                 self._read_qword_at(ins.field8 + 8)))
        self.handlers.get(ins.opcode, lambda i: setattr(self, "halted", True))(ins)


XPerseusVM.run = traced_run

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=True)
L("frame=0x%X bc=0x%X" % (vm.frame_base, int(manifest["bc_base"], 0)))
vm.populate_method_tables()
vm.max_insns = 3000
vm.run()
L("halted=%s pc=%d insns=%d" % (vm.halted, vm.frame.pc, vm.insn_count))
L("--- native_call_log (%d) ---" % len(vm.native_call_log))
for i, e in enumerate(vm.native_call_log):
    L("  [%d] %s" % (i, e))
out = vm.collect_output()
L("--- output %d headers ---" % len(out))
for k, v in sorted(out.items()):
    L("OUT %s: %s" % (k, repr(v[:60])))
