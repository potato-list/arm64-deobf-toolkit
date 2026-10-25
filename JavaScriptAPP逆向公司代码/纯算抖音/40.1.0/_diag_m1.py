# -*- coding: utf-8 -*-
"""探查 M1 子VM mo=0x304CBAE0 / 0x304B8200 的 cnt/ibc 来源与字节码。"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn, MASK32, MASK64

vm = XPerseusVM(HERE)
vm.load_state(
    os.path.join(HERE, "vm_init_meta.json"),
    os.path.join(HERE, "vm_init_frame.bin"),
    os.path.join(HERE, "vm_init_heap.bin"),
    os.path.join(HERE, "vm_init_pointed_regions.json"),
)
fr = vm.frame
print("m1_objs count:", len(vm._m1_objs))
print("method_objs.json exists:", os.path.exists(os.path.join(HERE, "vmrun", "method_objs.json")))
print("heap regions:", sorted(hex(a) for a in fr.heap.keys()))

for mo in (0x304B8200, 0x304CBAE0):
    print("\n===== mo=0x%X =====" % mo)
    ent = vm._m1_objs.get(mo)
    print("  _m1_objs entry:", ent)
    r = fr._find_region(mo)
    print("  mo region:", (hex(r[0]), len(r[1])) if r else None)
    cnt_h = fr.heap_read32(mo)
    ibc_h = fr.heap_read64(mo + 8)
    kind = fr.heap_read64(mo + 0x58)
    print("  heap: cnt=%d ibc=0x%X kind=%d" % (cnt_h, ibc_h, kind))
    cnt, ibc = (ent if ent else (cnt_h, ibc_h))
    print("  => using cnt=%d ibc=0x%X" % (cnt, ibc))
    ri = fr._find_region(ibc)
    print("  ibc region:", (hex(ri[0]), len(ri[1])) if ri else "NOT IN HEAP")
    bc = fr.heap_read(ibc, min(cnt, 200) * 48) if cnt else b""
    print("  bc first bytes:", bc[:16].hex())
    # dump opcodes of first 12 insns and around 100-105, 160-165
    def op_at(pc):
        o = pc * 48
        if o + 48 <= len(bc):
            return struct.unpack_from("<H", bc, o)[0], bc[o:o+16].hex()
        return None, None
    for pc in list(range(0, 12)) + [77, 100, 101, 102, 103, 160, 161, 162, 163, 164]:
        op, raw = op_at(pc)
        if op is not None:
            print("    sub pc=%-4d op=0x%04X raw=%s" % (pc, op, raw))
