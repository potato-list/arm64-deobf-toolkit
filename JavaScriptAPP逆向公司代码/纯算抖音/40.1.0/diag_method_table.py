# -*- coding: utf-8 -*-
"""诊断 method table 和 native dispatch 问题。"""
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

# 1. 检查 method table at 0x3006A4E0
TABLE_BASE = 0x3006A4E0
print("=== method table at 0x%X ===" % TABLE_BASE)
for i in range(64):
    addr = TABLE_BASE + 8 * i
    val = fr.heap_read64(addr)
    if val:
        # 检查 val 是否指向有效 method object
        kind = fr.heap_read64(val + 0x58) if fr._find_region(val + 0x58) else "NO_REGION"
        cf_or_cnt = fr.heap_read64(val) if fr._find_region(val) else "NO_REGION"
        print("  table[%2d] @ 0x%X = 0x%X  kind=%s  val@0=%s" % (i, addr, val, kind, cf_or_cnt))

# 2. 加载 method_objs.json 对比
print("\n=== method_objs.json ===")
with open(os.path.join(HERE, "vmrun", "method_objs.json")) as f:
    mobjs = json.load(f)
for addr_str, hex_data in mobjs.items():
    addr = int(addr_str, 0)
    data = bytes.fromhex(hex_data)
    cnt = struct.unpack_from("<I", data, 0)[0]  # instruction count
    ibc = struct.unpack_from("<Q", data, 8)[0]  # ibc pointer
    kind = struct.unpack_from("<Q", data, 0x58)[0]  # kind
    print("  %s: cnt=%d ibc=0x%X kind=%d" % (addr_str, cnt, ibc, kind))

# 3. 检查 op22 使用的 a3 值与 table 对应关系
print("\n=== op22 a3 values in main bc ===")
vm.load_bytecode(os.path.join(HERE, "vmrun", "m1_3006A3C0.bin"))
bc = vm.bc
n = len(bc) // 48
for pc in range(min(n, 3351)):
    op = struct.unpack_from("<H", bc, pc * 48)[0]
    if op == 0x0016:
        f8 = struct.unpack_from("<Q", bc, pc * 48 + 8)[0]
        f16 = struct.unpack_from("<Q", bc, pc * 48 + 16)[0]
        a3 = f8 & 0xFFFFFFFF
        # 查 table
        mo = fr.heap_read64(f16 + 8 * a3)
        # 也试 deref
        deref_base = fr.heap_read64(f16)
        mo2 = fr.heap_read64(deref_base + 8 * a3) if deref_base else 0
        print("  pc=%4d a3=%2d f16=0x%X mo=0x%X | deref(0x%X) mo2=0x%X" % (
            pc, a3, f16, mo, deref_base, mo2))
