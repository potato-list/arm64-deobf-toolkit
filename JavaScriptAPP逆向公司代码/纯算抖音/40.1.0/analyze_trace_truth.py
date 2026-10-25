# -*- coding: utf-8 -*-
"""分析 trace_native_truth.log: mi/CF 分布 + M0/M1 slot 变化 + helper 行为"""
import re, collections

P = r"E:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音\40.1.0\trace_native_truth.log"
lines = open(P, encoding="utf-8").read().splitlines()

mi_cnt = collections.Counter()
cf_by_mi = collections.defaultdict(collections.Counter)
a3_cnt = collections.Counter()
m0_pairs = []   # (in_line, out_line) slot 变化摘要
m1_lines = []
helper_cnt = collections.Counter()

cur_m0 = None
for l in lines:
    body = re.sub(r"^\[\s*[\d.]+s\] ", "", l)
    m = re.match(r"\[358E14\] lr=0x([0-9A-F]+) frame=0x([0-9A-F]+) a3=(\d+) tb=0x([0-9A-F]+) v3=0x([0-9A-F]+) mi=(\d+) CF=0x([0-9A-F]+) ibc=0x([0-9A-F]+)", body)
    if m:
        lr, frame, a3, tb, v3, mi, cf, ibc = m.groups()
        a3_cnt[int(a3)] += 1
        mi_cnt[int(mi)] += 1
        cf_by_mi[int(mi)][cf] += 1
        continue
    m = re.match(r"\[358E14\] lr=0x([0-9A-F]+) frame=0x([0-9A-F]+) a3=(\d+) tb=0x([0-9A-F]+)", body)
    if m:
        a3_cnt[int(m.group(3))] += 1
        mi_cnt["NOV3"] += 1
        continue
    m = re.match(r"\[2E6694-M0in\] frame=0x([0-9A-F]+) v3=0x[0-9A-F]+ CF=0x([0-9A-F]+) \| pc=(\d+) f0=(\d+) slotsNZ=(.*)", body)
    if m:
        cur_m0 = (m.group(1), m.group(2), m.group(4), m.group(5))
        continue
    if body.startswith("[2E66B4-M0out]"):
        if cur_m0:
            m0_pairs.append((cur_m0, body))
            cur_m0 = None
        continue
    if body.startswith("[2E66D0-M1in]"):
        m1_lines.append(body)
        continue
    m = re.match(r"\[helper (\w+)\] x0=0x([0-9A-F]+) x1=0x([0-9A-F]+) opd=(\S+)", body)
    if m:
        helper_cnt[(m.group(1), m.group(4))] += 1

print("=== mi 分布 ===")
for k, v in sorted(mi_cnt.items(), key=lambda x: str(x[0])):
    print(f"  mi={k}: {v}")
print("\n=== a3(vtable idx) 分布 ===")
for k, v in sorted(a3_cnt.items()):
    print(f"  a3={k}: {v}")
print("\n=== mi -> CF 分布 ===")
for mi in sorted(cf_by_mi, key=str):
    cfs = cf_by_mi[mi]
    print(f"  mi={mi}: " + ", ".join(f"0x{c}x{v}" for c, v in cfs.most_common(12)))
print("\n=== helper 调用 (name, opd前16B) ===")
for k, v in helper_cnt.most_common(20):
    print(f"  {k}: {v}")
print(f"\n=== M0 对数: {len(m0_pairs)}, M1 次数: {len(m1_lines)} ===")
print("\n--- 前 10 对 M0 in->out (slot 变化) ---")
for (fi, cf, f0in, slotsin), out in m0_pairs[:10]:
    mo = re.match(r"\[2E66B4-M0out\] \| pc=(\d+) f0=(\d+) slotsNZ=(.*)", out)
    if mo:
        f0out, slotsout = mo.group(2), mo.group(3)
        # 解析 slots 做差集
        si = {int(a): int(b, 16) for a, b in re.findall(r"\((\d+), (0x[0-9A-F]+)\)", slotsin)}
        so = {int(a): int(b, 16) for a, b in re.findall(r"\((\d+), (0x[0-9A-F]+)\)", slotsout)}
        diff = []
        for k in sorted(set(si) | set(so)):
            a, b = si.get(k), so.get(k)
            if a != b:
                diff.append(f"s{k}:{hex(a) if a is not None else '-'}->{hex(b) if b is not None else '-'}")
        print(f"CF=0x{cf} f0 {f0in}->{f0out} diff: {' '.join(diff[:8])}")
print("\n--- 前 5 行 M1 in ---")
for l in m1_lines[:5]:
    print(" ", l)
