# -*- coding: utf-8 -*-
"""检查 M1 mo 对象的 ibc 是否在 heap 中, 并提取 M1 字节码。"""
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

# M1 mo 地址 (from dispatch_map, type=2E66D0-M1in)
m1_mos = [
    (49, 0x300AB510), (50, 0x300AD470), (51, 0x300B3BD0),
    (53, 0x302B9A10), (54, 0x300BDC80), (55, 0x300BFE80),
    (65, 0x30061E60), (73, 0x304B8200), (75, 0x304CBAE0),
    (84, 0x302EB5B0),
]

# 也从 method_objs.json 加载
with open(os.path.join(HERE, "vmrun", "method_objs.json")) as f:
    mobjs = json.load(f)

print("=== M1 mo 对象 ===")
for a3, mo in m1_mos:
    mo_str = "0x%x" % mo
    # 从 method_objs.json 获取
    if mo_str in mobjs:
        data = bytes.fromhex(mobjs[mo_str])
        cnt = struct.unpack_from("<I", data, 0)[0]
        ibc = struct.unpack_from("<Q", data, 8)[0]
        print("a3=%d mo=0x%X: cnt=%d ibc=0x%X (from method_objs.json)" % (a3, mo, cnt, ibc))
        # 检查 ibc 在 heap 中
        r = fr._find_region(ibc)
        if r:
            print("  ibc in heap: YES (region 0x%X len=%d)" % (r[0], len(r[1])))
        else:
            print("  ibc in heap: NO")
    else:
        # 检查 heap
        r = fr._find_region(mo)
        if r:
            base, buf = r
            off = mo - base
            if off + 16 <= len(buf):
                cnt = struct.unpack_from("<I", buf, off)[0]
                ibc = struct.unpack_from("<Q", buf, off + 8)[0]
                print("a3=%d mo=0x%X: cnt=%d ibc=0x%X (from heap)" % (a3, mo, cnt, ibc))
            else:
                print("a3=%d mo=0x%X: too small in heap" % (a3, mo))
        else:
            print("a3=%d mo=0x%X: NOT IN HEAP" % (a3, mo))

# 检查 method_objs.json 中的所有 M1 对象
print("\n=== method_objs.json 中的所有 M1 对象 ===")
for addr_str, hex_data in sorted(mobjs.items()):
    data = bytes.fromhex(hex_data)
    cnt = struct.unpack_from("<I", data, 0)[0]
    ibc = struct.unpack_from("<Q", data, 8)[0]
    # 检查 ibc 是否在 heap
    r = fr._find_region(ibc)
    in_heap = "YES" if r else "NO"
    # 检查 ibc 对应的 m1_bc 文件是否存在
    bc_file = "m1_bc_%X.bin" % ibc
    bc_path = os.path.join(HERE, bc_file)
    has_file = "YES" if os.path.exists(bc_path) else "no"
    print("  %s: cnt=%d ibc=0x%X heap=%s file=%s" % (addr_str, cnt, ibc, in_heap, has_file))
