# -*- coding: utf-8 -*-
"""主 VM (L11-L106) dispatch 完整列表 + method_objs 里 ibc=0x3004BF10 的 cnt。"""
import re, os, json

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE = os.path.join(HERE, "main_entry", "trace_main_entry.log")

RE_DISP = re.compile(r'\[358E14\] lr=(0x[0-9A-Fa-f]+) frame=(0x[0-9A-Fa-f]+) a3=(\d+) tb=\S+ v3=\S+.*?\| pc=(\d+)')

with open(TRACE, "r", encoding="utf-8") as f:
    lines = f.readlines()

print("=== 主 VM dispatch (L11-L106) ===")
for i in range(10, 107):
    m = RE_DISP.search(lines[i])
    if m:
        print("L%d lr=%s a3=%s pc=%s" % (i + 1, m.group(1), m.group(3), m.group(4)))

print("\n=== method_objs.json 中 ibc=0x3004BF10 / 0x30061EE0 ===")
p = os.path.join(HERE, "method_objs.json")
if os.path.exists(p):
    with open(p) as f:
        objs = json.load(f)
    for mo, ent in objs.items():
        if isinstance(ent, dict):
            ibc = ent.get("ibc")
            if ibc in (0x3004BF10, 0x30061EE0, "0x3004bf10", "0x30061ee0"):
                print("mo=%s -> %s" % (mo, ent))
        elif isinstance(ent, (list, tuple)) and len(ent) >= 2:
            if ent[1] in (0x3004BF10, 0x30061EE0):
                print("mo=%s -> cnt=%s ibc=0x%X" % (mo, ent[0], ent[1]))
else:
    print("method_objs.json 不存在")
