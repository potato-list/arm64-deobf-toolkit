# -*- coding: utf-8 -*-
"""扫描主字节码全部 opcode 分布 + native 相关指令的 field 详情。"""
import struct, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xperseus_pure import XPerseusVM, s16

base = os.path.dirname(os.path.abspath(__file__))
vm = XPerseusVM(base)
vm.load_state(os.path.join(base, "vm_init_meta.json"),
              os.path.join(base, "vm_init_frame.bin"),
              os.path.join(base, "vm_init_heap.bin"),
              os.path.join(base, "vm_init_pointed_regions.json"))
bc = vm.bc
n = len(bc) // 48
print("insns:", n)

from collections import Counter
cnt = Counter()
native_insns = []
for i in range(n):
    off = i * 48
    op = struct.unpack_from("<H", bc, off)[0]
    cnt[op] += 1
    f8 = struct.unpack_from("<Q", bc, off + 8)[0]
    f16 = struct.unpack_from("<Q", bc, off + 16)[0]
    # native-ish: packed 0x16/0x01, ptr 0x022E, helpers 0x01A7/0x0211/0x02A1
    if op in (0x0016, 0x0001, 0x022E, 0x01A7, 0x0211, 0x02A1):
        native_insns.append((i, op, f8, f16))

print("\nopcode distribution (all):")
for op, c in sorted(cnt.items()):
    print(f"  0x{op:04X}: {c}")

def hr64(a):
    r = vm.frame._find_region(a & 0xFFFFFFFFFFFFFFFF)
    if r is None: return None
    b, buf = r; off = a - b
    return struct.unpack_from("<Q", buf, off)[0] if off + 8 <= len(buf) else None

def hr32(a):
    r = vm.frame._find_region(a & 0xFFFFFFFFFFFFFFFF)
    if r is None: return None
    b, buf = r; off = a - b
    return struct.unpack_from("<I", buf, off)[0] if off + 4 <= len(buf) else None

def hrb(a, n2):
    r = vm.frame._find_region(a & 0xFFFFFFFFFFFFFFFF)
    if r is None: return None
    b, buf = r; off = a - b
    return bytes(buf[off:off+n2])

print("\nnative-ish insns detail:")
for i, op, f8, f16 in native_insns:
    line = f"pc={i:4d} op=0x{op:04X} f8=0x{f8:X} f16=0x{f16:X}"
    if op == 0x0016:
        # packed op22: table_base = *(f16); v3 = table_base[8*f32]
        tb = hr64(f16)
        line += f"  [packed22] *(f16)={hex(tb) if tb else 'MISS'}"
        if tb:
            f32 = f8 & 0xFFFFFFFF
            v3 = hr64(tb + 8 * (f32 & 0xFFFFFFFF))
            line += f" f32=0x{f32:X} v3={hex(v3) if v3 else 'MISS'}"
            if v3:
                mi = hr32(v3 + 0x58)
                cf = hr64(v3)
                ibc = hr64(v3 + 8)
                line += f" mi={mi} CF={hex(cf) if cf else '-'} inner_bc={hex(ibc) if ibc else '-'}"
    elif op == 0x022E:
        opd = hrb(f8, 4)
        a1 = f8 + 8
        p1 = hr64(a1)
        tb = hr64(p1) if p1 else None
        line += f"  [ptr22] opd={opd.hex() if opd else 'MISS'}"
        if tb:
            a3 = opd[0] if opd else 0
            v3 = hr64(tb + 8 * a3)
            line += f" tb={hex(tb)} a3={a3}"
            if v3:
                mi = hr32(v3 + 0x58)
                cf = hr64(v3)
                ibc = hr64(v3 + 8)
                line += f" v3={hex(v3)} mi={mi} CF={hex(cf) if cf else '-'} inner_bc={hex(ibc) if ibc else '-'}"
    elif op == 0x0001:
        opd = hrb(f16, 8)
        line += f"  [op1] *(f16)={opd.hex() if opd else 'MISS'}"
    else:
        opd = hrb(f8, 4)
        line += f"  [helper] opd={opd.hex() if opd else 'MISS'}"
    print(line)
