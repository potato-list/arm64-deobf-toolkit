# -*- coding: utf-8 -*-
"""临时: 从 trace 提取 pc<=80 的堆分配序列, 确定 emu heap_ptr 起点。"""
import re

LOG = r"E:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音\40.1.0\main_entry\trace_main_entry.log"

pat = re.compile(r"\[(?:2E66B4-M0out|358E14)\][^\n]*pc=(\d+) [^\n]*slotsNZ=\[(.*)\]")
seen = []
with open(LOG, "r", encoding="utf-8", errors="ignore") as f:
    for line in f:
        m = pat.search(line)
        if not m:
            continue
        pc = int(m.group(1))
        if pc > 85:
            break
        slots = re.findall(r"\((\d+), '(0x[0-9a-f]+)'\)", m.group(2))
        heap = [(int(s), int(v, 16)) for s, v in slots if v.lower().startswith("0x3006a")]
        if heap:
            seen.append((pc, heap))

for pc, heap in seen:
    print("pc=%-3d %s" % (pc, " ".join("s%d=0x%X" % hv for hv in heap)))
