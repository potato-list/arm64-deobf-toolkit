# -*- coding: utf-8 -*-
"""Analyze the 10 missing ptr_native PCs to determine (table_base, a3)."""
import struct, os, json

HERE = os.path.dirname(os.path.abspath(__file__))

# Load bytecode
with open(os.path.join(HERE, "vm_init_bc.bin"), "rb") as f:
    bc = f.read()

# Load meta
with open(os.path.join(HERE, "vm_init_meta.json"), "r") as f:
    meta = json.load(f)

ot_base = int(meta.get("operand_table_base", meta.get("bc_base", "0x304B8180")), 0)
bc_base = int(meta.get("bc_base", "0x304B8180"), 0)
frame_base = int(meta["frame_ptr_x1"], 0)
print("bc_base = 0x%X" % bc_base)
print("ot_base = 0x%X" % ot_base)
print("frame_base = 0x%X" % frame_base)
print("bc len = %d (%d insns)" % (len(bc), len(bc) // 48))

# Load pointed regions for heap access
with open(os.path.join(HERE, "vm_init_pointed_regions.json"), "r") as f:
    pr_data = json.load(f)

heap_regions = {}
regions = pr_data.get("regions", pr_data) if isinstance(pr_data, dict) else pr_data
for region in regions:
    addr = int(region["addr"]) if isinstance(region["addr"], str) else region["addr"]
    sz = region.get("size", 0)
    dh = region.get("data_hex", "")
    if sz > 0 and dh:
        heap_regions[addr] = bytes.fromhex(dh)
print("heap regions loaded: %d" % len(heap_regions))

def read_mem(addr, n):
    """Read n bytes from bytecode or heap."""
    # Try bytecode first
    off = addr - bc_base
    if 0 <= off and off + n <= len(bc):
        return bc[off:off + n]
    # Try heap regions
    for base, buf in heap_regions.items():
        if base <= addr < base + len(buf):
            o = addr - base
            if o + n <= len(buf):
                return buf[o:o + n]
    return None

def read_u64(addr):
    data = read_mem(addr, 8)
    if data:
        return struct.unpack("<Q", data)[0]
    return None

# The 10 missing ptr_native PCs
missing_pcs = [48, 107, 306, 364, 430, 772, 837, 901, 973, 1038]

print("\n=== Analyzing %d missing ptr_native PCs ===" % len(missing_pcs))

for pc in missing_pcs:
    off = pc * 48
    if off + 48 > len(bc):
        print("PC %d: out of range" % pc)
        continue

    opcode = struct.unpack_from("<H", bc, off)[0]
    field8 = struct.unpack_from("<Q", bc, off + 8)[0]
    field16 = struct.unpack_from("<Q", bc, off + 16)[0]
    field24 = struct.unpack_from("<Q", bc, off + 24)[0]
    field32 = struct.unpack_from("<Q", bc, off + 32)[0]
    field40 = struct.unpack_from("<Q", bc, off + 40)[0]

    print("\nPC=%d opcode=0x%04X" % (pc, opcode))
    print("  field8  = 0x%016X (bc_off=0x%X)" % (field8, field8 - bc_base))
    print("  field16 = 0x%016X (bc_off=0x%X)" % (field16, field16 - bc_base))
    print("  field24 = 0x%016X" % field24)
    print("  field32 = 0x%016X" % field32)
    print("  field40 = 0x%016X" % field40)

    # Read 4-byte operands
    for name, ptr in [("field8", field8), ("field16", field16), ("field24", field24)]:
        data4 = read_mem(ptr, 4)
        if data4:
            print("  op4@%s = %s (b0=%d b1=%d b2=%d b3=%d hiword=%d)" %
                  (name, data4.hex(), data4[0], data4[1], data4[2], data4[3],
                   struct.unpack_from("<h", data4, 2)[0]))
        else:
            print("  op4@%s = NOT FOUND at 0x%X" % (name, ptr))

    # Read 8-byte values (might be u64 table base pointers)
    for name, ptr in [("field16", field16), ("field24", field24)]:
        u64 = read_u64(ptr)
        if u64 is not None:
            print("  u64@%s = 0x%016X" % (name, u64))

# Also show some non-pointer native calls (opcode 0x16) for comparison
print("\n=== Non-pointer native calls (opcode 0x16) for comparison ===")
count = 0
for pc in range(len(bc) // 48):
    off = pc * 48
    op = struct.unpack_from("<H", bc, off)[0]
    if op == 0x0016:
        field8 = struct.unpack_from("<Q", bc, off + 8)[0]
        field16 = struct.unpack_from("<Q", bc, off + 16)[0]
        print("  PC=%d field8=0x%X(a3=%d) field16=0x%X(table_base)" %
              (pc, field8, field8 & 0xFFFFFFFF, field16))
        count += 1
        if count >= 5:
            break

# Dispatch table table bases
print("\n=== Dispatch table table bases ===")
with open(os.path.join(HERE, "dispatch_full.json"), "r") as f:
    dt = json.load(f)
tbs = set()
for k in dt:
    tb_str = k.split(":")[0]
    tbs.add(int(tb_str, 0))
for tb in sorted(tbs):
    print("  0x%X" % tb)
