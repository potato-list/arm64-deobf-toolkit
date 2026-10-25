# -*- coding: utf-8 -*-
"""从 trace 提取 (field16, a3) -> (type, cf, mo) 完整映射, 含 sub-VM 调用。"""
import re, json
from collections import Counter

with open("trace_native_truth.log", "r", encoding="utf-8") as f:
    lines = f.readlines()

entries = []
for i, line in enumerate(lines):
    m = re.search(r'\[358E14\].*a3=(\d+).*tb=(0x[0-9a-fA-F]+).*v3=(0x[0-9a-fA-F]+)', line)
    if m:
        a3 = int(m.group(1))
        tb = m.group(2)
        v3_tab = m.group(3)
        for j in range(i+1, min(i+4, len(lines))):
            m2 = re.search(r'\[(2E6694-M0in|2E66D0-M1in)\].*v3=(0x[0-9a-fA-F]+)', lines[j])
            if m2:
                kind_type = m2.group(1)
                mo = m2.group(2)
                cf_m = re.search(r'CF=(0x[0-9a-fA-F]+)', lines[j])
                cf = cf_m.group(1) if cf_m else ""
                entries.append((tb, a3, mo, cf, kind_type))
                break

# 建立 (tb, a3) -> (mo, cf, type) 映射
dispatch = {}
conflicts = 0
for tb, a3, mo, cf, kt in entries:
    key = "%s:%d" % (tb, a3)
    if key in dispatch:
        old = dispatch[key]
        if old[0] != mo or old[1] != cf:
            conflicts += 1
    else:
        dispatch[key] = (mo, cf, kt)

print("总条目: %d, 唯一映射: %d, 冲突: %d" % (len(entries), len(dispatch), conflicts))

# 统计 type
type_cnt = Counter(v[2] for v in dispatch.values())
print("类型统计:", type_cnt)

# 保存
with open("dispatch_full.json", "w") as f:
    json.dump({
        k: {"mo": v[0], "cf": v[1], "type": v[2]} for k, v in dispatch.items()
    }, f, indent=2)
print("Saved dispatch_full.json (%d entries)" % len(dispatch))

# 显示部分
print("\n=== 部分映射 ===")
for key in sorted(dispatch.keys())[:30]:
    v = dispatch[key]
    print("%s -> mo=%s cf=%s %s" % (key, v[0], v[1], v[2]))
