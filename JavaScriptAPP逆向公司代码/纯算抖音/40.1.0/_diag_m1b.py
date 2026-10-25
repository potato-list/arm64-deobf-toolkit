# -*- coding: utf-8 -*-
"""探查 _m1_objs 映射 + alt 回退 + native_call_log。"""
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

print("=== _m1_objs: mo -> (cnt, ibc) ===")
for mo in sorted(vm._m1_objs):
    cnt, ibc = vm._m1_objs[mo]
    print("  mo=0x%08X cnt=%-4d ibc=0x%08X" % (mo, cnt, ibc))

print("\n=== alt lookup for dispatch mo values ===")
for mo in (0x304B8200, 0x304CBAE0):
    print("mo=0x%X:" % mo)
    print("   in _m1_objs?", mo in vm._m1_objs)
    for cand in (mo, mo - 0x100, mo + 0x100):
        cnt = fr.heap_read32(cand)
        ibc = fr.heap_read64(cand + 8)
        inobj = cand in vm._m1_objs
        print("   cand=0x%08X heap(cnt=%d ibc=0x%X) in_objs=%s" % (cand, cnt, ibc, inobj))

# 跑一段, 收集 native_call_log
vm.max_insns = 3000
vm.run()
print("\n=== native_call_log (bad/M1 entries) ===")
seen = {}
for e in vm.native_call_log:
    key = (e[0], str(e[-1])[:40])
    seen[key] = seen.get(key, 0) + 1
for k, c in sorted(seen.items(), key=lambda x: -x[1])[:30]:
    print("  x%-4d %s | %s" % (c, k[0], k[1]))
