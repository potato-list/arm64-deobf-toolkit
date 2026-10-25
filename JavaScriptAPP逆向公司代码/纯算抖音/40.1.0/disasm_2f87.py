# -*- coding: utf-8 -*-
"""反汇编 .so 中 0x2F8700-0x2F87C0 (op22E handler 区域) 与 0x2E87A0-0x2E87D0 (op22)。
仅分析用途 (capstone), 运行时不依赖 .so。"""
import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
raw = open(SO, "rb").read()

# ELF64 PT_LOAD
e_phoff = struct.unpack_from("<Q", raw, 0x20)[0]
e_phentsize = struct.unpack_from("<H", raw, 0x36)[0]
e_phnum = struct.unpack_from("<H", raw, 0x38)[0]
segs = []
for i in range(e_phnum):
    off = e_phoff + i * e_phentsize
    p_type, p_flags = struct.unpack_from("<II", raw, off)
    p_offset, p_vaddr, p_paddr, p_filesz, p_memsz = struct.unpack_from("<QQQQQ", raw, off + 8)
    if p_type == 1:
        segs.append((p_vaddr, p_vaddr + p_memsz, p_offset, p_filesz))
segs.sort()


def read_va(va, n):
    for vab, vae, off, fsz in segs:
        if vab <= va < vae:
            fo = off + (va - vab)
            return raw[fo:fo + n]
    return b""


md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

for lo, hi, tag in ((0x2F8700, 0x2F87C4, "op22E-handler region"),
                    (0x2E87A0, 0x2E87D4, "op22 handler")):
    print("=== %s 0x%X-0x%X ===" % (tag, lo, hi))
    blob = read_va(lo, hi - lo)
    for ins in md.disasm(blob, lo):
        print("  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
    print()
