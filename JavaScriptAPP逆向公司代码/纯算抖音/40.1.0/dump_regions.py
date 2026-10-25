# -*- coding: utf-8 -*-
"""列出 emu 内存区域 + 读取 PLT 相关地址内容。"""
import os, sys, faulthandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
faulthandler.enable()
from xperseus_emu import MetasecEmu

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = os.path.dirname(os.path.abspath(__file__))

emu = MetasecEmu(SO, verbose=False)
uc = emu.uc

print("=== uc.mem_regions ===")
for r in uc.mem_regions():
    print("  0x%X - 0x%X  (perm=%s)" % (r.begin, r.end, r.perms))

# 检查 0x3c6030 等
for va in (0x3c0030, 0x3c1030, 0x3c2000, 0x3c6030, 0x3c60f0, 0x3C0F50):
    try:
        b = bytes(uc.mem_read(va, 16))
        print("0x%x: %s" % (va, b.hex()))
    except Exception as e:
        print("0x%x: ERR %s" % (va, e))

# ELF header / program headers (从 emu 内存读, 不读 .so 文件)
b = bytes(uc.mem_read(0, 0x40))
print("ELF header:", b[:16].hex())
if b[:4] == b"\x7fELF":
    phoff = int.from_bytes(b[0x20:0x28], "little")
    phentsize = int.from_bytes(b[0x36:0x38], "little")
    phnum = int.from_bytes(b[0x38:0x3A], "little")
    print("phoff=0x%x phentsize=%d phnum=%d" % (phoff, phentsize, phnum))
    for i in range(phnum):
        ph = bytes(uc.mem_read(phoff + i * phentsize, phentsize))
        ptype = int.from_bytes(ph[0:4], "little")
        pflags = int.from_bytes(ph[4:8], "little")
        poff = int.from_bytes(ph[8:16], "little")
        pva = int.from_bytes(ph[16:24], "little")
        pfsz = int.from_bytes(ph[24:32], "little")
        pmsz = int.from_bytes(ph[32:40], "little")
        print("  PH%d type=%d flags=%d off=0x%x va=0x%x filesz=0x%x memsz=0x%x"
              % (i, ptype, pflags, poff, pva, pfsz, pmsz))

print("=== END ===")
