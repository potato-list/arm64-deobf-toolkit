# -*- coding: utf-8 -*-
"""从镜像 X25 表 (0x3E1E58) 建立 opcode->handler 映射, 并把 lr 归属到 opcode。"""
import os, sys, json, struct, zlib
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "main_entry", "manifest.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)
heap = {}
for r in manifest["regions"]:
    begin = int(r["begin"], 0)
    heap[begin] = zlib.decompress(open(os.path.join(HERE, "main_entry", r["file"]), "rb").read())


def _find(a):
    for base in sorted(heap):
        buf = heap[base]
        if base <= a < base + len(buf):
            return base, buf
    return None, None


def rq(a):
    b, buf = _find(a)
    return struct.unpack_from("<Q", buf, a - b)[0] if b is not None else None


X25 = 0x3E1E58
LRS = [0x2FA7E4, 0x2FBCA0, 0x2E87C4, 0x2F8790, 0x2FC428, 0x2F1838,
       0x2F13B0, 0x2FFD60, 0x2F5440, 0x2FC208, 0x2FAA68, 0x2FF480,
       0x2EF494, 0x2FE0E8, 0x2F83C4, 0x2FA45C, 0x2EF740, 0x30DFCC,
       0x2FFE70, 0x2F9C28, 0x2F0E84, 0x2F4ECC, 0x2F40EC, 0x2F12D8]

# opcode -> handler 入口
op2h = {}
for op in range(0x400):
    h = rq(X25 + 8 * op)
    if h and 0x2E0000 <= h < 0x400000:
        op2h[op] = h

# lr -> 入口 (入口 <= lr 且距离 < 0x100, 取最近的)
lr2entry = {}
for lr in LRS:
    cands = [(h, op) for op, h in op2h.items() if lr - 0x100 <= h <= lr]
    cands.sort(key=lambda x: -x[0])
    if cands:
        lr2entry[lr] = cands[0]
    else:
        lr2entry[lr] = None

print("=== lr -> (opcode, handler入口) ===")
for lr in LRS:
    e = lr2entry.get(lr)
    if e:
        print("lr=0x%X -> op=0x%03X entry=0x%X (delta=0x%X)" % (lr, e[1], e[0], lr - e[0]))
    else:
        print("lr=0x%X -> ???" % lr)

print("\n=== 全部 opcode->handler (复合区 0x100+) ===")
for op in sorted(op2h):
    if op >= 0x100:
        print("op=0x%03X h=0x%X" % (op, op2h[op]))
