# -*- coding: utf-8 -*-
"""提取 emu 主 VM (frame=0x107D91D0) 的 pc 序列 (来自 M0in/358E14/M1in 行),
看主 VM 真实控制流: 是否循环 281-674, 循环几次, 以及 s3 计数器规律。"""
import os
import re
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
img_dir = os.path.join(HERE, "main_entry")

pat = re.compile(
    r"\[(2E6694-M0in|358E14|2E66D0-M1in|2F8790-022Epost|2E87C4-op22post)\] "
    r".*frame=0x107D91D0.*\| pc=(\d+) f0=3 slotsNZ=\[(.*)\]")
s3pat = re.compile(r"\(3, '0x([0-9a-f]+)'\)")

seq = []
with open(os.path.join(img_dir, "trace_main_entry.log"), "r",
          encoding="utf-8", errors="replace") as f:
    for line in f:
        m = pat.search(line)
        if not m:
            continue
        tag, pc, slots = m.group(1), int(m.group(2)), m.group(3)
        s3m = s3pat.search(slots)
        s3 = int(s3m.group(1), 16) if s3m else -1
        seq.append((tag, pc, s3))

print("total main-frame lines: %d" % len(seq))
pcs = [p for _, p, _ in seq]
print("pc histogram (top 20):")
for pc, n in Counter(pcs).most_common(20):
    print("  pc=%-4d x%d" % (pc, n))
print()
print("max pc: %d" % max(pcs))
print()
print("=== 序列 (tag, pc, s3) 每行, 只显示 pc 变化点 ===")
prev = None
for tag, pc, s3 in seq:
    cur = (pc, s3)
    if cur != prev:
        print("%-18s pc=%-4d s3=%d" % (tag, pc, s3))
        prev = cur
