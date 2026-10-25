# -*- coding: utf-8 -*-
import re, json
SLOT_RE = re.compile(r"\((\d+), '(0x[0-9a-fA-F]+)'\)")
M0IN_RE = re.compile(r"\[2E6694-M0in\].*CF=(0x[0-9a-fA-F]+).*pc=(\d+).*slotsNZ=\[(.*)\]")
M0OUT_RE = re.compile(r"\[2E66B4-M0out\].*pc=(\d+).*slotsNZ=\[(.*)\]")
def parse_slots(s):
    d = {}
    for m in SLOT_RE.finditer(s): d[int(m.group(1))] = int(m.group(2), 16)
    return d
with open("trace_native_truth.log", "r", encoding="utf-8") as f: lines = f.readlines()
replay = {}
conflicts = []
pending = None
for line in lines:
    m = M0IN_RE.search(line)
    if m:
        cf = int(m.group(1), 16); pc = int(m.group(2)); sb = parse_slots(m.group(3))
        pending = (pc, cf, sb); continue
    m = M0OUT_RE.search(line)
    if m and pending:
        po = int(m.group(1)); sa = parse_slots(m.group(2))
        pi, cf, sb = pending; pending = None
        if po != pi: continue
        ch = {}
        for s in set(sb)|set(sa):
            if sb.get(s,0) != sa.get(s,0): ch[s] = sa.get(s,0)
        key = "%d:0x%X" % (pi, cf)
        if key in replay and replay[key] != ch: conflicts.append((key, replay[key], ch))
        else: replay[key] = ch
print("conflicts:", len(conflicts))
for k, old, new in conflicts[:10]:
    print("  %s:" % k)
    print("    old: %s" % old)
    print("    new: %s" % new)
