# -*- coding: utf-8 -*-
"""扫描所有字节码 (主 bc + m1_bc_*.bin), 找出未注册的 opcode。"""
import os, sys, struct, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
registered = set(vm.handlers.keys())
print("registered packed handlers:", len([k for k in registered if k < 0x100]))
print("compound recipes:", len(vm.POINTER_MODE_RECIPES))

def scan(path, label):
    data = open(path, "rb").read()
    n = len(data) // 48
    missing = {}
    allops = {}
    for pc in range(n):
        op = struct.unpack_from("<H", data, pc * 48)[0]
        allops[op] = allops.get(op, 0) + 1
        if op in registered:
            continue
        # compound high byte 0x01/0x02/0x03 -> _exec_compound
        if (op & 0xFF00) in (0x0100, 0x0200, 0x0300):
            if op in vm.POINTER_MODE_RECIPES:
                continue
        missing.setdefault(op, []).append(pc)
    if missing:
        print("\n=== %s (%d insns): %d MISSING ops ===" % (label, n, len(missing)))
        for op in sorted(missing):
            pcs = missing[op]
            print("  op=0x%04X x%d  first pc=%s" % (op, len(pcs), pcs[:6]))
    else:
        print("\n=== %s (%d insns): all ops covered ===" % (label, n))
    return allops

main_bc = os.path.join(HERE, "vm_init_bc.bin")
scan(main_bc, "MAIN vm_init_bc.bin")

for p in sorted(glob.glob(os.path.join(HERE, "m1_bc_*.bin"))):
    scan(p, os.path.basename(p))
