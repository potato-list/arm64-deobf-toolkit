# -*- coding: utf-8 -*-
"""反汇编 6 个推测 opcode 的 handler (0x019E/0x01BB/0x0211/0x02A1/0x02B0/0x02C5)。"""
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
    regions.append([begin, buf])


def read_va(va, n):
    for base, buf in regions:
        if base <= va < base + len(buf):
            off = va - base
            return buf[off:off + n]
    return None


def r64(va):
    b = read_va(va, 8)
    return struct.unpack("<Q", b)[0] if b and len(b) == 8 else None


md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
X25 = 0x3E1E58
TARGET_OPS = [0x019E, 0x01BB, 0x0211, 0x02A1, 0x02B0, 0x02C5,
              0x0102, 0x0105, 0x0109, 0x010A, 0x0115, 0x0116,
              0x0125, 0x012F, 0x0133, 0x0143, 0x0144, 0x0150,
              0x0156, 0x015F, 0x0165, 0x0171, 0x0172, 0x0176,
              0x017B, 0x017C, 0x017F, 0x0181, 0x0188, 0x018B,
              0x0192, 0x0193, 0x019B, 0x01BA, 0x01C2, 0x01CA,
              0x01CB, 0x01D8, 0x01DA, 0x01DB, 0x01E7, 0x01E8,
              0x01F4, 0x01FA, 0x01FB, 0x01FC, 0x01FF, 0x0203,
              0x0207, 0x020C, 0x0213, 0x0214, 0x0217, 0x021B,
              0x0222, 0x0226, 0x022D, 0x0230, 0x023D, 0x023F,
              0x0245, 0x024A, 0x024B, 0x0254, 0x0256, 0x0268,
              0x026A, 0x0271, 0x027C, 0x0287, 0x0288, 0x028D,
              0x0291, 0x0296, 0x02BA, 0x02C7, 0x02C9, 0x02DB,
              0x02E2, 0x02E8, 0x02ED, 0x02EF, 0x02F0, 0x02F5,
              0x02F6, 0x02F7, 0x02F8, 0x02F9, 0x02FB]

out = []
for op in TARGET_OPS:
    h = r64(X25 + 8 * op)
    if not h or not (0x2E0000 <= h < 0x400000):
        out.append("### op=0x%03X handler=0x%X 非法" % (op, h or 0))
        continue
    # handler 区间: 到下一个合法 handler 入口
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
            out.append("  0x%X: %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
            break
        out.append("  0x%X: %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
    out.append("")

with open(os.path.join(HERE, "ptr_handlers_extra.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("saved -> ptr_handlers_extra.txt (%d lines)" % len(out))
