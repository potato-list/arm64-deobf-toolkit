# -*- coding: utf-8 -*-
"""诊断 v2: 类级 patch run/_prim_native_call/_m1_call, 追踪 主VM→M1子VM→native 空转链。"""
import os, sys, struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xperseus_pure as xp
from xperseus_pure import XPerseusVM, Insn

MAXSTEPS = [80]
LOG = []


def traced_run(self):
    bc = self.bc
    n = len(bc) // 48
    self.halted = False
    self.insn_count = 0
    while not self.halted:
        if self.frame.pc < 0 or self.frame.pc >= n:
            LOG.append("VM%d pc=%d 越界 break" % (id(self) & 0xFFF, self.frame.pc))
            break
        if self.insn_count >= self.max_insns:
            LOG.append("VM%d max_insns stop pc=%d" % (id(self) & 0xFFF, self.frame.pc))
            break
        self.insn_count += 1
        pc = self.frame.pc
        ins = Insn(bc, pc * 48)
        if len(LOG) < MAXSTEPS[0]:
            LOG.append("VM%03X bc=0x%X pc=%d op=0x%04X" %
                       (id(self) & 0xFFF, self.vm_bc & 0xFFFFFFFF, pc, ins.opcode))
        self.handlers.get(ins.opcode, lambda i: setattr(self, "halted", True))(ins)


orig_native = XPerseusVM._prim_native_call


def traced_native(self, op, insn):
    recipe = self.POINTER_MODE_RECIPES.get(insn.opcode)
    pc_delta = recipe[0] if recipe else 1
    pre = (self.frame.pc + pc_delta - 1) & xp.MASK32
    op8 = self._read_operand(insn.field8)
    a3 = op8.byte0 & xp.MASK32
    tb = self._read_qword_at(insn.field8 + 8)
    if len(LOG) < MAXSTEPS[0] + 200:
        LOG.append("    NATIVE VM%03X pc=%d a3=%d tb=0x%X" %
                   (id(self) & 0xFFF, self.frame.pc, a3, tb & 0xFFFFFFFF))
    return orig_native(self, op, insn)


orig_m1 = XPerseusVM._m1_call


def traced_m1(self, mo, tag):
    fr = self.frame
    m1ent = self._m1_objs.get(mo)
    cnt = ibc = 0
    if m1ent:
        cnt, ibc = m1ent
    else:
        cnt = fr.heap_read32(mo)
        ibc = fr.heap_read64(mo + 8)
    if len(LOG) < MAXSTEPS[0] + 200:
        LOG.append("  >> M1 VM%03X mo=0x%X cnt=%d ibc=0x%X tag=%s" %
                   (id(self) & 0xFFF, mo, cnt, ibc & 0xFFFFFFFF, tag))
    return orig_m1(self, mo, tag)


orig_m0 = XPerseusVM._m0_call


def traced_m0(self, cf, mo, tag):
    if len(LOG) < MAXSTEPS[0] + 200:
        LOG.append("    M0 VM%03X cf=0x%X mo=0x%X tag=%s" %
                   (id(self) & 0xFFF, cf, mo, tag))
    return orig_m0(self, cf, mo, tag)


XPerseusVM.run = traced_run
XPerseusVM._prim_native_call = traced_native
XPerseusVM._m1_call = traced_m1
XPerseusVM._m0_call = traced_m0

vm = XPerseusVM(HERE)
vm.load_state(
    os.path.join(HERE, "vm_init_meta.json"),
    os.path.join(HERE, "vm_init_frame.bin"),
    os.path.join(HERE, "vm_init_heap.bin"),
    os.path.join(HERE, "vm_init_pointed_regions.json"),
)
vm.max_insns = 100000
out = vm.generate("https://api16-normal-c-useast1a.tiktokv.com/aweme/v1/feed/", {
    "user-agent": "okhttp/3.10.0.1",
    "host": "api16-normal-c-useast1a.tiktokv.com",
})
print("generate ->", out)

print("--- trace ---")
for line in LOG:
    print(line)
print("--- native log tail ---")
for e in vm.native_call_log[-10:]:
    print(e)
