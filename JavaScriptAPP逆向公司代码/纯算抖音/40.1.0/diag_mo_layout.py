# -*- coding: utf-8 -*-
"""检查 mo 对象的实际内存布局。"""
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

# 双重解引用后的 mo 地址
TABLE_BASE = 0x3006A4E0
table_base = fr.heap_read64(TABLE_BASE)
print("table_base = heap_read64(0x%X) = 0x%X" % (TABLE_BASE, table_base))

# 检查几个 mo 地址的内存布局
mo_addrs = [0x3004B1B0, 0x30045D80, 0x30046670, 0x30049CE0, 0x3004BD10,
            0x30046400, 0x3004B010, 0x3004A650, 0x3004B9D0, 0x30046330]

for mo in mo_addrs:
    r = fr._find_region(mo)
    if r is None:
        print("\nmo=0x%X: NO REGION" % mo)
        continue
    base, buf = r
    off = mo - base
    # 读 96 字节 (0x60)
    data = bytes(buf[off:off+96])
    if len(data) < 96:
        print("\nmo=0x%X: too small (%d bytes)" % (mo, len(data)))
        continue

    # 解析各字段
    v0 = struct.unpack_from("<Q", data, 0)[0]   # +0x00
    v8 = struct.unpack_from("<Q", data, 8)[0]   # +0x08
    v10 = struct.unpack_from("<Q", data, 0x10)[0]  # +0x10
    v18 = struct.unpack_from("<Q", data, 0x18)[0]  # +0x18
    v20 = struct.unpack_from("<Q", data, 0x20)[0]  # +0x20
    v28 = struct.unpack_from("<Q", data, 0x28)[0]  # +0x28
    v30 = struct.unpack_from("<Q", data, 0x30)[0]  # +0x30
    v38 = struct.unpack_from("<Q", data, 0x38)[0]  # +0x38
    v40 = struct.unpack_from("<Q", data, 0x40)[0]  # +0x40
    v48 = struct.unpack_from("<Q", data, 0x48)[0]  # +0x48
    v50 = struct.unpack_from("<Q", data, 0x50)[0]  # +0x50
    v58 = struct.unpack_from("<Q", data, 0x58)[0]  # +0x58 = kind?

    # 也读 u32 at +0
    u32_0 = struct.unpack_from("<I", data, 0)[0]
    u32_4 = struct.unpack_from("<I", data, 4)[0]

    print("\nmo=0x%X (region 0x%X off=0x%X):" % (mo, base, off))
    print("  +0x00: 0x%016X (u32: 0x%08X = %d, u32@4: 0x%08X = %d)" % (v0, u32_0, u32_0, u32_4, u32_4))
    print("  +0x08: 0x%016X" % v8)
    print("  +0x10: 0x%016X" % v10)
    print("  +0x18: 0x%016X" % v18)
    print("  +0x20: 0x%016X" % v20)
    print("  +0x28: 0x%016X" % v28)
    print("  +0x30: 0x%016X" % v30)
    print("  +0x38: 0x%016X" % v38)
    print("  +0x40: 0x%016X" % v40)
    print("  +0x48: 0x%016X" % v48)
    print("  +0x50: 0x%016X" % v50)
    print("  +0x58: 0x%016X (kind?)" % v58)

# 对比已知的 method objects
print("\n=== 已知 method object 0x3006A3C0 布局 ===")
mo = 0x3006A3C0
r = fr._find_region(mo)
base, buf = r
off = mo - base
data = bytes(buf[off:off+96])
for i in range(0, 96, 8):
    v = struct.unpack_from("<Q", data, i)[0]
    print("  +0x%02X: 0x%016X" % (i, v))
