# -*- coding: utf-8 -*-
"""检查镜像中 0x4662E8 / 0x98E40-0x98E60 (内层 VM 出口/锚点) 的内容。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=False)
fr = vm.frame

for name, addr, n in (
        ("0x4662E8 (inner VM exit)", 0x4662E0, 32),
        ("0x98E40 anchor x29-0x10/-0x8", 0x98E30, 48),
        ("0x48000DF0 (new crash)", 0x48000DE0, 32)):
    print("%s:" % name)
    try:
        raw = fr.heap_read(addr, n)
        for i in range(0, n, 16):
            print("  0x%08X: %s" % (addr + i, raw[i:i + 16].hex()))
    except Exception as e:
        print("  read fail: %r" % e)

# 镜像 region 覆盖检查
print()
for lo, hi, nm in ((0x4662E8, 0x4662E9, "0x4662E8"),
                   (0x98E48, 0x98E49, "0x98E48")):
    reg = fr._find_region(lo)
    print("%s region: %s" % (nm, "None" if reg is None else
                             "0x%X-0x%X" % (reg[0], reg[0] + len(reg[1]))))
