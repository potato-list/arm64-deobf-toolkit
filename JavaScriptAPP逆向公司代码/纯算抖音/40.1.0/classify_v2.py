# -*- coding: utf-8 -*-
"""v2: 自动分类 pointer-mode handler ASM, 生成 POINTER_MODE_RECIPES。
修复: 空白归一化 + 只处理 pointer-mode (high byte 0x01/0x02) + 更精准的原语识别。
"""
import re, os, json

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "handler_disasm_all.txt")

FIELD_OFF = {0x08: "f8", 0x10: "f16", 0x18: "f24", 0x20: "f32", 0x28: "f40"}

def parse_offset(s):
    s = s.strip().lstrip('#')
    if s.startswith('0x') or s.startswith('0X'):
        return int(s, 16)
    return int(s)

def norm(line):
    """归一化 ASM 行: 去地址前缀, 压缩空白"""
    line = line.strip()
    # 去地址前缀 "2f0440  "
    line = re.sub(r'^[0-9A-Fa-f]+\s+', '', line)
    # 压缩多余空白
    line = re.sub(r'\s+', ' ', line)
    return line

def classify_handler(op, addr, raw_lines):
    """Returns (pc_delta, recipe_list) or None."""
    # 只处理 pointer-mode (high byte 0x01 or 0x02)
    if (op & 0xFF00) not in (0x0100, 0x0200):
        return None

    lines = [norm(l) for l in raw_lines if l.strip() and not l.strip().startswith('===')]
    asm = '\n'.join(lines)

    # ---- Detect BL calls ----
    bl_targets = re.findall(r'BL\s+sub_([0-9A-F]+)', asm)
    is_native = any(int(t, 16) == 0x358E14 for t in bl_targets)
    helper_targets = [int(t, 16) for t in bl_targets if int(t, 16) != 0x358E14]

    # ---- Determine pc_delta ----
    pc_delta = 0
    for i in range(len(lines) - 1, -1, -1):
        if 'BR ' in lines[i]:
            for j in range(i - 1, max(i - 25, -1), -1):
                m = re.match(r'ADD\s+W\d+,\s+W\d+,\s+#(\d+)', lines[j])
                if m:
                    pc_delta = int(m.group(1))
                    break
            break

    # ---- Helper handlers (BL non-358E14, no field loads) ----
    if helper_targets and not is_native and pc_delta == 0:
        if len(helper_targets) == 1:
            return (0, [("f8", "helper_%X" % helper_targets[0])])

    # ---- Native call handlers ----
    if is_native and not helper_targets:
        # Determine which field: look for ADD X0, X8, #N before BL
        m = re.search(r'ADD\s+X0,\s+X8,\s+#(0x[0-9A-F]+|\d+)\s+.*?BL\s+sub_358E14', asm)
        if m:
            off = parse_offset(m.group(1))
            fname = FIELD_OFF.get(off, "f16")
            return (0, [(fname, "native_call")])
        # LDP X0, X?, [X8, #N] ... BL
        m = re.search(r'LDP\s+X0,\s+X\w+,\s+\[X8,#(0x[0-9A-F]+|\d+)\].*?BL\s+sub_358E14', asm)
        if m:
            off = parse_offset(m.group(1))
            fname = FIELD_OFF.get(off, "f8")
            return (0, [(fname, "native_call")])
        return (0, [("f16", "native_call")])

    # ---- Compound handlers ----
    # Track field pointer registers
    reg_to_field = {}

    for m in re.finditer(r'LDP\s+X(\d+),\s+X(\d+),\s+\[X8,#(0x[0-9A-F]+|\d+)\]', asm):
        r1, r2, off = int(m.group(1)), int(m.group(2)), parse_offset(m.group(3))
        if off in FIELD_OFF:
            reg_to_field[r1] = FIELD_OFF[off]
        if (off + 8) in FIELD_OFF:
            reg_to_field[r2] = FIELD_OFF[off + 8]

    for m in re.finditer(r'LDR\s+X(\d+),\s+\[X8,#(0x[0-9A-F]+|\d+)\]', asm):
        r, off = int(m.group(1)), parse_offset(m.group(2))
        if off in FIELD_OFF:
            reg_to_field[r] = FIELD_OFF[off]

    if not reg_to_field:
        return None

    # Find operand reads per field
    operand_reads = []
    for i, ln in enumerate(lines):
        # LDRB W?, [Xfield] - byte0
        m = re.match(r'LDRB\s+W\w+,\s+\[X(\d+)\]$', ln)
        if m and int(m.group(1)) in reg_to_field:
            operand_reads.append((i, reg_to_field[int(m.group(1))], "byte0"))
            continue
        # LDRB W?, [Xfield, #1] - byte1
        m = re.match(r'LDRB\s+W\w+,\s+\[X(\d+),#1\]', ln)
        if m and int(m.group(1)) in reg_to_field:
            operand_reads.append((i, reg_to_field[int(m.group(1))], "byte1"))
            continue
        # LDRB W?, [Xfield, #2] - byte2
        m = re.match(r'LDRB\s+W\w+,\s+\[X(\d+),#2\]', ln)
        if m and int(m.group(1)) in reg_to_field:
            operand_reads.append((i, reg_to_field[int(m.group(1))], "byte2"))
            continue
        # LDRSH X?, [Xfield, #2] - hiword
        m = re.match(r'LDRSH\s+X\w+,\s+\[X(\d+),#2\]', ln)
        if m and int(m.group(1)) in reg_to_field:
            operand_reads.append((i, reg_to_field[int(m.group(1))], "hiword"))
            continue
        # LDRH W?, [Xfield] - word
        m = re.match(r'LDRH\s+W\w+,\s+\[X(\d+)\]$', ln)
        if m and int(m.group(1)) in reg_to_field:
            operand_reads.append((i, reg_to_field[int(m.group(1))], "word"))
            continue
        # LDRH W?, [Xfield, #2] - hiword u16
        m = re.match(r'LDRH\s+W\w+,\s+\[X(\d+),#2\]', ln)
        if m and int(m.group(1)) in reg_to_field:
            operand_reads.append((i, reg_to_field[int(m.group(1))], "hiword_u"))
            continue

    if not operand_reads:
        return None

    # Group by field, determine ranges
    fields_used = []
    seen = set()
    for _, fname, _ in operand_reads:
        if fname not in seen:
            fields_used.append(fname)
            seen.add(fname)

    field_ranges = {}
    for idx, (li, fname, _) in enumerate(operand_reads):
        if fname not in field_ranges:
            field_ranges[fname] = [li, li]
        else:
            field_ranges[fname][1] = li

    # Extend ranges: each field's end = next field's start - 1
    sorted_fields = sorted(field_ranges.keys(), key=lambda f: field_ranges[f][0])
    for i, fname in enumerate(sorted_fields):
        if i + 1 < len(sorted_fields):
            field_ranges[fname][1] = max(field_ranges[fname][1],
                                         field_ranges[sorted_fields[i+1]][0] - 1)
        else:
            # Last field: extend to before dispatch
            for j in range(field_ranges[fname][1], len(lines)):
                if 'BR ' in lines[j] or 'SMADDL' in lines[j]:
                    field_ranges[fname][1] = j - 1
                    break

    recipe = []
    for fname in sorted_fields:
        start, end = field_ranges[fname]
        sub = lines[start:end+1]
        sub_asm = '\n'.join(sub)

        # Count bank reads/writes (X24 = sec64_a, X27 = sec64_b)
        br = len(re.findall(r'LDR\s+X\w+,\s+\[X24', sub_asm))
        bw = len(re.findall(r'STR\s+X\w+,\s+\[X24', sub_asm))
        # Memory ops (not bank)
        mr = len(re.findall(r'LDR\s+X\w+,\s+\[X(\d+),X(\d+)\]', sub_asm))
        mr += len(re.findall(r'LDRB\s+W\w+,\s+\[X(\d+),X(\d+)\]', sub_asm))
        mw = len(re.findall(r'STR\s+X\w+,\s+\[X(\d+),X(\d+)\]', sub_asm))
        mw8 = len(re.findall(r'STRB\s+W\w+,\s+\[X(\d+),X(\d+)\]', sub_asm))
        mw32 = len(re.findall(r'STR\s+W\w+,\s+\[X(\d+),X(\d+)\]', sub_asm))
        # Filter out bank writes from mw/mw8/mw32
        mw_real = 0
        mw8_real = 0
        mw32_real = 0
        for ln in sub:
            m = re.match(r'STR\s+X\w+,\s+\[X(\d+),X(\d+)\]', ln)
            if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
                mw_real += 1
            m = re.match(r'STRB\s+W\w+,\s+\[X(\d+),X(\d+)\]', ln)
            if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
                mw8_real += 1
            m = re.match(r'STR\s+W\w+,\s+\[X(\d+),X(\d+)\]', ln)
            if m and int(m.group(1)) not in (24, 25, 20, 23, 19, 26):
                mw32_real += 1
        mr_real = 0
        for ln in sub:
            m = re.match(r'LDR\s+X\w+,\s+\[X(\d+),X(\d+)\]', ln)
            if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
                mr_real += 1
            m = re.match(r'LDRB\s+W\w+,\s+\[X(\d+),X(\d+)\]', ln)
            if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
                mr_real += 1

        # Arithmetic
        add_x = len(re.findall(r'ADD\s+X\w+,\s+X\w+,\s+X\w+', sub_asm))
        orr = len(re.findall(r'ORR\s+X\w+,\s+X\w+,\s+X\w+', sub_asm))
        and_x = len(re.findall(r'AND\s+X\w+,\s+X\w+,\s+X\w+', sub_asm))
        eor = len(re.findall(r'EOR\s+X\w+,\s+X\w+,\s+X\w+', sub_asm))
        mvn = len(re.findall(r'MVN\s+X\w+,\s+X\w+', sub_asm))
        cmp_x = len(re.findall(r'CMP\s+X\w+,\s+X\w+', sub_asm))
        cset = len(re.findall(r'CSET\s+W\w+', sub_asm))
        lsl = len(re.findall(r'LSL\s+W\w+,\s+W\w+,\s+W\w+', sub_asm))
        sxtw = len(re.findall(r'SXTW\s+X\w+,\s+W\w+', sub_asm))
        sub_x = len(re.findall(r'SUB\s+X\w+,\s+X\w+,\s+X\w+', sub_asm))
        lsr_w = len(re.findall(r'LSR\s+W\w+,\s+W\w+,\s+W\w+', sub_asm))

        # Classify primitive
        prim = None
        if mw_real > 0 and br >= 2:
            prim = "store64"
        elif mw8_real > 0 and br >= 2:
            prim = "store8"
        elif mw32_real > 0 and br >= 2:
            prim = "store32"
        elif mr_real > 0 and br >= 1 and bw >= 1:
            if sxtw > 0:
                prim = "load32s"
            else:
                prim = "load64"
        elif br == 1 and bw == 1 and mr_real == 0 and mw_real == 0:
            if add_x >= 1:
                prim = "lea"
            else:
                prim = "mov_reg"
        elif br == 0 and bw == 1:
            prim = "load_imm"
        elif br == 2 and bw == 1:
            if add_x >= 1:
                prim = "add32"
            elif orr >= 1:
                prim = "or"
            elif and_x >= 1 and mvn >= 1:
                prim = "nor"
            elif and_x >= 1:
                prim = "and"
            elif eor >= 1:
                prim = "xor"
            elif cmp_x >= 1 and cset >= 1:
                prim = "cmp_lt"
            elif sub_x >= 1:
                prim = "sub32"
            elif lsl >= 1:
                prim = "shl"
            else:
                prim = "mov_reg"
        elif br >= 1 and bw >= 1:
            prim = "mov_reg"

        if prim is None:
            prim = "mov_reg"

        recipe.append((fname, prim))

    # Sort by field order
    fo = {"f40": 0, "f32": 1, "f24": 2, "f16": 3, "f8": 4}
    recipe.sort(key=lambda x: fo.get(x[0], 99))

    return (pc_delta, recipe)


def main():
    with open(SRC, encoding="utf-8") as f:
        content = f.read()

    blocks = re.split(r'=== op=(0x[0-9A-F]+) @ (0x[0-9A-F]+) ', content)

    results = {}
    unknowns = []

    for i in range(1, len(blocks), 3):
        op = int(blocks[i], 16)
        addr = int(blocks[i+1], 16)
        asm_text = blocks[i+2]
        raw_lines = asm_text.strip().split('\n')

        result = classify_handler(op, addr, raw_lines)
        if result:
            results[op] = result
        else:
            if (op & 0xFF00) in (0x0100, 0x0200):
                unknowns.append((op, addr))

    # Output
    print("# Auto-generated POINTER_MODE_RECIPES v2")
    print("# Pointer-mode: %d classified, %d unknown" % (len(results), len(unknowns)))
    print()

    for op, (pc_delta, recipe) in sorted(results.items()):
        print("0x%04X: (%d, %s)," % (op, pc_delta, recipe))

    print()
    print("# === Unknowns (%d) ===" % len(unknowns))
    for op, addr in sorted(unknowns):
        print("# 0x%04X @ 0x%X" % (op, addr))

    # Save JSON
    out = {}
    for op, (pc_delta, recipe) in results.items():
        out["0x%04X" % op] = {"pc_delta": pc_delta, "recipe": recipe}
    with open(os.path.join(HERE, "recipes_auto.json"), "w") as f:
        json.dump(out, f, indent=2)

    print("\n# Saved to recipes_auto.json")


if __name__ == "__main__":
    main()
