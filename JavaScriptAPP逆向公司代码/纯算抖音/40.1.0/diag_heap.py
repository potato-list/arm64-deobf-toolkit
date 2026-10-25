"""快速诊断：打印 heap 区域地址范围 + 第一个 native call 的完整上下文。"""
import os, sys, struct, json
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

print("=== HEAP REGIONS ===")
for base in sorted(vm.frame.heap.keys()):
    buf = vm.frame.heap[base]
    print(f"  0x{base:X} - 0x{base+len(buf):X} ({len(buf)} bytes)")

print(f"\n=== FRAME_MEM ===")
print(f"  size: {len(vm.frame.frame_mem)} bytes")

# 打印 frame_mem 中 0x200000 附近的地址
# 0x200004 可能不在 heap 而在 frame_mem
print(f"\n=== CHECK LOW ADDRESSES ===")
for addr in [0x200004, 0x280004, 0x80004, 0x180004, 0x100004, 0x300004]:
    r = vm.frame._find_region(addr)
    print(f"  0x{addr:X}: region={r[0] if r else None}")

# 检查 0x200004 是否在 frame_mem 中
# frame_mem 通常从某个地址开始
print(f"\n=== TABLE_BASE ANALYSIS ===")
# Native call #1: field16=0x304B8AB8, table_base=heap_r64(0x304B8AB8)=0x200004
# 但 0x200004 不在 heap 中
# 可能 table_base 不是绝对地址，而是需要加上某个基址

# 让我检查 heap 中 0x304B8AB8 附近的内容
r = vm.frame._find_region(0x304B8AB8)
if r:
    base, buf = r
    off = 0x304B8AB8 - base
    data = bytes(buf[off:off+32])
    print(f"  heap@0x304B8AB8 (base=0x{base:X} off=0x{off:X}): {data.hex()}")
    # 解析前 8 字节作为 QWORD
    q = struct.unpack_from("<Q", data, 0)[0]
    print(f"  as u64: 0x{q:X}")
    # 如果 0x200004 不是绝对地址，可能需要加基址
    # 检查 0x200000 + heap_base
    for hb in sorted(vm.frame.heap.keys()):
        target = 0x200004 + hb
        r2 = vm.frame._find_region(target)
        if r2:
            print(f"  0x200004 + 0x{hb:X} = 0x{target:X} -> FOUND in heap[0x{r2[0]:X}]")
