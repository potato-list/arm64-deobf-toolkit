# -*- coding: utf-8 -*-
"""精确符号执行 pointer-mode handler, 自动推导原语序列 + PC 推进。

已证实的 handler 结构 (从 op120/op123/op159/op22E/op270 完整反汇编):
- 入口: ldp xA, xB, [x8, #8]   (xA=field8, xB=field16; 或 ldp x8,x9)
- operand 读取: ldrb wN,[xP] (b0) / ldrb wN,[xP,#1] (b1) / ldrsh xN,[xP,#2] (s16hi)
                ldrh wN,[xP] (u16hi) + bfi wN,wM,#0x10,#8 (b2 拼 u32)
- 槽访问 (X24=sec64_a): ldr xN,[x24,wM,lsl#3] / str xN,[x24,wM,lsl#3]
- 内存访问: ldr xN,[xA,xC] / str xN,[xA,xC]
- PC 推进: add wN,wM,#K ; str wN,[x19|x23,#0xc]
- 出口 A: br x9  (直接跳下一 handler, 无 post)
- 出口 B: bl 358E14 ; post: ldr w8,[x19,#0xc]; add w10,w8,#1; str w10,[x19,#0xc] → 总 +1

输出: ptr_recipes.json  {op: {"pc_delta": N, "ops": [["f16","load64"],...], "native": bool}}
"""
import os, re, json, struct, zlib, sys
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
md.detail = False

X25 = 0x3E1E58
USED_OPS = [0x120, 0x123, 0x13F, 0x153, 0x154, 0x159, 0x15E, 0x199, 0x1A2,
            0x1AD, 0x1BD, 0x1CD, 0x1D2, 0x215, 0x22E, 0x267, 0x26C, 0x270,
            0x283, 0x292, 0x2A3, 0x2AA, 0x2AF, 0x2C3, 0x2CD, 0x2D9, 0x2FD,
            0x313]
# 实际在 bc 中出现的 pointer ops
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
print("bc 中出现的 pointer ops (%d): %s" % (len(bc_ops), sorted(hex(o) for o in bc_ops)))

FIELD_OF_OFF = {8: "f8", 16: "f16", 24: "f24", 32: "f32", 40: "f40"}


def rn(g):
    return g.lower()


def decode_handler(op):
    h = r64(X25 + 8 * op)
    if not h or not (0x2E0000 <= h < 0x400000):
        return None
    blob = read_va(h, 0x200)
    insns = list(md.disasm(blob, h))
    regs = {}      # reg -> ("FIELD", name) | ("REG", reg) | ("OPND", (preg, field)) 等
    opnd = {}      # reg -> ("b0"|"b1"|"hi"|"u16"|"u32", src_field)
    slot_val = {}  # 槽号临时值
    events = []    # (kind, args...)
    pc_adds = []   # (add_reg, K) 尚未配 str
    pc_delta = 0
    native = False
    post_native = False
    warns = []

    def get(reg):
        return regs.get(rn(reg))

    for idx, ins in enumerate(insns):
        m, o = ins.mnemonic, ins.op_str.replace(" ", "")
        if m == "br":
            break
        if m == "bl":
            tgt = int(o.lstrip("#"), 16)
            if tgt == 0x358E14:
                native = True
                post_native = True
                continue
            elif 0x300000 <= tgt < 0x310000:
                events.append(("helper", hex(tgt)))
                continue
            else:
                events.append(("call_other", hex(tgt)))
                continue
        if post_native:
            # post 序列: ldr w8,[x19,#0xc]; add w10,w8,#1; str w10,[x19,#0xc] → 结束
            if m == "str" and re.match(r"w\d+,\[x(19|23),#0xc\]", o):
                break
            continue
        try:
            if m == "ldp":
                mm = re.match(r"(x\d+),(x\d+),\[x8,#(0x[0-9a-f]+|\d+)\]", o)
                if mm:
                    k = int(mm.group(3), 0)
                    for gi, gg in ((1, mm.group(1)), (2, mm.group(2))):
                        fld = FIELD_OF_OFF.get(k + (gi - 1) * 8)
                        if fld:
                            regs[rn(gg)] = ("FIELD", fld)
                    continue
                warns.append("ldp? %s" % o)
                continue
            if m == "ldr":
                # a3 读取 (native): ldr w2,[x0],#8
                if re.match(r"w\d+,\[x0\],#8$", o):
                    events.append(("a3_from", "f8"))
                    continue
                # PC 读: ldr wN,[x23] / ldr wN,[x19,#0xc]
                mm = re.match(r"(w\d+),\[x23\]$", o) or \
                    re.match(r"(w\d+),\[x19,#0xc\]$", o)
                if mm:
                    regs[rn(mm.group(1))] = ("PCVAL", None)
                    continue
                # field 读: ldr xN,[x8,#8/0x10/0x18/0x20/0x28]
                mm = re.match(r"(x\d+),\[x8,#(0x[0-9a-f]+|\d+)\]$", o)
                if mm:
                    fld = FIELD_OF_OFF.get(int(mm.group(2), 0))
                    if fld:
                        regs[rn(mm.group(1))] = ("FIELD", fld)
                        continue
                # 槽读: ldr xN,[x24,wM,lsl#3]
                mm = re.match(r"(x\d+),\[x24,(w\d+),lsl#3\]", o)
                if mm:
                    src = get("w" + mm.group(2)[1:])
                    if src and src[0] == "OPND":
                        events.append(("rslot", src[1], rn(mm.group(1))))
                        regs[rn(mm.group(1))] = ("SLOTVAL", src[1])
                    elif src and src[0] == "REG":
                        events.append(("rslot_reg", src[1], rn(mm.group(1))))
                        regs[rn(mm.group(1))] = ("SLOTVAL_REG", src[1])
                    else:
                        warns.append("rslot? %s (src=%r)" % (o, src))
                    continue
                # 槽读变体: ldr xN,[x24,wM,uxtw#3]
                mm = re.match(r"(x\d+),\[x24,(w\d+),uxtw#3\]", o)
                if mm:
                    src = get("w" + mm.group(2)[1:])
                    if src and src[0] == "OPND":
                        events.append(("rslot", src[1], rn(mm.group(1))))
                        regs[rn(mm.group(1))] = ("SLOTVAL", src[1])
                        continue
                    warns.append("rslot2? %s (src=%r)" % (o, src))
                    continue
                # 内存读: ldr xN,[xA,xC] (无偏移)
                mm = re.match(r"(x\d+),\[(x\d+),(x\d+)\]$", o)
                if mm:
                    base_r = get(mm.group(2))
                    off_r = get(mm.group(3))
                    events.append(("load64",
                                   _fmt(base_r), _fmt(off_r), rn(mm.group(1))))
                    regs[rn(mm.group(1))] = ("LOAD64", len(events) - 1)
                    continue
                # b0/b1/hi operand 读
                mm = re.match(r"(w|x)\d+,\[(x\d+)(?:,#(0x[0-9a-f]+|\d+))?\]$", o)
                if mm:
                    src = get(mm.group(2))
                    off = int(mm.group(3), 0) if mm.group(3) else 0
                    if src and src[0] == "FIELD":
                        kind = {0: "b0", 1: "b1", 2: "hi"}.get(off)
                        if kind:
                            regs[rn(ins.op_str.split(",")[0])] = \
                                ("OPND", (kind, src[1]))
                            continue
                    warns.append("ldr? %s (src=%r)" % (o, src))
                    continue
                if o.startswith("x9,[x20]") or o.startswith("x12,[x20]") \
                        or o.startswith("x13,[x20]"):
                    continue  # bc base 读, 忽略
                warns.append("ldr? %s" % o)
                continue
            if m == "ldrb":
                mm = re.match(r"(w|x)\d+,\[(x\d+)(?:,#(0x[0-9a-f]+|\d+))?\]$", o)
                if mm:
                    src = get(mm.group(2))
                    off = int(mm.group(3), 0) if mm.group(3) else 0
                    if src and src[0] == "FIELD":
                        kind = {0: "b0", 1: "b1", 2: "hi"}.get(off)
                        if kind:
                            regs[rn(ins.op_str.split(",")[0])] = \
                                ("OPND", (kind, src[1]))
                            continue
                    warns.append("ldrb? %s (src=%r)" % (o, src))
                    continue
                warns.append("ldrb? %s" % o)
                continue
            if m == "ldrsh":
                mm = re.match(r"(x\d+),\[(x\d+),#2\]", o)
                if mm:
                    src = get(mm.group(2))
                    if src and src[0] == "FIELD":
                        regs[rn(mm.group(1))] = ("OPND", ("hi", src[1]))
                        continue
                warns.append("ldrsh? %s" % o)
                continue
            if m == "ldrh":
                mm = re.match(r"(w\d+),\[(x\d+)\]$", o)
                if mm:
                    src = get(mm.group(2))
                    if src and src[0] == "FIELD":
                        regs[rn(mm.group(1))] = ("OPND", ("u16", src[1]))
                        continue
                warns.append("ldrh? %s" % o)
                continue
            if m == "str":
                # PC 写: str wN,[x19,#0xc] / str wN,[x23] (X23=frame+0xC)
                mm = re.match(r"(w\d+),\[x(19,#0xc|23)\]?$", o) or \
                    re.match(r"(w\d+),\[x19,#0xc\]$", o) or \
                    re.match(r"(w\d+),\[x23\]$", o)
                if mm and (o == "%s,[x23]" % mm.group(1)
                           or o == "%s,[x19,#0xc]" % mm.group(1)):
                    w = mm.group(1)
                    if pc_adds:
                        ar, K = pc_adds[-1]
                        if ar == w:
                            pc_delta += K
                            pc_adds.pop()
                            continue
                    events.append(("pc_write", w))
                    continue
                # 槽写: str xN,[x24,wM,lsl#3] / uxtw 变体
                mm = re.match(r"(x\d+),\[x24,(w\d+),(?:lsl|uxtw)#3\]", o)
                if mm:
                    val = get(mm.group(1))
                    dst = get("w" + mm.group(2)[1:])
                    if dst and dst[0] == "OPND":
                        events.append(("wslot", dst[1], _fmt(val)))
                    elif dst and dst[0] == "REG":
                        events.append(("wslot_reg", dst[1], _fmt(val)))
                    else:
                        warns.append("wslot? %s (dst=%r)" % (o, dst))
                    continue
                # 内存写: str xN,[xA,xC]
                mm = re.match(r"(x\d+),\[(x\d+),(x\d+)\]$", o)
                if mm:
                    base_r = get(mm.group(2))
                    off_r = get(mm.group(3))
                    events.append(("store64", _fmt(base_r), _fmt(off_r),
                                   _fmt(get(mm.group(1)))))
                    continue
                warns.append("str? %s" % o)
                continue
            if m == "strb":
                # 内存写字节: strb wN,[xA,xC]
                mm = re.match(r"(w\d+),\[(x\d+),(x\d+)\]$", o)
                if mm:
                    events.append(("store8", _fmt(get(mm.group(2))),
                                   _fmt(get(mm.group(3))),
                                   _fmt(get(mm.group(1)))))
                    continue
                mm = re.match(r"(w\d+),\[(x\d+)\]$", o)
                if mm:
                    events.append(("store8", _fmt(get(mm.group(2))), "0",
                                   _fmt(get(mm.group(1)))))
                    continue
                warns.append("strb? %s" % o)
                continue
            if m == "strh":
                mm = re.match(r"(w\d+),\[(x\d+),(x\d+)\]$", o)
                if mm:
                    events.append(("store16", _fmt(get(mm.group(2))),
                                   _fmt(get(mm.group(3))),
                                   _fmt(get(mm.group(1)))))
                    continue
                warns.append("strh? %s" % o)
                continue
            if m == "add":
                # PC 推进: add wN, wM, #K (wM 常是刚读的 pc)
                mm = re.match(r"(w\d+),(w\d+),#(0x[0-9a-f]+|\d+)$", o)
                if mm:
                    pc_adds.append((mm.group(1), int(mm.group(3), 0)))
                    continue
                # lea/加法: add xN, xA, xC
                mm = re.match(r"(x\d+),(x\d+),(x\d+)$", o)
                if mm:
                    a, b, c = _fmt(get(mm.group(2))), _fmt(get(mm.group(3))), None
                    events.append(("add64", a, _fmt(get(mm.group(3))),
                                   rn(mm.group(1))))
                    regs[rn(mm.group(1))] = ("ADD64", len(events) - 1)
                    continue
                mm = re.match(r"(x\d+),(x\d+),#(0x[0-9a-f]+|\d+)$", o)
                if mm:
                    events.append(("addi64", _fmt(get(mm.group(2))),
                                   int(mm.group(3), 0), rn(mm.group(1))))
                    regs[rn(mm.group(1))] = ("ADDI", len(events) - 1)
                    continue
                warns.append("add? %s" % o)
                continue
            if m == "sub":
                mm = re.match(r"(x\d+),(x\d+),(x\d+)$", o)
                if mm:
                    events.append(("sub64", _fmt(get(mm.group(2))),
                                   _fmt(get(mm.group(3))), rn(mm.group(1))))
                    regs[rn(mm.group(1))] = ("SUB64", len(events) - 1)
                    continue
                warns.append("sub? %s" % o)
                continue
            if m in ("and", "orr", "eor", "orn", "bic", "lsl", "lsr", "asr"):
                mm = re.match(r"(w|x)(\d+),(w|x)(\d+),(w|x)(\d+)$", o)
                if mm:
                    events.append((m + "64", _fmt(get(mm.group(2) + mm.group(3))),
                                   _fmt(get(mm.group(4) + mm.group(5))),
                                   rn(mm.group(1) + mm.group(2))))
                    regs[rn(mm.group(1) + mm.group(2))] = \
                        ("ALU", len(events) - 1)
                    continue
                # lsr w11,w11,#0x10 等立即数移位: 只是字段提取, 忽略但记录
                mm = re.match(r"(w|x)\d+,(w|x)\d+,#(0x[0-9a-f]+|\d+)$", o)
                if mm and m in ("lsr", "lsl", "asr"):
                    continue
                warns.append("%s? %s" % (m, o))
                continue
            if m == "bfi":
                # bfi wA, wB, #0x10, #8: wA = u16|b2<<16 → u32 operand (b0/b1/b2/hi)
                mm = re.match(r"(w\d+),(w\d+),#0x10,#8$", o)
                if mm:
                    lo = regs.get(rn(mm.group(1)))
                    hi_b = regs.get(rn(mm.group(2)))
                    if lo and lo[0] == "OPND" and lo[1][0] == "u16":
                        regs[rn(mm.group(1))] = ("U32OPND", lo[1][1])
                    elif hi_b and hi_b[0] == "OPND":
                        regs[rn(mm.group(1))] = ("U32OPND", hi_b[1][1])
                continue
            if m in ("mov", "movz", "movk", "mvn"):
                mm = re.match(r"(w|x)\d+,(w|x)\d+$", o)
                if mm:
                    dst_r = rn(mm.group(1))
                    src_r = rn(mm.group(2))
                    if src_r in regs:
                        regs[dst_r] = regs[src_r]
                    continue
                continue
            if m == "and":
                mm = re.match(r"(w\d+),(w\d+),#0xff$", o)
                if mm:
                    src = regs.get(rn(mm.group(2)))
                    if src and src[0] == "U32OPND":
                        regs[rn(mm.group(1))] = ("OPND", ("b0", src[1]))
                        continue
                    if src and src[0] == "OPND":
                        regs[rn(mm.group(1))] = src
                        continue
                warns.append("and? %s" % o)
                continue
            if m in ("lsr", "asr"):
                mm = re.match(r"((?:w|x)\d+),((?:w|x)\d+),#(0x[0-9a-f]+|\d+)$", o)
                if mm:
                    sh = int(mm.group(3), 0)
                    src = regs.get(rn(mm.group(2)))
                    if sh == 0x10 and src and src[0] == "U32OPND":
                        regs[rn(mm.group(1))] = ("OPND", ("hi", src[1]))
                        continue
                    if src and src[0] == "OPND":
                        regs[rn(mm.group(1))] = src
                        continue
                    continue
                continue
            if m in ("orr", "eor"):
                # orr 带立即数: 忽略; 寄存器: ALU
                mm = re.match(
                    r"((?:w|x)\d+),((?:w|x)\d+),((?:w|x)\d+)$", o)
                if mm:
                    events.append((m + "64", _fmt(get(mm.group(2))),
                                   _fmt(get(mm.group(3))),
                                   rn(mm.group(1))))
                    regs[rn(mm.group(1))] = ("ALU", len(events) - 1)
                    continue
                continue
            if m == "smaddl":
                # smaddl xN, wA, wB, xC: xN = xC + wA*wB (0x30=48 槽步长)
                continue
            if m == "nop":
                continue
            if m == "cmp" or m.startswith("b.") or m == "cbz" or m == "cbnz":
                warns.append("branch: %s %s @0x%X" % (m, o, ins.address))
                break
            warns.append("unhandled: %s %s @0x%X" % (m, o, ins.address))
        except Exception as e:
            warns.append("err %s: %r" % (o, e))
    return {"op": op, "handler": h, "pc_delta": pc_delta, "native": native,
            "events": events, "warns": warns}


def _fmt(v):
    if v is None:
        return "?"
    if isinstance(v, tuple):
        if v[0] == "FIELD":
            return v[1]
        if v[0] == "OPND":
            return "%s.%s" % (v[1][1], v[1][0])
        if v[0] in ("SLOTVAL",):
            return "slot(%s)" % v[1]
        if v[0] in ("SLOTVAL_REG",):
            return "slotreg(%s)" % v[1]
        if v[0] == "LOAD64":
            return "load64#%d" % v[1]
        if v[0] in ("ADD64", "ADDI", "SUB64", "ALU"):
            return "%s#%d" % (v[0].lower(), v[1])
        if v[0] == "REG":
            return v[1]
        return repr(v)
    return str(v)


out = {}
for op in sorted(bc_ops):
    r = decode_handler(op)
    if r is None:
        print("op=0x%03X: handler 非法" % op)
        continue
    out["0x%03X" % op] = r
    print("op=0x%03X h=0x%X delta=%d native=%s" %
          (op, r["handler"], r["pc_delta"], r["native"]))
    for e in r["events"]:
        print("    ", e)
    for w in r["warns"][:4]:
        print("    WARN:", w)

json.dump(out, open(os.path.join(HERE, "ptr_recipes_raw.json"), "w"),
          indent=1, default=str)
print("\nsaved -> ptr_recipes_raw.json")
