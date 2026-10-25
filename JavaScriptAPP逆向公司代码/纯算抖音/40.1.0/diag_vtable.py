"""验证 ptr-mode native call 的正确 vtable dispatch 路径。"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xperseus_pure import XPerseusVM, MASK64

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
    base, buf = r
    off = addr - base
    if off + 8 <= len(buf):
        return struct.unpack_from("<Q", buf, off)[0]
    return None

def heap_r32(addr):
    r = vm.frame._find_region(addr)
    if r is None: return None
    base, buf = r
    off = addr - base
    if off + 4 <= len(buf):
        return struct.unpack_from("<I", buf, off)[0]
    return None

def heap_rbytes(addr, n):
    r = vm.frame._find_region(addr)
    if r is None: return None
    base, buf = r
    off = addr - base
    return bytes(buf[off:off+n])

# 读取 bytecode 中的 0x022E 指令
bc = vm.bc
n_insns = len(bc) // 48

# 找到所有 0x022E 指令
print("=== SCANNING ALL 0x022E INSTRUCTIONS ===")
for i in range(n_insns):
    off = i * 48
    opcode = struct.unpack_from("<H", bc, off)[0]
    if opcode == 0x022E:
        field8 = struct.unpack_from("<Q", bc, off + 8)[0]
        field16 = struct.unpack_from("<Q", bc, off + 16)[0]

        # 读 operand
        op_data = heap_rbytes(field8, 4) or b'\x00\x00\x00\x00'
        a3 = op_data[0]  # vtable index

        # 新理解: sub_358E14 的 a1 = field8 + 8
        a1 = field8 + 8
        ptr1 = heap_r64(a1)  # *a1
        if ptr1 is not None:
            table_base = heap_r64(ptr1)  # **a1
        else:
            table_base = None

        print(f"\npc={i}: opcode=0x{opcode:X}")
        print(f"  field8=0x{field8:X} field16=0x{field16:X}")
        print(f"  op={op_data.hex()} a3(byte0)={a3}")
        print(f"  a1=field8+8=0x{a1:X}")
        print(f"  *a1=heap_r64(0x{a1:X})={hex(ptr1) if ptr1 else 'None'}")
        if table_base is not None:
            print(f"  **a1=heap_r64(0x{ptr1:X})=0x{table_base:X}")
            v3_addr = table_base + 8 * a3
            v3 = heap_r64(v3_addr)
            print(f"  v3=heap_r64(0x{v3_addr:X})={hex(v3) if v3 else 'None'}")
            if v3:
                mi = heap_r32(v3 + 0x58)
                v3_0 = heap_r64(v3)
                print(f"  method_idx=*(v3+0x58)={mi}")
                print(f"  v3[0]=*(v3)=0x{v3_0:X}" if v3_0 else "  v3[0]=None")
                v3d = heap_rbytes(v3, 96)
                if v3d:
                    print(f"  v3_data: {v3d.hex()}")
        else:
            print(f"  table_base=None (ptr1=None)")

        # 也检查旧理解的值
        old_tb = heap_r64(field16)
        print(f"  [old] heap_r64(field16=0x{field16:X})=0x{old_tb:X}" if old_tb else f"  [old] heap_r64(field16)=None")

        if i >= 5:  # 只看前 6 个
            break

# 也扫描 helper opcodes
print("\n=== SCANNING HELPER OPCODES ===")
for i in range(n_insns):
    off = i * 48
    opcode = struct.unpack_from("<H", bc, off)[0]
    if opcode in (0x01A7, 0x0211, 0x02A1):
        field8 = struct.unpack_from("<Q", bc, off + 8)[0]
        op_data = heap_rbytes(field8, 4) or b'\x00\x00\x00\x00'
        names = {0x01A7: "309604", 0x0211: "30B3B0", 0x02A1: "30DDBC"}
        print(f"pc={i}: opcode=0x{opcode:X} ({names[opcode]}) field8=0x{field8:X} op={op_data.hex()}")
