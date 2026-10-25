# -*- coding: utf-8 -*-
"""检查 heap 中 M1 mo/ibc 的原始数据, 确认 +0x100 偏移与 cnt/ibc 真实值。"""
import os, sys, struct, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
vm.load_state(
    os.path.join(HERE, "vm_init_meta.json"),
    os.path.join(HERE, "vm_init_frame.bin"),
    os.path.join(HERE, "vm_init_heap.bin"),
    os.path.join(HERE, "vm_init_pointed_regions.json"),
)
fr = vm.frame

def dump(addr, label, n=32):
    r = fr._find_region(addr)
    if not r:
        print("%s 0x%X: MISSING" % (label, addr)); return
    base, buf = r
    off = addr - base
    data = bytes(buf[off:off+n])
    print("%s 0x%X (region 0x%X+%d): %s" % (label, addr, base, off, data.hex()))

for mo in (0x304B8100, 0x304B8200, 0x304CB9E0, 0x304CBAE0):
    dump(mo, "mo", 0x20)
    cnt = fr.heap_read32(mo)
    ibc = fr.heap_read64(mo + 8)
    print("   -> cnt=%d ibc=0x%X" % (cnt, ibc))

for ibc in (0x304ABA60, 0x304AB960, 0x304C9C00, 0x304C9B00):
    r = fr._find_region(ibc)
    if not r:
        print("ibc 0x%X: MISSING" % ibc); continue
    base, buf = r
    off = ibc - base
    head = bytes(buf[off:off+96])
    print("ibc 0x%X (region 0x%X, len=%d): first 96B: %s" % (ibc, base, len(buf), head.hex()))

# pointed regions 里有没有覆盖 0x304ABA60 / 0x304AB960 的
pr = json.load(open(os.path.join(HERE, "vm_init_pointed_regions.json"), encoding="utf-8"))
print("pointed regions type:", type(pr), "keys:", list(pr.keys())[:5] if isinstance(pr, dict) else len(pr))
