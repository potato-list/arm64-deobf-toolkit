# -*- coding: utf-8 -*-
"""分析 trace 中 VM 运行分段: 用 [2E7FE8] 入口 (bc, frame, chain10) 建栈,
检查同 frame 不同 bc 的 dispatch pc 是否重叠 (replay 键冲突来源)。

输出:
  - 每个 VM run 的 (bc, frame, 起止行, dispatch 数, pc 范围)
  - 同 frame 内 pc 区间重叠的 run 对 (冲突对)
"""
import re, sys, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "main_entry", "trace_main_entry.log")

RE_ENT = re.compile(r'\[2E7FE8\] holder=\S+ bc=(0x[0-9A-Fa-f]+) frame=(0x[0-9A-Fa-f]+)')
RE_M1IN = re.compile(r'\[2E66D0-M1in\] frame=\S+ v3=\S+ ibc=(0x[0-9A-Fa-f]+) chain10=(0x[0-9A-Fa-f]+)')
RE_DISP = re.compile(r'\[358E14\].*?frame=(0x[0-9A-Fa-f]+).*?\| pc=(\d+)')

runs = []          # [(bc, frame, line_start, line_end, [pcs])]
stack = []         # active runs (bc, frame, line_start, [pcs])
cur_chain = None   # 最近 M1in 的 chain10

with open(TRACE, "r", encoding="utf-8") as f:
    for ln, line in enumerate(f, 1):
        m = RE_M1IN.search(line)
        if m:
            cur_chain = int(m.group(2), 0)
        m = RE_ENT.search(line)
        if m:
            bc = int(m.group(1), 0)
            fr = int(m.group(2), 0)
            # 关闭当前 top run (到本行前)
            if stack:
                top = stack[-1]
                runs.append((top[0], top[1], top[2], ln, top[3]))
                stack.pop()
            stack.append((bc, fr, ln, []))
            continue
        m = RE_DISP.search(line)
        if m and stack:
            fr = int(m.group(1), 0)
            pc = int(m.group(2), 0)
            stack[-1][3].append(pc)

if stack:
    top = stack[-1]
    runs.append((top[0], top[1], top[2], ln, top[3]))

print("=== VM runs (顺序) ===")
for bc, fr, s, e, pcs in runs:
    if pcs:
        print("bc=0x%X frame=0x%X lines %d-%d disp=%d pc=[%d..%d]"
              % (bc, fr, s, e, len(pcs), min(pcs), max(pcs)))
    else:
        print("bc=0x%X frame=0x%X lines %d-%d disp=0" % (bc, fr, s, e))

# 同 frame 的 pc 重叠检测
by_frame = defaultdict(list)
for bc, fr, s, e, pcs in runs:
    if pcs:
        by_frame[fr].append((bc, min(pcs), max(pcs), s, e))

print("\n=== 同 frame pc 重叠对 (冲突) ===")
for fr, lst in by_frame.items():
    for i in range(len(lst)):
        for j in range(i + 1, len(lst)):
            b1, lo1, hi1, s1, e1 = lst[i]
            b2, lo2, hi2, s2, e2 = lst[j]
            if lo1 <= hi2 and lo2 <= hi1:
                print("frame=0x%X: bc=0x%X pc[%d..%d](L%d-%d) X bc=0x%X pc[%d..%d](L%d-%d)"
                      % (fr, b1, lo1, hi1, s1, e1, b2, lo2, hi2, s2, e2))
