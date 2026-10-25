# -*- coding: utf-8 -*-
"""按 sub_358E14 真实语义在静态堆上做方法表双解引用, 取 a3=73/32/66/75 的真实 mo。"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, MASK32, MASK64

vm = XPerseusVM(HERE)
vm.load_state(
    os.path.join(HERE, "vm_init_meta.json"),
    os.path.join(HERE, "vm_init_frame.bin"),
    os.path.join(HERE, "vm_init_heap.bin"),
    os.path.join(HERE, "vm_init_pointed_regions.json"),
)
fr = vm.frame

def region_of(a):
    r = fr._find_region(a)
    return (hex(r[0]), len(r[1])) if r else None

# ptr native 的 tb 槽 = *(f8+8). f8 for pc=245 = 0x304BAFD8
tb_slot = 0x304CF420
print("tb_slot 0x%X region=%s" % (tb_slot, region_of(tb_slot)))
table_base = fr.heap_read64(tb_slot)
print("*tb_slot (table_base) = 0x%X  region=%s" % (table_base, region_of(table_base)))

# op22 的 field16 也查一下: 主bc 里 op22/op1 指令的 field16
# 先扫主bc 找 native 指令 (op 0x16/0x01 带 field16, 及 compound 0x02xx)
from xperseus_pure import Insn
bc = vm.bc
n = len(bc)//48
print("\n=== 主bc 中 native 调用点 (pc, op, field16/tb, a3) ===")
for pc in range(n):
    ins = Insn(bc, pc*48)
    if ins.opcode == 0x16 or ins.opcode == 0x01:
        print("  pc=%d op=0x%04X field8(a3)=%d field16=0x%X"
              % (pc, ins.opcode, ins.field8 & MASK32, ins.field16 & MASK64))

print("\n=== 双解引用方法表 (table_base=0x%X) ===" % table_base)
for a3 in (73, 32, 66, 75):
    mo = fr.heap_read64(table_base + 8*a3) if table_base else 0
    print("\na3=%d: mo=0x%X region=%s" % (a3, mo, region_of(mo)))
    if mo and mo > 0x1000:
        kind = fr.heap_read64(mo + 0x58)
        cf = fr.heap_read64(mo)
        cnt = fr.heap_read32(mo)
        ibc = fr.heap_read64(mo + 8)
        print("   kind=%d cf=0x%X cnt(u32@0)=%d ibc=0x%X ibc_region=%s"
              % (kind, cf, cnt, ibc, region_of(ibc)))
        # mo 附近 dump 0x60 字节
        raw = fr.heap_read(mo, 0x60)
        print("   mo raw:", raw.hex())
