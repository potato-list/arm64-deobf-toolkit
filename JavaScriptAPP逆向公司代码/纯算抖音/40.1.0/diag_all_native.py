"""扫描所有 0x022E native calls 的完整 dispatch 信息。"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xperseus_pure import XPerseusVM

base_dir = os.path.dirname(os.path.abspath(__file__))
vm = XPerseusVM(base_dir)
vm.load_state(
    os.path.join(base_dir, "vm_init_meta.json"),
    os.path.join(base_dir, "vm_init_frame.bin"),
    os.path.join(base_dir, "vm_init_heap.bin"),
    os.path.join(base_dir, "vm_init_pointed_regions.json"),
)

def heap_r64(addr):
    r = vm.frame._find_region(addr)
    if r is None: return None
    b, buf = r; off = addr - b
    return struct.unpack_from("<Q", buf, off)[0] if off+8 <= len(buf) else None

def heap_r32(addr):
    r = vm.frame._find_region(addr)
    if r is None: return None
    b, buf = r; off = addr - b
    return struct.unpack_from("<I", buf, off)[0] if off+4 <= len(buf) else None

def heap_rbytes(addr, n):
    r = vm.frame._find_region(addr)
    if r is None: return None
    b, buf = r; off = addr - b
    return bytes(buf[off:off+n])

bc = vm.bc
n_insns = len(bc) // 48
m0_count = 0
m1_count = 0
cf_addrs = []

print("=== ALL 0x022E NATIVE CALLS ===")
for i in range(n_insns):
    off = i * 48
    opcode = struct.unpack_from("<H", bc, off)[0]
    if opcode != 0x022E:
        continue

    field8 = struct.unpack_from("<Q", bc, off + 8)[0]
    field16 = struct.unpack_from("<Q", bc, off + 16)[0]
    op_data = heap_rbytes(field8, 4) or b'\x00\x00\x00\x00'
    a3 = op_data[0]

    a1 = field8 + 8
    ptr1 = heap_r64(a1)
    table_base = heap_r64(ptr1) if ptr1 else None
    if table_base is None:
        print(f"pc={i}: a3={a3} table_base=None (SKIP)")
        continue

    v3 = heap_r64(table_base + 8 * a3)
    if v3 is None:
        print(f"pc={i}: a3={a3} v3=None (table_base=0x{table_base:X})")
        continue

    mi = heap_r32(v3 + 0x58)
    inner_bc = heap_r64(v3 + 8) if mi == 1 else None
    v3_0 = heap_r64(v3) if mi == 0 else None

    if mi == 0:
        m0_count += 1
        cf_addrs.append(v3_0)
        print(f"pc={i}: M0 a3={a3} table=0x{table_base:X} v3=0x{v3:X} CF=0x{v3_0:X}")
    elif mi == 1:
        m1_count += 1
        # 计算 inner bytecode 长度
        inner_size = 0
        if inner_bc:
            r = vm.frame._find_region(inner_bc)
            if r:
                b2, buf2 = r
                avail = len(buf2) - (inner_bc - b2)
                inner_size = min(avail, 48*100)  # 最多 100 条
                inner_n = inner_size // 48
        print(f"pc={i}: M1 a3={a3} table=0x{table_base:X} v3=0x{v3:X} inner_bc=0x{inner_bc:X} inner_insns~{inner_n if inner_bc else 0}")
    else:
        print(f"pc={i}: UNKNOWN method_idx={mi} a3={a3}")

print(f"\n=== SUMMARY ===")
print(f"method-0 calls: {m0_count}")
print(f"method-1 calls: {m1_count}")
print(f"unique CF addrs: {sorted(set(hex(a) for a in cf_addrs))}")

print("\n=== ALL HELPER CALLS ===")
for i in range(n_insns):
    off = i * 48
    opcode = struct.unpack_from("<H", bc, off)[0]
    if opcode in (0x01A7, 0x0211, 0x02A1):
        field8 = struct.unpack_from("<Q", bc, off + 8)[0]
        op_data = heap_rbytes(field8, 4) or b'\x00\x00\x00\x00'
        names = {0x01A7: "309604", 0x0211: "30B3B0", 0x02A1: "30DDBC"}
        print(f"pc={i}: {names[opcode]} op={op_data.hex()} byte0={op_data[0]} byte1={op_data[1]} byte2={op_data[2]}")
