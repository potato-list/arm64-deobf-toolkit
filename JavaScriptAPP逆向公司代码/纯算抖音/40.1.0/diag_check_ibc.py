# -*- coding: utf-8 -*-
"""检查内层 bc 地址在 dump 中的覆盖情况 + vtable 结构完整性。"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xperseus_pure import XPerseusVM

base = os.path.dirname(os.path.abspath(__file__))
vm = XPerseusVM(base)
vm.load_state(os.path.join(base, "vm_init_meta.json"),
              os.path.join(base, "vm_init_frame.bin"),
              os.path.join(base, "vm_init_heap.bin"),
              os.path.join(base, "vm_init_pointed_regions.json"))

def check(name, addr, need):
    r = vm.frame._find_region(addr)
    if r is None:
        print(f"{name} 0x{addr:X}: NOT IN DUMP")
        return
    b, buf = r
    avail = len(buf) - (addr - b)
    head = bytes(buf[addr-b:addr-b+min(48, avail)]).hex()
    print(f"{name} 0x{addr:X}: region 0x{b:X}+{len(buf):X}, avail={avail} (need {need}) head={head[:64]}")

# 4 个 M1 inner bc (来自 diag_all_native)
check("inner_bc_1(pc48) ", 0x304AB960, 19*48)
check("inner_bc_2(pc245)", 0x304C9B00, 100*48)
check("inner_bc_3(pc498)", 0x304CBA60, 92*48)
check("inner_bc_4(pc639)", 0x304CD090, 21*48)

# vtable 结构
for name, a in (("table", 0x304A78C0), ("v3_M1_73", 0x304B8100), ("v3_M0_32", 0x304A9810),
                ("v3_M1_75", 0x304CB9E0), ("v3_M1_76", 0x304CD010), ("v3_M1_77", 0x304CF210)):
    check(name, a, 0x60)

# 主 bc 与 operand 表覆盖
check("main_bc", 0x304B8180, 1064*48)

# 统计 heap regions
print("\nheap regions:", len(vm.frame.heap))
total = sum(len(v) for v in vm.frame.heap.values())
print("total heap bytes:", total)
# 列出 0x304C 系列区域
for a in sorted(vm.frame.heap):
    if 0x304A7000 <= a <= 0x304D0000:
        print(f"  region 0x{a:X} size 0x{len(vm.frame.heap[a]):X}")
