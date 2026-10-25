# -*- coding: utf-8 -*-
"""符号化解码 pointer-mode handler v2: 寄存器归一化 (w/x 同名), 完整模式覆盖。
输出每个 opcode 的原语序列/PC推进/native调用, 用于重写 POINTER_MODE_RECIPES。"""
import os, json, struct, zlib, re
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

USED = {
    0x120: 0x2EF32C, 0x123: 0x2EF460, 0x13F: 0x2F043C, 0x153: 0x2F10B8,
    0x154: 0x2F113C, 0x159: 0x2F137C, 0x15E: 0x2F17A8, 0x199: 0x2F367C,
    0x1A2: 0x2F3B50, 0x1AD: 0x2F4268, 0x1BD: 0x2F4AA4, 0x1CD: 0x2F53E4,
    0x1D2: 0x2F55C4, 0x215: 0x2F78A0, 0x22E: 0x2F875C, 0x267: 0x2FA4D8,
    0x26C: 0x2FA7A4, 0x270: 0x2FAA08, 0x283: 0x2FB3FC, 0x292: 0x2FBC38,
    0x2A3: 0x2FC3D8, 0x2AA: 0x2FC828, 0x2AF: 0x2FCA90, 0x2C3: 0x2FD540,
    0x2CD: 0x2FDAF0, 0x2D9: 0x2FE08C, 0x2FD: 0x2FF408, 0x313: 0x2FFFA0,
}

FIELD_OF_OFF = {8: "f8", 16: "f16", 24: "f24", 32: "f32", 40: "f40"}


def rn(r):
    """归一化寄存器名: x11/w11 -> r11"""
    return "r" + re.sub(r"^[wx]", "", r)


def decode(entry):
    blob = read_va(entry, 0x300)
    insns = list(md.disasm(blob, entry))
    regs = {}
    events = []
    warns = []
    pc_val = 0
    seen_br = False
    n = 0
    for ins in insns:
        n += 1
        if n > 120 or seen_br:
            break
        m = ins.mnemonic
        o = ins.op_str.replace(" ", "")
        try:
            if m == "ldp":
                mm = re.match(r"(x\d+),(x\d+),\[x8,#(0x[0-9a-f]+|\d+)\]", o)
                if mm:
                    k = int(mm.group(3), 0)
                    for gi, gg in ((1, mm.group(1)), (2, mm.group(2))):
                        fld = FIELD_OF_OFF.get(k + (gi - 1) * 8)
                        if fld:
                            regs[rn(gg)] = ("OPTR", fld)
                    continue
                warns.append("ldp? %s" % o)
                continue
            if m in ("ldr", "ldrb", "ldrh", "ldrsh", "ldrsw"):
                # 带后缀: ldr w2,[x0],#8
                mm = re.match(r"(x\d+|w\d+),\[(x\d+)\],#(0x[0-9a-f]+|\d+)$", o)
                if mm:
                    dst, base, inc = mm.group(1), mm.group(2), int(mm.group(3), 0)
                    sv = regs.get(rn(base))
                    if sv and sv[0] == "OPTR" and inc == 8:
                        regs[rn(base)] = ("OPTR", sv[1])  # 保持
                        if dst == "w2":
                            regs["r2"] = ("A3", sv[1])
                        continue
                mm = re.match(r"(x\d+|w\d+),\[(x\d+)(?:,#(0x[0-9a-f]+|\d+))?\]", o)
                if not mm:
                    continue
                dst, base = mm.group(1), mm.group(2)
                offk = int(mm.group(3), 0) if mm.group(3) else 0
                d = rn(dst)
                sv = regs.get(rn(base))
                if sv and sv[0] == "OPTR":
                    if m == "ldrb":
                        regs[d] = ("B", sv[1], offk)
                    elif m == "ldrh" and offk == 0:
                        regs[d] = ("H0", sv[1])
                    elif m == "ldrsh" and offk == 2:
                        regs[d] = ("OFF", sv[1])
                    elif m == "ldr" and offk == 0:
                        regs[d] = ("QW", sv[1])
                    else:
                        regs[d] = ("UNK",)
                    continue
                if base == "x19" and offk == 0xC and dst.startswith("w"):
                    regs[d] = ("PC", pc_val)
                    continue
                if base == "x23" and offk == 0 and dst.startswith("w"):
                    regs[d] = ("PC", pc_val)
                    continue
                if base == "x20" and offk == 0:
                    regs[d] = ("BCBASE",)
                    continue
                if base == "x8":
                    fld = FIELD_OF_OFF.get(offk)
                    if fld and m == "ldr":
                        regs[d] = ("OPTR", fld)
                        continue
                if base in ("x9", "x10", "x11", "x12", "x13", "x14") and m == "ldr":
                    v2 = regs.get(rn(base))
                    if v2 and v2[0] == "OPTR" and offk == 8:
                        # OPTR+8 -> 表指针槽 (native p1)
                        regs[d] = ("P1SLOT", v2[1])
                        continue
                regs[d] = ("UNK",)
                continue
            if m == "bfi":
                mm = re.match(r"(w\d+),(w\d+),#0x10,#8", o)
                if mm:
                    a, b = rn(mm.group(1)), rn(mm.group(2))
                    va, vb = regs.get(a), regs.get(b)
                    if va and va[0] == "H0" and vb and vb[0] == "B" and vb[2] == 2:
                        regs[a] = ("DESC3", va[1])
                        continue
                    if va and va[0] == "H0" and vb and vb[0] == "B" and vb[2] == 0:
                        regs[a] = ("H0B0", va[1])
                        continue
                warns.append("bfi? %s" % o)
                continue
            if m == "and" and re.match(r"r\d+,(r\d+),#0xff$", rn(o).replace("r", "r", 1)) or (m == "and"):
                mm = re.match(r"(w\d+),(w\d+),#0xff$", o)
                if mm:
                    a, b = rn(mm.group(1)), rn(mm.group(2))
                    vb = regs.get(b)
                    if vb and vb[0] in ("H0", "DESC3"):
                        regs[a] = ("B", vb[1], 0)
                    else:
                        regs[a] = ("UNK",)
                    continue
            if m == "ubfx":
                mm = re.match(r"(w\d+),(w\d+),#8,#8", o)
                if mm:
                    a, b = rn(mm.group(1)), rn(mm.group(2))
                    vb = regs.get(b)
                    if vb and vb[0] in ("H0", "DESC3"):
                        regs[a] = ("B", vb[1], 1)
                    else:
                        regs[a] = ("UNK",)
                    continue
            if m == "lsr":
                mm = re.match(r"(w\d+),(w\d+),#0x10$", o)
                if mm:
                    a, b = rn(mm.group(1)), rn(mm.group(2))
                    vb = regs.get(b)
                    if vb and vb[0] in ("H0", "DESC3"):
                        regs[a] = ("B", vb[1], 2)
                    else:
                        regs[a] = ("UNK",)
                    continue
                mm = re.match(r"(w\d+),(w\d+),(w\d+)$", o)
                if mm:
                    a, b, c = [rn(x) for x in mm.groups()]
                    vb = regs.get(b)
                    if vb and vb[0] == "REG":
                        regs[a] = ("ALU", "lsr", vb, regs.get(c, ("UNK",)))
                    else:
                        regs[a] = ("UNK",)
                    continue
            if m == "ldr" and o.split(",")[0].startswith("x"):
                mm = re.match(r"(x\d+),\[x24,(x\d+|w\d+),(?:lsl|uxtw)#3\]", o)
                if mm:
                    a, b = rn(mm.group(1)), rn(mm.group(2))
                    vb = regs.get(b)
                    if vb and vb[0] == "B":
                        regs[a] = ("REG", vb[1], vb[2])
                    else:
                        regs[a] = ("UNK",)
                    continue
                mm = re.match(r"(x\d+),\[(x\d+)(?:,(x\d+))?\]$", o)
                if mm:
                    a, t, ix = rn(mm.group(1)), mm.group(2), mm.group(3)
                    vt = regs.get(t)
                    if vt and vt[0] == "REG":
                        if ix:
                            vi = regs.get(rn(ix))
                            if vi and vi[0] == "OFF":
                                regs[a] = ("LOAD64", vt[1], vi[1])
                            else:
                                regs[a] = ("LOAD64", vt[1], "dyn")
                        else:
                            regs[a] = ("LOAD64", vt[1], 0)
                        continue
                    if t == "x25":
                        continue  # handler 表
                    if vt and vt[0] == "P1SLOT":
                        regs[a] = ("P1", vt[1])
                        continue
                    regs[a] = ("UNK",)
                    continue
            if m == "add":
                mm = re.match(r"(x\d+),(x\d+),(x\d+)$", o)
                if mm:
                    a, t, s = rn(mm.group(1)), mm.group(2), mm.group(3)
                    vt, vs = regs.get(t), regs.get(s)
                    if vt and vt[0] == "REG" and vs and vs[0] == "OFF":
                        regs[a] = ("LEA", vt[1], vs[1])
                        continue
                    if vt and vt[0] == "REG" and vs and vs[0] == "REG":
                        regs[a] = ("ADDREG", vt, vs)
                        continue
                    if vt and vt[0] == "BCBASE":
                        regs[a] = ("NEXT",)
                        continue
                    regs[a] = ("UNK",)
                    continue
                mm = re.match(r"(x\d+),(x\d+),#(0x[0-9a-f]+|\d+)$", o)
                if mm:
                    a, t, k = rn(mm.group(1)), mm.group(2), int(mm.group(3), 0)
                    vt = regs.get(t)
                    if t == "x8" and FIELD_OF_OFF.get(k):
                        regs[a] = ("OPTR", FIELD_OF_OFF[k])
                        continue
                    if vt and vt[0] == "PC":
                        regs[a] = ("PC", vt[1] + k)
                        continue
                    if vt and vt[0] in ("BCBASE", "NEXT"):
                        regs[a] = ("NEXT",)
                        continue
                    regs[a] = ("UNK",)
                    continue
                mm = re.match(r"(w\d+),(w\d+),(w\d+)$", o)
                if mm:
                    a, b, c = [rn(x) for x in mm.groups()]
                    vb = regs.get(b)
                    if vb and vb[0] == "PC":
                        vc = regs.get(c)
                        addk = vc[1] if vc and vc[0] == "PC" else 1
                        regs[a] = ("PC", vb[1] + addk)
                        continue
                    regs[a] = ("UNK",)
                    continue
                mm = re.match(r"(w\d+),(w\d+),#(0x[0-9a-f]+|\d+)$", o)
                if mm:
                    a, b, k = rn(mm.group(1)), mm.group(2), int(mm.group(3), 0)
                    vb = regs.get(b)
                    if vb and vb[0] == "PC":
                        regs[a] = ("PC", vb[1] + k)
                        continue
                    regs[a] = ("UNK",)
                    continue
                continue
            if m == "mov":
                mm = re.match(r"(x\d+|w\d+),(x\d+|w\d+)$", o)
                if mm:
                    a, b = rn(mm.group(1)), rn(mm.group(2))
                    if b in regs:
                        regs[a] = regs[b]
                    continue
                continue
            if m in ("movk", "movz", "nop", "smaddl", "adrp", "sxtw", "sxth", "uxtw", "rev16", "rbit"):
                continue
            if m == "str" and o.split(",")[0].startswith("x"):
                mm = re.match(r"(x\d+),\[x24,(x\d+|w\d+),(?:lsl|uxtw)#3\]$", o)
                if mm:
                    a, b = rn(mm.group(1)), rn(mm.group(2))
                    va, vb = regs.get(a), regs.get(b)
                    if vb and vb[0] == "B" and va:
                        if va[0] == "REG" and va[2] == 0:
                            events.append(("mov_reg", va[1], (vb[1], vb[2])))
                        elif va[0] == "LOAD64":
                            events.append(("load64", va[1], (vb[1], vb[2])))
                        elif va[0] == "LEA":
                            events.append(("lea", va[1], (vb[1], vb[2])))
                        elif va[0] == "ALU":
                            events.append(("alu", va[1], va[2], va[3], (vb[1], vb[2])))
                        elif va[0] == "ADDREG":
                            events.append(("addreg", va[1], va[2], (vb[1], vb[2])))
                        elif va[0] == "QW":
                            events.append(("qw_move", va[1], (vb[1], vb[2])))
                        elif va[0] == "P1":
                            events.append(("p1_store", va[1], (vb[1], vb[2])))
                        else:
                            events.append(("regwrite_unk", str(va), (vb[1], vb[2])))
                    continue
                mm = re.match(r"(x\d+),\[(x\d+),(x\d+)\]$", o)
                if mm:
                    a, t, ix = rn(mm.group(1)), mm.group(2), mm.group(3)
                    vt, vi = regs.get(t), regs.get(rn(ix))
                    va = regs.get(a)
                    if vt and vt[0] == "REG" and vi and vi[0] == "OFF":
                        src = "reg"
                        if va and va[0] == "LOAD64":
                            src = "load64_fwd"
                        events.append(("store64", vt[1], src))
                        continue
                    warns.append("str? %s" % o)
                    continue
                continue
            if m == "str" and o.split(",")[0].startswith("w"):
                mm = re.match(r"(w\d+),\[(x\d+)(?:,#(0x[0-9a-f]+|\d+))?\]$", o)
                if mm:
                    a, b = rn(mm.group(1)), mm.group(2)
                    offk = int(mm.group(3), 0) if mm.group(3) else 0
                    va = regs.get(a)
                    if b in ("x19", "x23") and offk in (0, 0xC):
                        if va and va[0] == "PC":
                            events.append(("pc_adv", va[1]))
                            pc_val = va[1]
                        continue
                    if b == "x26":
                        continue
                    if va and va[0] == "REG":
                        events.append(("store32", va[1], None))
                        continue
                    continue
                mm = re.match(r"(w\d+),\[(x\d+),(x\d+|w\d+)\]$", o)
                if mm:
                    a, t = rn(mm.group(1)), mm.group(2)
                    vi = regs.get(rn(mm.group(3)))
                    va = regs.get(a)
                    vt = regs.get(t)
                    if vt and vt[0] == "REG":
                        events.append(("store32", vt[1], "off_dyn" if (vi and vi[0] == "OFF") else "off?"))
                    continue
                continue
            if m == "strb":
                continue
            if m == "bl":
                tgt = int(o.lstrip("#"), 16)
                x0v = regs.get("r0")
                a3src = None
                if x0v and x0v[0] == "OPTR_PLUS8_X0":
                    a3src = x0v[1]
                r2 = regs.get("r2")
                if r2 and r2[0] == "A3":
                    a3src = (a3src, r2[1]) if a3src else ("a3_from", r2[1])
                if tgt == 0x358E14:
                    events.append(("native", str(a3src)))
                elif 0x300000 <= tgt < 0x310000:
                    events.append(("helper", hex(tgt)))
                else:
                    events.append(("call_other", hex(tgt)))
                continue
            if m == "blr":
                events.append(("blr",))
                continue
            if m in ("br", "ret"):
                seen_br = True
                continue
            if m in ("eor", "orr", "sub", "lsl", "asr", "ror", "and", "mul") and o.split(",")[0].startswith("x"):
                mm = re.match(r"(x\d+),(x\d+),(x\d+)$", o)
                if mm:
                    a, t, s = rn(mm.group(1)), mm.group(2), mm.group(3)
                    vt, vs = regs.get(t), regs.get(s)
                    if vt and vt[0] == "REG" and vs and vs[0] in ("REG", "B", "OFF"):
                        regs[a] = ("ALU", m, vt, vs)
                    else:
                        regs[a] = ("UNK",)
                    continue
            if m in ("cmp", "cset", "csel", "fcmp", "tst", "ccmp", "stur", "ldur", "fmov", "fcvtzs", "scvtf", "ubfx", "sbfx", "extr"):
                mm = re.match(r"(w\d+|x\d+),", o)
                if mm and m in ("cset", "csel", "fmov", "fcvtzs"):
                    regs.setdefault(rn(mm.group(1)), ("UNK",))
                continue
            if m.startswith("b.") or m == "b" or m == "cbz" or m == "cbnz" or m == "tbz" or m == "tbnz":
                warns.append("branch: %s %s @0x%X" % (m, o, ins.address))
                continue
            warns.append("unhandled: %s %s @0x%X" % (m, o, ins.address))
        except Exception as e:
            warns.append("err %s: %s" % (o, e))
    return events, warns


for op in sorted(USED):
    ev, warns = decode(USED[op])
    print("op=0x%03X h=0x%X" % (op, USED[op]))
    for e in ev:
        print("   ", e)
    if warns:
        print("    WARN:", warns)
    print()
