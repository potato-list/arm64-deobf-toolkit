# -*- coding: utf-8 -*-
"""解码 live 镜像主 bc pc=205..230 / 500..515, 定位 209->506 分支发散点。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
bc_base = 0x30061EE0

def read_bc(pc):
    a = bc_base + pc * 48
    base, buf = vm.frame._find_region(a)
    return bytes(buf[a - base: a - base + 48])

def dump(lo, hi):
    for pc in range(lo, hi):
        raw = read_bc(pc)
        ins = Insn(raw, 0)
        op = ins.opcode
        pm = "P" if ins.is_pointer_mode else " "
        print("pc=%4d op=0x%03X %s f8=%016X f16=%016X f24=%016X b0=%02X b1=%02X hi=%02X hiw=%04X"
              % (pc, op, pm, ins.field8, ins.field16, ins.field24,
                 ins.byte0, ins.byte1, ins.hibyte, ins.hiword))

print("=== pc 205..232 ===")
dump(205, 232)
print("=== pc 500..516 ===")
dump(500, 516)
print("=== pc 650..665 (golden 654 CF 0x2D1D08) ===")
dump(650, 665)
