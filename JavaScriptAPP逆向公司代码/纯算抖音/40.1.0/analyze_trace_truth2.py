# -*- coding: utf-8 -*-
"""从 trace log 统计: M0 CF 完整分布 + M1 的 bc/PC 链 + frame+3 写回值"""
import re, collections

P = r"E:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音\40.1.0\trace_native_truth.log"
lines = open(P, encoding="utf-8").read().splitlines()

m0_cf = collections.Counter()
m0_cf_frame = collections.defaultdict(collections.Counter)
m1_bc = collections.Counter()
vm_entries = []
prev_m0out = None

for l in lines:
    body = re.sub(r"^\[\s*[\d.]+s\] ", "", l)
    m = re.match(r"\[VM#(\d+) 2E7FE8\] holder=0x([0-9A-F]+) bc=0x([0-9A-F]+) frame=0x([0-9A-F]+)", body)
    if m:
        vm_entries.append(m.groups())
        continue
    m = re.match(r"\[2E6694-M0in\] frame=0x([0-9A-F]+) v3=0x([0-9A-F]+) CF=0x([0-9A-F]+) \| pc=(\d+) f0=(\d+)", body)
    if m:
        m0_cf[m.group(3)] += 1
        m0_cf_frame[m.group(3)][m.group(4) if m.group(4) == m.group(5) else (m.group(4), m.group(5))] += 1
        continue
    m = re.match(r"\[2E66D0-M1in\] frame=0x[0-9A-F]+ v3=0x([0-9A-F]+) ibc=0x([0-9A-F]+) chain10=0x([0-9A-F]+) \| pc=(\d+)", body)
    if m:
        m1_bc[(m.group(1), m.group(2), m.group(4))] += 1
        continue

print("=== VM 主入口 (2E7FE8) ===")
for e in vm_entries:
    print("  VM#%s holder=%s bc=%s frame=%s" % e)
print("\n=== M0 CF 分布 (共 %d 个不同 CF) ===" % len(m0_cf))
for cf, n in m0_cf.most_common(40):
    pcs = m0_cf_frame[cf]
    top = ", ".join(str(k) for k, _ in pcs.most_common(3))
    print(f"  CF=0x{cf}: {n}x   (pc,f0 top: {top})")
print(f"\n=== M1 (v3, ibc, entry_pc) 分布 ===")
for k, n in sorted(m1_bc.items(), key=lambda x: -x[1]):
    print(f"  v3=0x{k[0]} ibc=0x{k[1]} pc={k[2]}: {n}x")
