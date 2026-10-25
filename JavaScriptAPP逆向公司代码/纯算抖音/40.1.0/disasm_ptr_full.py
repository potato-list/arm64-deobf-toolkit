# -*- coding: utf-8 -*-
"""全部 pointer-mode handler 完整反汇编 (直到尾部 br / 下一 handler 入口)。"""
import os, json, struct, zlib
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "main_entry")
with open(os.path.join(IMG, "manifest.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)
regions = []
for r in manifest["regions"]:
    begin = int(r["begin"], 0)
    buf = zlib.decompress(open(os.path.join(IMG, r["file"]), "rb").read())
    regions.append((begin, buf))


def read_va(va, n):
    for base, buf in regions:
        if base <= va < base + len(buf):
            off = va - base
            return buf[off:off + n]
    return b""


md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
X25 = 0x3E1E58


def r64(va):
    b = read_va(va, 8)
    return struct.unpack("<Q", b)[0] if b and len(b) == 8 else 0


# bc 中出现的 pointer ops
bc_base = int(manifest["bc_base"], 0)
avail = 0
for base, buf in regions:
    if base <= bc_base < base + len(buf):
        avail = base + len(buf) - bc_base
        break
bc = read_va(bc_base, avail)
bc_ops = set()
for pc in range(avail // 48):
    op = struct.unpack_from("<H", bc, pc * 48)[0]
    if op & 0xFF00:
        bc_ops.add(op)

out = []
for op in sorted(bc_ops):
    h = r64(X25 + 8 * op)
    if not (0x2E0000 <= h < 0x400000):
        out.append("### op=0x%03X handler 0x%X 非法" % (op, h))
        continue
    # handler 区间: 到下一个合法 handler 入口或最多 0x180 字节
    nxt = 0x400000
    for op2 in range(op + 1, 0x400):
        h2 = r64(X25 + 8 * op2)
        if h2 and 0x2E0000 <= h2 < 0x400000 and h2 > h:
            nxt = min(nxt, h2)
    size = min(nxt - h, 0x180)
    out.append("### op=0x%03X handler=0x%X size=0x%X ===" % (op, h, size))
    blob = read_va(h, size)
    for ins in md.disasm(blob, h):
        mark = ""
        if ins.mnemonic == "bl" and "0x358e14" in ins.op_str:
            mark = "   <<< BL 358E14"
        if ins.mnemonic == "br":
            mark = "   <<< BR (tail dispatch)"
            out.append("  0x%X: %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
            break
        out.append("  0x%X: %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
    out.append("")

open(os.path.join(HERE, "ptr_handlers_full.txt"), "w", encoding="utf-8").write(
    "\n".join(out))
print("saved -> ptr_handlers_full.txt (%d lines)" % len(out))
