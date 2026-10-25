# -*- coding: utf-8 -*-
"""检查 trace 中的 mo 对象是否在 heap dump 中, 以及其 CF 值。"""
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

with open(os.path.join(HERE, "dispatch_map.json")) as f:
    dm = json.load(f)

# 检查每个 mo 在 heap 中的状态
print("=== mo 对象在 heap 中的状态 ===")
found = 0
not_found = 0
for mo_str, info in sorted(dm["mo_cf"].items()):
    mo = int(mo_str, 0)
    r = fr._find_region(mo)
    if r is None:
        not_found += 1
        print("mo=%s CF=%s: NOT IN HEAP" % (mo_str, info["cf"]))
        continue
    base, buf = r
    off = mo - base
    if off + 0x60 > len(buf):
        not_found += 1
        print("mo=%s CF=%s: TOO SMALL" % (mo_str, info["cf"]))
        continue
    # 读 CF (在 +0x50 位置, 根据之前分析)
    cf_heap_50 = struct.unpack_from("<Q", buf, off + 0x50)[0]
    # 也读 +0x00 (可能是 CF 或 ibc)
    val_0 = struct.unpack_from("<Q", buf, off)[0]
    # 读 +0x58 (kind in decompiled code)
    val_58 = struct.unpack_from("<Q", buf, off + 0x58)[0]
    found += 1
    cf_trace = info["cf"]
    if cf_trace != "N/A":
        cf_trace_val = int(cf_trace, 0)
        match_50 = "MATCH" if cf_heap_50 == cf_trace_val else "no"
    else:
        match_50 = "M1"
    print("mo=%s CF_trace=%s | heap+0x50=0x%X(%s) +0x00=0x%X +0x58=0x%X" % (
        mo_str, cf_trace, cf_heap_50, match_50, val_0, val_58))

print("\nfound=%d not_found=%d" % (found, not_found))
