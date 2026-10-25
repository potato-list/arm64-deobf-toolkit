# -*- coding: utf-8 -*-
"""自动分类 pointer-mode handler ASM, 生成 POINTER_MODE_RECIPES。

策略:
  1. 解析 handler_disasm_all.txt 中每个 handler 的 ASM
  2. 识别 helper (BL sub_XXX, 非 358E14) / native_call (BL 358E14) / compound
  3. 对 compound: 跟踪 field 指针加载 + bank/mem 操作, 分类每个 block 的原语
  4. pc_delta = 最后一个 ADD W?,W?,#N (在 BR 前) 的立即数; 若无则 0 (helper)
"""
import re, sys, os, json

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "handler_disasm_all.txt")

# field offset -> name
FIELD_OFF = {0x08: "f8", 0x10: "f16", 0x18: "f24", 0x20: "f32", 0x28: "f40"}

def parse_offset(s):
    """Parse '#0x10' or '#8' -> int"""
    s = s.strip().lstrip('#')
    if s.startswith('0x') or s.startswith('0X'):
        return int(s, 16)
    return int(s)

def classify_handler(op, addr, lines):
    """Returns (pc_delta, recipe_list) or None if unclassifiable."""
    asm = '\n'.join(lines)

    # ---- Detect BL calls ----
    bl_targets = re.findall(r'BL\s+sub_([0-9A-F]+)', asm)
    is_native = any(int(t, 16) == 0x358E14 for t in bl_targets)
    helper_targets = [int(t, 16) for t in bl_targets if int(t, 16) != 0x358E14]

    # ---- Determine pc_delta ----
    # Find the last "ADD W?, W?, #N" that's followed by "STR W?, [X23]" or "STR W?, [X19,#0xC]"
    # and comes before "BR"
    pc_delta = None
    lines_stripped = [l.strip() for l in lines]
    for i in range(len(lines_stripped) - 1, -1, -1):
        ln = lines_stripped[i]
        if 'BR' in ln and 'X' in ln:
            # Found dispatch, look backwards for ADD
            for j in range(i - 1, max(i - 20, -1), -1):
                m = re.match(r'[0-9A-F]+\s+ADD\s+W\d+,\s+W\d+,\s+#(\d+)', lines_stripped[j])
                if m:
                    pc_delta = int(m.group(1))
                    break
            break
    if pc_delta is None:
        pc_delta = 0  # helper: no PC advance in handler

    # ---- Helper handlers ----
    if helper_targets and not is_native:
        if len(helper_targets) == 1:
            haddr = helper_targets[0]
            return (0, [("f8", "helper_%X" % haddr)])
        else:
            return None  # multiple helpers, needs manual

    # ---- Native call handlers ----
    if is_native:
        # Determine which field: look for ADD X0, X8, #N before BL
        m = re.search(r'ADD\s+X0,\s+X8,\s+#(0x[0-9A-F]+|\d+).*?BL\s+sub_358E14', asm, re.DOTALL)
        if m:
            off = parse_offset(m.group(1))
            fname = FIELD_OFF.get(off, "f8")
            return (0, [(fname, "native_call")])
        # Or LDP X0, X9, [X8, #8] pattern
        m = re.search(r'LDP\s+X0,\s+X\w+,\s+\[X8,#(0x[0-9A-F]+|\d+)\].*?BL\s+sub_358E14', asm, re.DOTALL)
        if m:
            off = parse_offset(m.group(1))
            fname = FIELD_OFF.get(off, "f8")
            return (0, [(fname, "native_call")])
        return (0, [("f8", "native_call")])  # default

    # ---- Compound handlers ----
    # Track field pointer registers
    reg_to_field = {}  # reg_num -> field_name

    # Parse LDP: LDP Xa, Xb, [X8, #N] -> Xa=field(N), Xb=field(N+8)
    for m in re.finditer(r'LDP\s+X(\d+),\s+X(\d+),\s+\[X8,#(0x[0-9A-F]+|\d+)\]', asm):
        r1, r2, off = int(m.group(1)), int(m.group(2)), parse_offset(m.group(3))
        if off in FIELD_OFF:
            reg_to_field[r1] = FIELD_OFF[off]
        if (off + 8) in FIELD_OFF:
            reg_to_field[r2] = FIELD_OFF[off + 8]

    # Parse LDR: LDR Xa, [X8, #N] -> Xa=field(N)
    for m in re.finditer(r'LDR\s+X(\d+),\s+\[X8,#(0x[0-9A-F]+|\d+)\]', asm):
        r, off = int(m.group(1)), parse_offset(m.group(2))
        if off in FIELD_OFF:
            reg_to_field[r] = FIELD_OFF[off]

    # Count operations per field
    # Strategy: walk through lines, track which field register is "active"
    # A "block" starts when we read operand bytes from a field pointer register
    # and ends when the next field pointer's operand bytes are read

    # Find all operand byte reads and which field they belong to
    # Pattern: LDRB W?, [Xfield] or LDRB W?, [Xfield, #1] or LDRSH X?, [Xfield, #2]
    # or LDRH W?, [Xfield] or LDRH W?, [Xfield, #2]

    # Track which registers hold field pointers
    # Also track "mov X8, X10" which reassigns X8 to next instruction (end of operand processing)

    # Simpler approach: count global features and divide by number of blocks
    n_fields = len(set(reg_to_field.values()))
    if n_fields == 0:
        # No field loads - might be a packed-mode handler or special
        return None

    # Count bank reads/writes
    bank_reads = len(re.findall(r'LDR\s+X\w+,\s+\[X24[,\]]', asm))
    bank_writes = len(re.findall(r'STR\s+X\w+,\s+\[X24[,\]]', asm))
    # Also count W register bank access (for 32-bit)
    bank_reads += len(re.findall(r'LDR\s+W\w+,\s+\[X26[,\]]', asm))  # main32 bank
    bank_writes += len(re.findall(r'STR\s+W\w+,\s+\[X26[,\]]', asm))
    # sec64_b bank (X27, for float ops)
    bank_reads += len(re.findall(r'LDR\s+X\w+,\s+\[X27[,\]]', asm))
    bank_writes += len(re.findall(r'STR\s+X\w+,\s+\[X27[,\]]', asm))

    # Count memory reads/writes (not bank, not dispatch)
    # Memory ops: LDR/STR X?, [Xreg, Xreg] where reg is not X24/X25/X20/X23/X19
    mem_reads = 0
    mem_writes = 0
    mem_write8 = 0
    mem_write32 = 0
    for ln in lines_stripped:
        # STR X?, [X?, X?] - memory write 64-bit
        m = re.match(r'[0-9A-F]+\s+STR\s+X\w+,\s+\[X(\d+),X(\d+)\]', ln)
        if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
            mem_writes += 1
            continue
        # STRB W?, [X?, X?] - memory write 8-bit
        m = re.match(r'[0-9A-F]+\s+STRB\s+W\w+,\s+\[X(\d+),X(\d+)\]', ln)
        if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
            mem_write8 += 1
            continue
        # STR W?, [X?, X?] - memory write 32-bit
        m = re.match(r'[0-9A-F]+\s+STR\s+W\w+,\s+\[X(\d+),X(\d+)\]', ln)
        if m and int(m.group(1)) not in (24, 25, 20, 23, 19, 26):
            mem_write32 += 1
            continue
        # LDR X?, [X?, X?] - memory read 64-bit
        m = re.match(r'[0-9A-F]+\s+LDR\s+X\w+,\s+\[X(\d+),X(\d+)\]', ln)
        if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
            mem_reads += 1
            continue
        # LDRB W?, [X?, X?] - memory read 8-bit
        m = re.match(r'[0-9A-F]+\s+LDRB\s+W\w+,\s+\[X(\d+),X(\d+)\]', ln)
        if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
            mem_reads += 1
            continue
        # LDR W?, [X?, X?] - memory read 32-bit
        m = re.match(r'[0-9A-F]+\s+LDR\s+W\w+,\s+\[X(\d+),X(\d+)\]', ln)
        if m and int(m.group(1)) not in (24, 25, 20, 23, 19, 26):
            mem_reads += 1
            continue

    # Count arithmetic ops (between bank values, not PC-related)
    n_add = len(re.findall(r'ADD\s+X\w+,\s+X\w+,\s+X\w+', asm))
    n_orr = len(re.findall(r'ORR\s+X\w+,\s+X\w+,\s+X\w+', asm))
    n_and = len(re.findall(r'AND\s+X\w+,\s+X\w+,\s+X\w+', asm))
    n_eor = len(re.findall(r'EOR\s+X\w+,\s+X\w+,\s+X\w+', asm))
    n_mvn = len(re.findall(r'MVN\s+X\w+,\s+X\w+', asm))
    n_cmp = len(re.findall(r'CMP\s+X\w+,\s+X\w+', asm))
    n_cset = len(re.findall(r'CSET\s+W\w+', asm))
    n_lsl = len(re.findall(r'LSL\s+W\w+,\s+W\w+,\s+W\w+', asm))
    n_sxtw = len(re.findall(r'SXTW\s+X\w+,\s+W\w+', asm))
    n_sub = len(re.findall(r'SUB\s+X\w+,\s+X\w+,\s+X\w+', asm))

    # Now classify each field's primitive
    # We need to associate operations with specific fields
    # Strategy: for each field, find the "block" of instructions that use that field's pointer

    # Find all operand reads grouped by field
    field_ops = {}  # field_name -> {reads, writes, mem_reads, mem_writes, arith}

    # Walk through lines tracking active field
    # A field becomes "active" when its pointer register is used to read operand bytes
    # It becomes "inactive" when another field's pointer is used

    # Simpler: for each field pointer register, find the instruction range where
    # that register's operand bytes are being read and used

    # Track all operand byte reads and their associated field
    operand_reads = []  # list of (line_idx, field_name, byte_type)
    for i, ln in enumerate(lines_stripped):
        # LDRB W?, [Xfield] or LDRB W?, [Xfield, #1] or LDRB W?, [Xfield, #2]
        m = re.match(r'[0-9A-F]+\s+LDRB\s+W\w+,\s+\[X(\d+)\]', ln)
        if m:
            r = int(m.group(1))
            if r in reg_to_field:
                operand_reads.append((i, reg_to_field[r], "byte0"))
                continue
        m = re.match(r'[0-9A-F]+\s+LDRB\s+W\w+,\s+\[X(\d+),#1\]', ln)
        if m:
            r = int(m.group(1))
            if r in reg_to_field:
                operand_reads.append((i, reg_to_field[r], "byte1"))
                continue
        m = re.match(r'[0-9A-F]+\s+LDRB\s+W\w+,\s+\[X(\d+),#2\]', ln)
        if m:
            r = int(m.group(1))
            if r in reg_to_field:
                operand_reads.append((i, reg_to_field[r], "byte2"))
                continue
        # LDRSH X?, [Xfield, #2] - hiword
        m = re.match(r'[0-9A-F]+\s+LDRSH\s+X\w+,\s+\[X(\d+),#2\]', ln)
        if m:
            r = int(m.group(1))
            if r in reg_to_field:
                operand_reads.append((i, reg_to_field[r], "hiword"))
                continue
        # LDRH W?, [Xfield] - word (byte0 | byte1<<8)
        m = re.match(r'[0-9A-F]+\s+LDRH\s+W\w+,\s+\[X(\d+)\]', ln)
        if m:
            r = int(m.group(1))
            if r in reg_to_field:
                operand_reads.append((i, reg_to_field[r], "word"))
                continue
        # LDRH W?, [Xfield, #2] - hiword (u16)
        m = re.match(r'[0-9A-F]+\s+LDRH\s+W\w+,\s+\[X(\d+),#2\]', ln)
        if m:
            r = int(m.group(1))
            if r in reg_to_field:
                operand_reads.append((i, reg_to_field[r], "hiword_u"))
                continue
        # LDRSH X?, [Xfield, #2] already handled above

    # Group operand reads by field
    fields_used = []
    seen_fields = set()
    for _, fname, _ in operand_reads:
        if fname not in seen_fields:
            fields_used.append(fname)
            seen_fields.add(fname)

    # For each field, determine the primitive by looking at the operations
    # in the instruction range around its operand reads
    # This is a simplification - we look at the overall operation counts per field block

    recipe = []

    # Alternative simpler approach: classify the WHOLE handler based on global counts
    # and assign primitives to fields in order (f32, f24, f16, f8)
    n_primitives = pc_delta - 1 if pc_delta > 0 else 0

    if n_primitives <= 0 and not helper_targets:
        return None

    if n_primitives == 0:
        # Helper or single-op with no PC advance
        return (0, [("f8", "helper_%X" % helper_targets[0])]) if helper_targets else None

    # Classify each primitive slot
    # We know: total bank_reads, bank_writes, mem_reads, mem_writes, etc.
    # And n_primitives slots to fill

    # Common primitive signatures:
    # mov_reg: 1 bank_read + 1 bank_write
    # load64: 1 bank_read + 1 mem_read + 1 bank_write
    # store64: 2 bank_reads + 1 mem_write
    # store32: 2 bank_reads + 1 mem_write32
    # store8: 2 bank_reads + 1 mem_write8
    # lea: 1 bank_read + 1 add + 1 bank_write
    # load_imm: 0 bank_read + 1 bank_write (from hiword)
    # add32: 2 bank_reads + 1 add + 1 bank_write
    # or: 2 bank_reads + 1 orr + 1 bank_write
    # and: 2 bank_reads + 1 and + 1 bank_write
    # xor: 2 bank_reads + 1 eor + 1 bank_write
    # nor: 2 bank_reads + 1 and + 1 mvn + 1 bank_write
    # cmp_lt: 2 bank_reads + 1 cmp + 1 cset + 1 bank_write
    # load32s: 1 bank_read + 1 mem_read + 1 sxtw + 1 bank_write

    # Try to match global counts to combinations of primitives
    # This is a constraint satisfaction problem - let's use a greedy approach

    # For now, use field order (f32, f24, f16, f8) and assign primitives
    # based on per-field operation analysis

    # Per-field analysis: for each field, find its instruction range
    # and count operations within that range
    field_ranges = {}  # field_name -> (start_line, end_line)
    for idx, (line_idx, fname, _) in enumerate(operand_reads):
        if fname not in field_ranges:
            field_ranges[fname] = [line_idx, line_idx]
        else:
            field_ranges[fname][1] = line_idx

    # Extend each field's range to just before the next field's first read
    sorted_fields = sorted(field_ranges.keys(), key=lambda f: field_ranges[f][0])
    for i, fname in enumerate(sorted_fields):
        if i + 1 < len(sorted_fields):
            next_start = field_ranges[sorted_fields[i + 1]][0]
            field_ranges[fname][1] = next_start - 1
        else:
            # Last field: extend to just before dispatch (BR or SMADDL)
            for j in range(field_ranges[fname][1], len(lines_stripped)):
                if 'BR' in lines_stripped[j] or 'SMADDL' in lines_stripped[j]:
                    field_ranges[fname][1] = j - 1
                    break

    # Count operations per field range
    for fname in sorted_fields:
        start, end = field_ranges[fname]
        sub_asm = '\n'.join(lines_stripped[start:end+1])

        f_bank_read = len(re.findall(r'LDR\s+X\w+,\s+\[X24[,\]]', sub_asm))
        f_bank_write = len(re.findall(r'STR\s+X\w+,\s+\[X24[,\]]', sub_asm))
        f_mem_read = 0
        f_mem_write = 0
        f_mem_write8 = 0
        f_mem_write32 = 0
        for ln in lines_stripped[start:end+1]:
            m = re.match(r'[0-9A-F]+\s+LDR\s+X\w+,\s+\[X(\d+),X(\d+)\]', ln)
            if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
                f_mem_read += 1
            m = re.match(r'[0-9A-F]+\s+LDRB\s+W\w+,\s+\[X(\d+),X(\d+)\]', ln)
            if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
                f_mem_read += 1
            m = re.match(r'[0-9A-F]+\s+STR\s+X\w+,\s+\[X(\d+),X(\d+)\]', ln)
            if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
                f_mem_write += 1
            m = re.match(r'[0-9A-F]+\s+STRB\s+W\w+,\s+\[X(\d+),X(\d+)\]', ln)
            if m and int(m.group(1)) not in (24, 25, 20, 23, 19):
                f_mem_write8 += 1
            m = re.match(r'[0-9A-F]+\s+STR\s+W\w+,\s+\[X(\d+),X(\d+)\]', ln)
            if m and int(m.group(1)) not in (24, 25, 20, 23, 19, 26):
                f_mem_write32 += 1

        f_add = len(re.findall(r'ADD\s+X\w+,\s+X\w+,\s+X\w+', sub_asm))
        f_orr = len(re.findall(r'ORR\s+X\w+,\s+X\w+,\s+X\w+', sub_asm))
        f_and = len(re.findall(r'AND\s+X\w+,\s+X\w+,\s+X\w+', sub_asm))
        f_eor = len(re.findall(r'EOR\s+X\w+,\s+X\w+,\s+X\w+', sub_asm))
        f_mvn = len(re.findall(r'MVN\s+X\w+,\s+X\w+', sub_asm))
        f_cmp = len(re.findall(r'CMP\s+X\w+,\s+X\w+', sub_asm))
        f_cset = len(re.findall(r'CSET\s+W\w+', sub_asm))
        f_lsl = len(re.findall(r'LSL\s+W\w+,\s+W\w+,\s+W\w+', sub_asm))
        f_sxtw = len(re.findall(r'SXTW\s+X\w+,\s+W\w+', sub_asm))
        f_sub = len(re.findall(r'SUB\s+X\w+,\s+X\w+,\s+X\w+', sub_asm))
        f_lsr = len(re.findall(r'LSR\s+W\w+,\s+W\w+,\s+#', sub_asm))

        # Classify
        prim = None

        if f_mem_write > 0 and f_bank_read >= 2 and f_bank_write == 0:
            if f_mem_write8 > 0:
                prim = "store8"
            elif f_mem_write32 > 0:
                prim = "store32"
            else:
                prim = "store64"
        elif f_mem_read > 0 and f_bank_read >= 1 and f_bank_write >= 1:
            if f_sxtw > 0:
                prim = "load32s"
            else:
                prim = "load64"
        elif f_bank_read == 1 and f_bank_write == 1 and f_mem_read == 0 and f_mem_write == 0:
            if f_add >= 1:
                prim = "lea"
            elif f_lsl >= 1:
                prim = "shl"
            else:
                prim = "mov_reg"
        elif f_bank_read == 0 and f_bank_write == 1:
            prim = "load_imm"
        elif f_bank_read == 2 and f_bank_write == 1:
            if f_add >= 1:
                prim = "add32"
            elif f_orr >= 1:
                prim = "or"
            elif f_and >= 1 and f_mvn >= 1:
                prim = "nor"
            elif f_and >= 1:
                prim = "and"
            elif f_eor >= 1:
                prim = "xor"
            elif f_cmp >= 1 and f_cset >= 1:
                prim = "cmp_lt"
            elif f_sub >= 1:
                prim = "sub32"
            elif f_lsl >= 1:
                prim = "shl"
            else:
                prim = "mov_reg"  # fallback
        elif f_bank_read == 1 and f_bank_write == 1 and f_mem_read == 1:
            prim = "load64"
        elif f_bank_read >= 1 and f_bank_write >= 1:
            prim = "mov_reg"  # fallback

        if prim is None:
            prim = "mov_reg"  # safe fallback

        recipe.append((fname, prim))

    # Sort recipe by field order: f32, f24, f16, f8
    field_order = {"f40": 0, "f32": 1, "f24": 2, "f16": 3, "f8": 4}
    recipe.sort(key=lambda x: field_order.get(x[0], 99))

    return (pc_delta, recipe)


def main():
    with open(SRC, encoding="utf-8") as f:
        content = f.read()

    # Parse handlers
    blocks = re.split(r'=== op=(0x[0-9A-F]+) @ (0x[0-9A-F]+) ', content)
    # blocks[0] is empty, then alternating: op, addr, asm_lines

    results = {}
    unknowns = []

    for i in range(1, len(blocks), 3):
        op_str = blocks[i]
        addr_str = blocks[i + 1]
        asm_text = blocks[i + 2].strip()
        op = int(op_str, 16)
        addr = int(addr_str, 16)

        lines = asm_text.split('\n')
        # Skip the header line
        lines = [l for l in lines if l.strip() and not l.startswith('=== ')]

        result = classify_handler(op, addr, lines)
        if result:
            results[op] = result
        else:
            unknowns.append((op, addr))

    # Output
    print("# Auto-generated POINTER_MODE_RECIPES")
    print("# Total: %d classified, %d unknown" % (len(results), len(unknowns)))
    print()

    # Group by type
    helpers = {}
    natives = {}
    compounds = {}
    for op, (pc_delta, recipe) in sorted(results.items()):
        if any("helper" in p[1] for _, p in recipe):
            helpers[op] = (pc_delta, recipe)
        elif any("native" in p[1] for _, p in recipe):
            natives[op] = (pc_delta, recipe)
        else:
            compounds[op] = (pc_delta, recipe)

    print("# === Helpers (%d) ===" % len(helpers))
    for op, (pc_delta, recipe) in sorted(helpers.items()):
        print("0x%04X: %s," % (op, recipe))
    print()
    print("# === Native calls (%d) ===" % len(natives))
    for op, (pc_delta, recipe) in sorted(natives.items()):
        print("0x%04X: %s," % (op, recipe))
    print()
    print("# === Compounds (%d) ===" % len(compounds))
    for op, (pc_delta, recipe) in sorted(compounds.items()):
        print("0x%04X: (%d, %s)," % (op, pc_delta, recipe))
    print()

    print("# === Unknowns (%d) ===" % len(unknowns))
    for op, addr in sorted(unknowns):
        print("# 0x%04X @ 0x%X" % (op, addr))

    # Save to JSON for programmatic use
    out = {}
    for op, (pc_delta, recipe) in results.items():
        out["0x%04X" % op] = {"pc_delta": pc_delta, "recipe": recipe}
    with open(os.path.join(HERE, "recipes_auto.json"), "w") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
