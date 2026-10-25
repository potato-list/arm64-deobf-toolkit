# -*- coding: utf-8 -*-
"""从 trace 提取所有 358E14 派发点的 (lr, opcode) 映射 + 方法对象布局。"""
import os, sys, json, struct, re, zlib
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- 载入镜像 ----
with open(os.path.join(HERE, "main_entry", "manifest.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)
heap = {}
for r in manifest["regions"]:
    begin = int(r["begin"], 0)
    blob = zlib.decompress(open(os.path.join(HERE, "main_entry", r["file"]), "rb").read())
    heap[begin] = blob


def _find(a):
    for base in sorted(heap):
        buf = heap[base]
        if base <= a < base + len(buf):
            return base, buf
    return None, None


def rq(a):
    b, buf = _find(a)
    return struct.unpack_from("<Q", buf, a - b)[0] if b is not None else None


def r32(a):
    b, buf = _find(a)
    return struct.unpack_from("<I", buf, a - b)[0] if b is not None else None


# ---- 解析 trace: [358E14] lr=... a3=... | pc=... ----
pat = re.compile(r"\[358E14\] lr=0x([0-9A-F]+) frame=0x([0-9A-F]+) a3=(\d+) tb=0x([0-9A-F]+)")
lines = open(os.path.join(HERE, "main_entry", "trace_main_entry.log"), encoding="utf-8").read().splitlines()

# 追踪当前 ibc (M1in 切换): frame -> ibc
IBC_MAIN = 0x30061EE0
frame_ibc = {0x107D91D0: IBC_MAIN}
m1pat = re.compile(r"\[2E66D0-M1in\] frame=0x([0-9A-F]+) v3=0x([0-9A-F]+) ibc=0x([0-9A-F]+)")
entries = []
for ln in lines:
    m = m1pat.search(ln)
    if m:
        fr, mo, ibc = int(m.group(1), 16), int(m.group(2), 16), int(m.group(3), 16)
        frame_ibc[fr] = ibc
        continue
    m = pat.search(ln)
    if not m:
        continue
    lr, fr, a3, tb = int(m.group(1), 16), int(m.group(2), 16), int(m.group(3)), int(m.group(4), 16)
    ibc = frame_ibc.get(fr, IBC_MAIN)
    # 解析 pc
    mp = re.search(r"\| pc=(\d+)", ln)
    pc = int(mp.group(1)) if mp else -1
    entries.append((lr, fr, ibc, pc, a3, tb))

print("总派发数:", len(entries))
lr_cnt = Counter(e[0] for e in entries)
print("\n=== lr -> 次数 ===")
for lr, c in lr_cnt.most_common():
    print("lr=0x%X  x%d" % (lr, c))

# opcode 对应: 主程序 (ibc=IBC_MAIN) 与 Program B
print("\n=== (ibc, lr, opcode@pc) 频次 ===")
combo = Counter()
for lr, fr, ibc, pc, a3, tb in entries:
    base, buf = _find(ibc + pc * 48)
    op = struct.unpack_from("<H", buf, ibc + pc * 48 - base)[0] if base is not None else -1
    combo[(ibc, lr, op)] += 1
for (ibc, lr, op), c in sorted(combo.items(), key=lambda x: -x[1]):
    print("ibc=0x%X lr=0x%X op=0x%04X x%d" % (ibc, lr, op, c))

# ---- 方法对象布局 ----
print("\n=== 方法对象布局 ===")
for mo in (0x3006A3C0, 0x30061E60, 0x3004B070, 0x3004B140, 0x30061E60):
    vals = [rq(mo + 8 * i) for i in range(12)]
    print("mo=0x%X: %s" % (mo, " ".join("0x%X" % (v or 0) for v in vals)))
