# -*- coding: utf-8 -*-
"""检查 tb=0x3006A4E0 方法表: 表项 → mo → mi, 对照 32 个已知 M1 方法。"""
import sys, os, struct
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import xperseus_pure as xp

vm = xp.XPerseusVM(BASE)
vm.load_state(os.path.join(BASE, "vm_init_meta.json"),
              os.path.join(BASE, "vm_init_frame.bin"),
              os.path.join(BASE, "vm_init_heap.bin"),
              os.path.join(BASE, "vm_init_pointed_regions.json"))
fr = vm.frame

def rq(a):
    return struct.unpack("<Q", fr.heap_read(a, 8))[0]

tb = 0x3006A4E0
print("tb region found:", fr._find_region(tb) is not None)
p1 = rq(tb)
print("P1 = *(tb) = 0x%X  region found:" % p1, fr._find_region(p1) is not None)
for i in range(40):
    v = rq(p1 + 8 * i)
    if v:
        mi = rq(v + 0x58) if v > 0x1000 else 0
        c0 = struct.unpack("<I", fr.heap_read(v, 4))[0] if v > 0x1000 else 0
        p8 = rq(v + 8) if v > 0x1000 else 0
        print("tbl[%d] = 0x%X  mi=0x%X u32@0=%d p@8=0x%X" % (i, v, mi, c0, p8))
