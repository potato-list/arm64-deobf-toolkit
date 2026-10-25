# -*- coding: utf-8 -*-
"""从 trace_native_truth.log 提取每个 M0 CF 的槽传递函数。

M0in 行: CF 执行前 (含 PC 存档槽 slot[f0]=pc)
M0out 行: CF 执行后
效果 = out - in (槽级差分)

输出: cf_transfer.json  {cf: [ {a3, frame, pc, f0, in, out, delta}, ... ]}
"""
import re, json
from collections import defaultdict

LOG = "trace_native_truth.log"


def parse_slots(s):
    m = re.search(r'slotsNZ=\[(.*?)\]\s*$', s)
    if not m:
        return {}
    slots = {}
    for pair in re.finditer(r"\((\d+),\s*'?(0x[0-9a-fA-F]+)'?\)", m.group(1)):
        slots[int(pair.group(1))] = int(pair.group(2), 16)
    return slots


def parse_pc_f0(s):
    m = re.search(r'pc=(\d+) f0=(\d+)', s)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None, None


events = []  # (type, frame, cf/v3, pc, f0, slots)
with open(LOG, "r", encoding="utf-8") as f:
    for line in f:
        m = re.search(r'\[2E6694-M0in\] frame=(0x[0-9a-fA-F]+) v3=(0x[0-9a-fA-F]+) CF=(0x[0-9a-fA-F]+) \| (.*)$', line)
        if m:
            pc, f0 = parse_pc_f0(m.group(4))
            events.append(("in", int(m.group(1), 16), int(m.group(2), 16),
                           int(m.group(3), 16), pc, f0, parse_slots(m.group(4))))
            continue
        m = re.search(r'\[2E66B4-M0out\] \| (.*)$', line)
        if m:
            pc, f0 = parse_pc_f0(m.group(1))
            events.append(("out", None, None, None, pc, f0, parse_slots(m.group(1))))
            continue

print("M0 events: in=%d out=%d" % (
    sum(1 for e in events if e[0] == "in"),
    sum(1 for e in events if e[0] == "out")))

# 配对: in 后最近的 out
pairs = []
cur = None
for e in events:
    if e[0] == "in":
        cur = e
    elif e[0] == "out" and cur is not None:
        pairs.append((cur, e))
        cur = None

print("paired:", len(pairs))

# 按 CF 分组
by_cf = defaultdict(list)
for (typ, frame, v3, cf, pc, f0, sin), (_, _, _, _, pc2, f02, sout) in pairs:
    delta = {}
    all_slots = set(sin.keys()) | set(sout.keys())
    for s in all_slots:
        old = sin.get(s, 0)
        new = sout.get(s, 0)
        if old != new:
            delta[s] = [old, new]
    by_cf[cf].append({
        "frame": "0x%X" % frame, "pc": pc, "f0": f0,
        "in": {str(k): hex(v) for k, v in sorted(sin.items())},
        "out": {str(k): hex(v) for k, v in sorted(sout.items())},
        "delta": {str(k): [hex(a), hex(b)] for k, (a, b) in sorted(delta.items())},
    })

out = {hex(cf): v for cf, v in sorted(by_cf.items())}
with open("cf_transfer.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)

# 摘要: 每个 CF 的写槽模式
print("\n=== CF 传递模式摘要 ===")
for cf, samples in sorted(by_cf.items()):
    write_slots = set()
    read_slots = set()
    for s in samples:
        for slot, (old, new) in s["delta"].items():
            write_slots.add(int(slot))
    # 读取槽 = in 中非零且非 PC 存档槽
    for s in samples:
        for slot, val in s["in"].items():
            if int(slot) != s["f0"]:
                read_slots.add(int(slot))
    n = len(samples)
    print("CF 0x%X: n=%d write=%s read=%s" % (
        cf, n, sorted(write_slots), sorted(read_slots)))
