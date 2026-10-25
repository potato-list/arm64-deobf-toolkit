# -*- coding: utf-8 -*-
"""IDA 批量导出 used_opcode_handlers.txt 中全部 handler 的反汇编。
运行于 IDA py_exec_file 上下文。
"""
import idc
import ida_lines

SRC = r"E:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音\40.1.0\used_opcode_handlers.txt"
DST = r"E:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音\40.1.0\handler_disasm_all.txt"

pairs = []
for line in open(SRC, encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    parts = line.split("\t")
    if len(parts) < 2:
        continue
    try:
        op = int(parts[0], 16)
        ha = int(parts[1], 16)
    except ValueError:
        continue
    pairs.append((op, ha))

out = open(DST, "w", encoding="utf-8")
for op, ha in sorted(pairs):
    end = idc.find_func_end(ha)
    if end == idc.BADADDR:
        end = ha + 0x200
    out.write("=== op=0x%X @ 0x%X (size=0x%X) ===\n" % (op, ha, end - ha))
    ea = ha
    n = 0
    while ea < end and n < 300:
        ln = idc.generate_disasm_line(ea, 0)
        if ln:
            out.write("  %X  %s\n" % (ea, ida_lines.tag_remove(ln)))
        ea += 4
        n += 1
out.close()
print("dumped %d handlers -> %s" % (len(pairs), DST))
