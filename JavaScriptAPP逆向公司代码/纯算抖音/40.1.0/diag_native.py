"""诊断脚本：追踪 native_call 的 vtable dispatch 链。"""
import os, sys, struct, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xperseus_pure import XPerseusVM, Operand, s16, MASK64, MASK32

base_dir = os.path.dirname(os.path.abspath(__file__))
vm = XPerseusVM(base_dir)
meta_p = os.path.join(base_dir, "vm_init_meta.json")
frame_p = os.path.join(base_dir, "vm_init_frame.bin")
pointed_p = os.path.join(base_dir, "vm_init_pointed_regions.json")
heap_p = os.path.join(base_dir, "vm_init_heap.bin")
vm.load_state(meta_p, frame_p, heap_p, pointed_p)

def ctrl_read(n):
    off = 0x6070 + 8 * n
    if off + 8 <= len(vm.frame.frame_mem):
        return struct.unpack_from("<Q", vm.frame.frame_mem, off)[0]
    return 0

def ctrl_write(n, val):
    off = 0x6070 + 8 * n
    struct.pack_into("<Q", vm.frame.frame_mem, off, val & MASK64)

def dump_ctrl(label):
    nz = [(n, hex(ctrl_read(n))) for n in range(16) if ctrl_read(n)]
    print(f"  ctrl[{label}]: {nz}")

def dump_sec64a(label, n=32):
    nz = [(i, hex(v)) for i, v in enumerate(vm.frame.sec64_a[:n]) if v]
    print(f"  sec64_a[{label}]: {nz[:12]}")

def heap_r64(addr):
    r = vm.frame._find_region(addr)
    if r is None:
        return None
    base, buf = r
    off = addr - base
    if off + 8 <= len(buf):
        return struct.unpack_from("<Q", buf, off)[0]
    return None

def heap_r32(addr):
    r = vm.frame._find_region(addr)
    if r is None:
        return None
    base, buf = r
    off = addr - base
    if off + 4 <= len(buf):
        return struct.unpack_from("<I", buf, off)[0]
    return None

def heap_rbytes(addr, n):
    r = vm.frame._find_region(addr)
    if r is None:
        return None
    base, buf = r
    off = addr - base
    return bytes(buf[off:off+n])

call_idx = [0]

def traced_native_call(op, insn):
    call_idx[0] += 1
    idx = call_idx[0]
    print(f"\n=== NATIVE CALL #{idx} (pc={vm.frame.pc}) ===")
    print(f"  op: raw={op.raw.hex()} byte0={op.byte0} byte1={op.byte1} byte2={op.byte2} hiword={op.hiword}")
    print(f"  insn: opcode=0x{insn.opcode:X} field8=0x{insn.field8:X} field16=0x{insn.field16:X}")

    a3 = op.byte0  # vtable index

    # **a1 = heap_read64(insn.field16) = table_base_ptr
    table_base = heap_r64(insn.field16)
    print(f"  table_base = heap_r64(0x{insn.field16:X}) = {hex(table_base) if table_base else 'None'}")

    if table_base is not None:
        # v3 = *(table_base + 8 * a3)
        v3_addr = table_base + 8 * a3
        v3 = heap_r64(v3_addr)
        print(f"  v3 = heap_r64(0x{v3_addr:X}) = {hex(v3) if v3 else 'None'}")

        if v3 is not None:
            # method_idx = *(v3 + 0x58)
            method_idx = heap_r32(v3 + 0x58)
            print(f"  method_idx = heap_r32(0x{v3+0x58:X}) = {method_idx}")

            # 打印 v3 附近的内容
            v3_data = heap_rbytes(v3, 96)
            if v3_data:
                print(f"  v3_data[:96]: {v3_data.hex()}")

            # 检查 v3[0] (method-0 的调用目标)
            v3_0 = heap_r64(v3)
            print(f"  v3[0] = heap_r64(0x{v3:X}) = {hex(v3_0) if v3_0 else 'None'}")

            # 打印控制区
            dump_ctrl(f"native#{idx}")

            # 保存 PC 到控制区 (sub_358E14 的第一行)
            frame_0 = vm.frame.frame_mem[0] if len(vm.frame.frame_mem) > 0 else 0
            print(f"  frame[0]={frame_0} (call stack depth)")

            # sub_358E14: control_area[frame[0]] = return_addr
            # return_addr = *(frame + 3) — 但 a2 是 byte*, *(a2+3) 不明确
            # 从 _h1 注释: *a5 = *(a2+12) = PC
            # 所以可能 return_addr = PC value at frame+0xC
            saved_pc = vm.frame.pc
            print(f"  saved_pc={saved_pc}")

            if method_idx == 0:
                print(f"  -> METHOD 0: call v3[0](frame), then restore PC from control area")
                # v3[0] 是 CF 函数地址
                if v3_0:
                    print(f"  CF func @ 0x{v3_0:X}")
            elif method_idx == 1:
                print(f"  -> METHOD 1: inner VM recursion")
                inner_bc_base = heap_r64(v3 + 8)
                print(f"  inner bc_base = *(v3+8) = {hex(inner_bc_base) if inner_bc_base else 'None'}")
        else:
            print(f"  v3 is None (table_base+8*{a3}=0x{v3_addr:X} not in heap)")

    # PC 推进 (recipe pc_delta = 3)
    vm.frame.pc += 3

def traced_h309604(op, insn):
    call_idx[0] += 1
    idx = call_idx[0]
    print(f"\n=== HELPER 309604 #{idx} (pc={vm.frame.pc}) ===")
    print(f"  op: byte0={op.byte0} byte1={op.byte1} byte2={op.byte2}")
    dump_ctrl(f"pre-h309604#{idx}")
    dump_sec64a(f"pre-h309604#{idx}")
    vm.frame.pc += 1

def traced_h30B3B0(op, insn):
    call_idx[0] += 1
    idx = call_idx[0]
    print(f"\n=== HELPER 30B3B0 #{idx} (pc={vm.frame.pc}) ===")
    print(f"  op: byte0={op.byte0} byte1={op.byte1} byte2={op.byte2}")
    dump_ctrl(f"pre-h30B3B0#{idx}")
    vm.frame.pc += 1

def traced_h30DDBC(op, insn):
    call_idx[0] += 1
    idx = call_idx[0]
    print(f"\n=== HELPER 30DDBC #{idx} (pc={vm.frame.pc}) ===")
    print(f"  op: byte0={op.byte0} byte1={op.byte1} byte2={op.byte2}")
    dump_ctrl(f"pre-h30DDBC#{idx}")
    vm.frame.pc += 1

vm._prim_native_call = traced_native_call
vm._prim_helper_309604 = traced_h309604
vm._prim_helper_30B3B0 = traced_h30B3B0
vm._prim_helper_30DDBC = traced_h30DDBC

print("=== VM TRACE START ===")
print(f"bytecode: {len(vm.bc)} bytes, {len(vm.bc)//48} insns")
dump_ctrl("initial")
dump_sec64a("initial")

vm.run()

print(f"\n=== VM TRACE END ===")
print(f"pc_end: {vm.frame.pc}, insns: {vm.insn_count}")
print(f"total calls: {call_idx[0]}")
dump_ctrl("final")

# Heap scan for X-Perseus
print("\n=== HEAP SCAN ===")
for base, buf in vm.frame.heap.items():
    data = bytes(buf)
    for name in [b"X-Perseus", b"X-Neptune", b"X-Medusa", b"X-Argus"]:
        pos = 0
        while True:
            pos = data.find(name, pos)
            if pos < 0:
                break
            # 检查后面是否有 ptr
            ptr_off = pos + len(name)
            if ptr_off + 8 <= len(data):
                vp = struct.unpack_from("<Q", data, ptr_off)[0]
                if vp > 0x10000:
                    print(f"  {name.decode()} @ heap[0x{base:X}]+0x{pos:X}, next_qword=0x{vp:X}")
            pos += 1
