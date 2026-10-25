# -*- coding: utf-8 -*-
"""反汇编所有调用 sub_358E14 的 handler (lr-0x60 .. lr+0x10), 提取调用约定。"""
import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
raw = open(SO, "rb").read()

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

# 全部 24 个 lr (来自 diag_lr_map 统计)
LRS = [0x2FA7E4, 0x2FBCA0, 0x2E87C4, 0x2F8790, 0x2FC428, 0x2F1838,
       0x2F13B0, 0x2FFD60, 0x2F5440, 0x2FC208, 0x2FAA68, 0x2FF480,
       0x2EF494, 0x2FE0E8, 0x2F83C4, 0x2FA45C, 0x2EF740, 0x30DFCC,
       0x2FFE70, 0x2F9C28, 0x2F0E84, 0x2F4ECC, 0x2F40EC, 0x2F12D8]

for lr in sorted(LRS):
    lo = lr - 0x60
    print("=== handler lr=0x%X (0x%X-0x%X) ===" % (lr, lo, lr + 4))
    blob = read_va(lo, 0x64)
    for ins in md.disasm(blob, lo):
        mark = " <-- BL358E14 返回点" if ins.address == lr else ""
        print("  0x%X: %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
    print()
