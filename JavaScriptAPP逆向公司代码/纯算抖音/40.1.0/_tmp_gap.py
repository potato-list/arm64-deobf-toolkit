# -*- coding: utf-8 -*-
"""临时: 对比 emu trace 与 live 在 pc 209..421 区间的槽值流, 定位首个漂移 op。"""
import re, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "main_entry", "trace_main_entry.log")

# --- emu 侧: 提取 pc 209..421 之间所有含 slotsNZ 的行 ---
pat = re.compile(r"\[([^\]]+)\][^\n]*pc=(\d+) f0=(\d+) slotsNZ=\[(.*)\]")
emu_rows = []
with open(LOG, "r", encoding="utf-8", errors="ignore") as f:
    started = False
    for line in f:
        m = pat.search(line)
        if not m:
            continue
        tag, pc = m.group(1), int(m.group(2))
        if pc == 209:
            started = True
        if not started:
            continue
        slots = re.findall(r"\((\d+), '(0x[0-9a-f]+)'\)", m.group(4))
        emu_rows.append((tag, pc, {int(s): int(v, 16) for s, v in slots}))
        if pc == 421:
            break

print("=== emu trace rows pc 209..421: %d ===" % len(emu_rows))
prev = {}
for tag, pc, slots in emu_rows:
    diffs = {s: v for s, v in slots.items() if prev.get(s) != v}
    if diffs:
        print("%-14s pc=%-4d %s" % (tag, pc,
              " ".join("s%d=0x%X" % (s, v) for s, v in sorted(diffs.items()))))
    prev.update(slots)
