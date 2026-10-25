# -*- coding: utf-8 -*-
"""反汇编 live 程序实际用到的全部 pointer-mode opcode 的 handler 入口。
每个 handler 从入口反汇编到 bl 0x358E14 之后 8 字节 (或 0xC0 字节上限)。
仅分析用途 (capstone), 运行时不依赖 .so。"""
import os, json, struct, zlib
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "main_entry")

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
raw = open(SO, "rb").read()
e_phoff = struct.unpack_from("<Q", raw, 0x20)[0]
e_phentsize = struct.unpack_from("<H", raw, 0x36)[0]
e_phnum = struct.unpack_from("<H", raw, 0x38)[0]
segs = []
for i in range(e_phnum):
    off = e_phoff + i * e_phentsize
    p_type, _ = struct.unpack_from("<II", raw, off)
    p_offset, p_vaddr, _pa, p_filesz, p_memsz = struct.unpack_from("<QQQQQ", raw, off + 8)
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

# live 镜像
with open(os.path.join(IMG, "manifest.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)
heap = {}
for r in manifest["regions"]:
    begin = int(r["begin"], 0)
    heap[begin] = zlib.decompress(open(os.path.join(IMG, r["file"]), "rb").read())


def _find(a):
    for base in sorted(heap):
        buf = heap[base]
        if base <= a < base + len(buf):
            return base, buf
    return None, None


def rq(a):
    b, buf = _find(a)
    return struct.unpack_from("<Q", buf, a - b)[0] if b is not None else 0


def r16(a):
    b, buf = _find(a)
    return struct.unpack_from("<H", buf, a - b)[0] if b is not None else 0


X25 = 0x3E1E58
bc_base = int(manifest["bc_base"], 0)
mo = int(manifest["holder_x0"], 0) - 8
cnt = struct.unpack_from("<I", heap[_find(mo)[0]], mo - _find(mo)[0])[0]

# 用到的 pointer opcode + 频次
from collections import Counter
used = Counter()
for pc in range(cnt):
    op = r16(bc_base + 48 * pc)
    if op >= 0x100:
        used[op] += 1

out = []
out.append("=== 用到的 pointer-mode opcodes: %d 种 ===" % len(used))
for op in sorted(used):
    h = rq(X25 + 8 * op)
    out.append("op=0x%03X n=%-3d handler=0x%X" % (op, used[op], h))
out.append("")

for op in sorted(used):
    h = rq(X25 + 8 * op)
    if not (0x2E0000 <= h < 0x400000):
        out.append("### op=0x%03X handler 0x%X 非法, 跳过" % (op, h))
        continue
    out.append("### op=0x%03X handler=0x%X ===" % (op, h))
    blob = read_va(h, 0xE0)
    n_ins = 0
    for ins in md.disasm(blob, h):
        mark = ""
        if ins.mnemonic == "bl" and "0x358e14" in ins.op_str:
            mark = "   <<< BL 358E14"
        out.append("  0x%X: %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
        n_ins += 1
        if mark:
            # 再打 4 条 (返回点)
            rest = read_va(ins.address + 4, 16)
            for ins2 in md.disasm(rest, ins.address + 4):
                out.append("  0x%X: %-8s %s   (返回点后续)" % (ins2.address, ins2.mnemonic, ins2.op_str))
            break
        if n_ins >= 60:
            out.append("  ... (超过 60 条, 截断)")
            break
    out.append("")

with open(os.path.join(HERE, "used_handlers_disasm.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("written used_handlers_disasm.txt, %d lines" % len(out))
