# -*- coding: utf-8 -*-
"""从 trace 提取 a3 -> (mo, CF) 完整映射。"""
import re, json
from collections import Counter

with open("trace_native_truth.log", "r", encoding="utf-8") as f:
    lines = f.readlines()

entries = []
for i, line in enumerate(lines):
    m = re.search(r'\[358E14\].*a3=(\d+).*v3=(0x[0-9a-fA-F]+)', line)
    if m:
        a3 = int(m.group(1))
        v3_tab = m.group(2)
        for j in range(i+1, min(i+4, len(lines))):
            m2 = re.search(r'\[(2E6694-M0in|2E66D0-M1in)\].*v3=(0x[0-9a-fA-F]+)', lines[j])
            if m2:
                kind_type = m2.group(1)
                mo = m2.group(2)
                cf_m = re.search(r'CF=(0x[0-9a-fA-F]+)', lines[j])
                cf = cf_m.group(1) if cf_m else "N/A"
                entries.append((a3, v3_tab, mo, cf, kind_type))
                break

# 统计 CF
cf_cnt = Counter(e[3] for e in entries)
print("=== unique CF (%d) ===" % len(cf_cnt))
for cf, c in sorted(cf_cnt.items()):
    print("  %s x%d" % (cf, c))

# 建立 a3 -> (mo, CF) 映射 (用第一次出现)
a3_map = {}
for a3, v3t, mo, cf, kt in entries:
    if a3 not in a3_map:
        a3_map[a3] = (mo, cf, kt)

print("\n=== a3 -> (mo, CF) 映射 ===")
for a3 in sorted(a3_map.keys()):
    mo, cf, kt = a3_map[a3]
    print("a3=%2d -> mo=%s CF=%s %s" % (a3, mo, cf, kt))

# 建立 mo -> CF 映射
mo_cf = {}
for a3, v3t, mo, cf, kt in entries:
    if mo not in mo_cf:
        mo_cf[mo] = (cf, kt)

print("\n=== mo -> CF 映射 (%d unique mo) ===" % len(mo_cf))
for mo in sorted(mo_cf.keys()):
    cf, kt = mo_cf[mo]
    print("mo=%s -> CF=%s %s" % (mo, cf, kt))

# 保存映射
with open("dispatch_map.json", "w") as f:
    json.dump({
        "a3_map": {str(k): {"mo": v[0], "cf": v[1], "type": v[2]} for k, v in a3_map.items()},
        "mo_cf": {k: {"cf": v[0], "type": v[1]} for k, v in mo_cf.items()},
    }, f, indent=2)
print("\nSaved dispatch_map.json")
