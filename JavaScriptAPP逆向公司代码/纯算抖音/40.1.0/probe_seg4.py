# -*- coding: utf-8 -*-
"""列出 frame=0x107D91D0 的全部 [358E14] (行号, lr, a3, pc) 与全部 [2E7FE8] 行号,
用于人工确定主 VM 后期 dispatch 块边界。"""
import re, os

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE = os.path.join(HERE, "main_entry", "trace_main_entry.log")

RE_DISP = re.compile(r'\[358E14\] lr=(0x[0-9A-Fa-f]+) frame=(0x[0-9A-Fa-f]+) a3=(\d+)')
RE_ENT = re.compile(r'\[2E7FE8\] holder=\S+ bc=(0x[0-9A-Fa-f]+) frame=(0x[0-9A-Fa-f]+)')

with open(TRACE, "r", encoding="utf-8") as f:
    lines = f.readlines()

print("=== [2E7FE8] entries on frame=0x107D91D0 ===")
for i, line in enumerate(lines, 1):
    m = RE_ENT.search(line)
    if m and m.group(2) == "0x107D91D0":
        print("L%d bc=%s" % (i, m.group(1)))

print("\n=== [358E14] on frame=0x107D91D0 (全部) ===")
for i, line in enumerate(lines, 1):
    m = RE_DISP.search(line)
    if m and m.group(2) == "0x107D91D0":
        m2 = re.search(r'\| pc=(\d+)', line)
        print("L%d lr=%s a3=%s pc=%s" % (i, m.group(1), m.group(3),
                                         m2.group(1) if m2 else "?"))
