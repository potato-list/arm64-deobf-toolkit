# -*- coding: utf-8 -*-
"""分析 cf_semantics.log: 按 frame head 分组 CF 的 IN->OUT diff 语义表"""
import re, collections, struct

P = r"E:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音\40.1.0\cf_semantics.log"
lines = open(P, encoding="utf-8").read().splitlines()

pairs = []          # (head, in_slots, out_slots, in_pc, out_pc)
cur = None
m1_objs = []

for l in lines:
    body = re.sub(r"^\[\s*[\d.]+s\] ", "", l)
    m = re.match(r"IN  frame=0x([0-9A-F]+) head=([0-9a-f]+) pc=(\d+) slots=\[(.*)\]", body)
    if m:
        cur = (m.group(2), int(m.group(3)),
               {int(a): int(b, 16) for a, b in (s.split(":") for s in m.group(4).split() if s)})
        continue
    m = re.match(r"OUT frame=0x([0-9A-F]+) head=([0-9a-f]+) pc=(\d+) slots=\[(.*)\]", body)
    if m and cur is not None:
        out_slots = {int(a): int(b, 16) for a, b in (s.split(":") for s in m.group(4).split() if s)}
        pairs.append((cur[0], cur[1], cur[2], int(m.group(3)), out_slots))
        cur = None
        continue
    m = re.match(r"M1 v3=0x([0-9A-F]+) frame=0x[0-9A-F]+ obj=([0-9a-f]+)", body)
    if m:
        m1_objs.append((m.group(1), m.group(2)))

print(f"=== CF 配对数: {len(pairs)} ===")
# 按 head 模式分组 —— head[0]=f0, 每种 head 是一种调用点
groups = collections.defaultdict(lambda: [0, collections.Counter()])
for head, in_pc, si, out_pc, so in pairs:
    g = groups[head]
    g[0] += 1
    diff = []
    for k in sorted(set(si) | set(so)):
        a, b = si.get(k), so.get(k)
        if a != b:
            diff.append(k)
    g[1][tuple(diff)] += 1

print(f"=== 不同 head 模式: {len(groups)} ===")
# 输出 slot 变更 slot 索引分布
slot_idx = collections.Counter()
for head, (n, diffs) in groups.items():
    for d, c in diffs.items():
        for k in d:
            slot_idx[k] += c
print("变更涉及的 slot:", dict(slot_idx))

print("\n=== head 模式明细 (top 60 by count) ===")
for head, (n, diffs) in sorted(groups.items(), key=lambda x: -x[1][0])[:60]:
    f0 = int(head[0:2], 16)
    f1 = int(head[2:4], 16)
    f4 = int(head[8:10], 16)
    dsum = "; ".join(f"slots{list(d)}x{c}" for d, c in diffs.most_common(3))
    print(f"head={head} f0={f0} f1={f1} f4={f4} n={n} diff: {dsum}")

print(f"\n=== M1 方法对象: {len(m1_objs)} ===")
for v3, obj in m1_objs[:32]:
    b = bytes.fromhex(obj)
    kind = struct.unpack("<Q", b[0x58:0x60])[0]
    cfptr = struct.unpack("<Q", b[0:8])[0]
    ibc = struct.unpack("<Q", b[8:16])[0]
    u16s = struct.unpack("<8H", b[16:32])
    print(f"v3=0x{v3} kind={kind} CF=0x{cfptr:X} ibc=0x{ibc:X} u16[0..7]={u16s}")
