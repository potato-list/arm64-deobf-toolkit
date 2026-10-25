# -*- coding: utf-8 -*-
"""细查 bc=0x3004BF10 同 frame 子 VM 区间内 dispatch pc 序列,
定位子 VM 结束/主 VM 恢复的边界 (pc 跳变点)。"""
import re, os

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE = os.path.join(HERE, "main_entry", "trace_main_entry.log")

RE_DISP = re.compile(r'\[358E14\] lr=(0x[0-9A-Fa-f]+) frame=(0x[0-9A-Fa-f]+) a3=(\d+) tb=\S+ v3=\S+.*?\| pc=(\d+)')
RE_ENT = re.compile(r'\[2E7FE8\]')

with open(TRACE, "r", encoding="utf-8") as f:
    lines = f.readlines()

# 打印行 105-290 的 ENTRY 与 DISP 简表
for i in range(104, 290):
    line = lines[i]
    if RE_ENT.search(line):
        print("L%d ENTRY %s" % (i + 1, line.strip()[:110]))
    else:
        m = RE_DISP.search(line)
        if m:
            print("L%d DISP lr=%s frame=%s a3=%s pc=%s"
                  % (i + 1, m.group(1), m.group(2), m.group(3), m.group(4)))
