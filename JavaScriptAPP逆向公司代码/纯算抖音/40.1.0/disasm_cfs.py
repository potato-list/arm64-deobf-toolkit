# -*- coding: utf-8 -*-
"""本地反汇编全部 M0 CF 函数 (capstone + lief, 不依赖 IDA MCP)。

CF 都是 28-76 字节的小模板: 读槽(sub_2E5D1C) -> 调 helper(BL) -> 写槽(sub_2E5D28)。
输出: cf_disasm.txt (人读) + cf_ops.json (结构化: 每条指令)。
"""
import json, struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = "."

raw = open(SO, "rb").read()

# 手动解析 ELF64 program headers
e_phoff = struct.unpack_from("<Q", raw, 0x20)[0]
e_phentsize = struct.unpack_from("<H", raw, 0x36)[0]
e_phnum = struct.unpack_from("<H", raw, 0x38)[0]
segs = []
for i in range(e_phnum):
    off = e_phoff + i * e_phentsize
    p_type, p_flags = struct.unpack_from("<II", raw, off)
    p_offset, p_vaddr, p_paddr, p_filesz, p_memsz = struct.unpack_from("<QQQQQ", raw, off + 8)
    if p_type == 1:  # PT_LOAD
        segs.append((p_vaddr, p_vaddr + p_memsz, p_offset, p_filesz))
segs.sort()
print("PT_LOAD segs:", [(hex(a), hex(b)) for a, b, _, _ in segs])


def read_va(va, n):
    for v0, v1, fo, fsz in segs:
        if v0 <= va < v1:
            off = fo + (va - v0)
            # 文件内可用长度
            avail = min(n, fsz - (va - v0))
            return raw[off:off + avail]
    return b""


md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
md.detail = False

# 收集全部 CF 地址
cfs = set()
d = json.load(open("dispatch_full.json"))
for k, v in d.items():
    if v.get("cf"):
        cfs.add(int(v["cf"], 0))
ct = json.load(open("cf_transfer.json"))
for k in ct:
    cfs.add(int(k, 0))
cfs = sorted(cfs)
print("total CFs:", len(cfs))

txt = open("cf_disasm.txt", "w", encoding="utf-8")
ops_out = {}

for cf in cfs:
    blob = read_va(cf, 160)
    if not blob:
        txt.write("=== CF 0x%X: NO BYTES ===\n\n" % cf)
        continue
    insns = list(md.disasm(blob, cf))
    # 截断: 遇到 RET 后再遇到函数序言(stp x29) 或下一个 CF 起点
    end = len(insns)
    seen_ret = False
    for i, ins in enumerate(insns):
        if seen_ret and ins.mnemonic == "stp":
            end = i
            break
        if ins.mnemonic == "ret":
            seen_ret = True
    insns = insns[:end]
    txt.write("=== CF 0x%X (%d insns) ===\n" % (cf, len(insns)))
    ops_out[hex(cf)] = []
    for ins in insns:
        line = "  0x%X: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str)
        txt.write(line + "\n")
        ops_out[hex(cf)].append([ins.mnemonic, ins.op_str])
    txt.write("\n")

txt.close()
json.dump(ops_out, open("cf_ops.json", "w"), indent=0)
print("wrote cf_disasm.txt / cf_ops.json")
