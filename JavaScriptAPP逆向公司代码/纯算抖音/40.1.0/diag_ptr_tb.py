# -*- coding: utf-8 -*-
"""验证 pointer-mode native call 的 f8 操作数记录布局:
  [a3(4B), pad(4B), tb(8B)@+8]?
方法: 扫描 trace 中所有 bc (2E7FE8 bc=...) 的 ptr-native 指令,
比对 trace [358E14] 里 (lr->op, a3, tb) 三元组。
顺带统计 trace 中 helper 使用情况。
"""
import os, sys, json, struct, zlib, re
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "main_entry", "manifest.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)
heap = {}
for r in manifest["regions"]:
    begin = int(r["begin"], 0)
    heap[begin] = zlib.decompress(
        open(os.path.join(HERE, "main_entry", r["file"]), "rb").read())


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


# ---- 1. 解析 trace: 收集 bc 列表 + [358E14] (lr, a3, tb) + helper 计数 ----
trace = os.path.join(HERE, "main_entry", "trace_main_entry.log")
holders = {}              # holder -> bc (2E7FE8 行)
lr_a3_tb = Counter()      # (lr, a3, tb) -> cnt
helpers = Counter()       # helper addr -> cnt

X25 = 0x3E1E58
op2h = {}
for op in range(0x400):
    h = rq(X25 + 8 * op)
    if h and 0x2E0000 <= h < 0x400000:
        op2h[op] = h
print("op2h size=%d" % len(op2h))


# lr -> op: 入口 <= lr < 入口+0x180
def lr_to_op(lr):
    cands = [(h, op) for op, h in op2h.items() if lr - 0x180 <= h <= lr]
    cands.sort(key=lambda x: -x[0])
    return cands[0][1] if cands else None


with open(trace, "r", encoding="utf-8") as f:
    for line in f:
        m = re.search(r"\[2E7FE8\] holder=(0x[0-9A-Fa-f]+) bc=(0x[0-9A-Fa-f]+)", line)
        if m:
            holders[int(m.group(1), 0)] = int(m.group(2), 0)
            continue
        m = re.search(r"\[358E14\] lr=(0x[0-9A-Fa-f]+) frame=(0x[0-9A-Fa-f]+) a3=(\d+) tb=(0x[0-9A-Fa-f]+)", line)
        if m:
            lr_a3_tb[(int(m.group(1), 0), int(m.group(3)), int(m.group(4), 0))] += 1
            continue
        m = re.search(r"\[helper ([0-9A-Fa-f]+)\]", line)
        if m:
            helpers[int(m.group(1), 16)] += 1

print("=== trace 概况 ===")
print("bc (holder): %d 个" % len(holders))
print("distinct (lr,a3,tb): %d" % len(lr_a3_tb))
print("helper 调用: %s" % (", ".join("0x%X x%d" % (k, v) for k, v in helpers.most_common())))

# ---- 2. 扫描所有 bc 的 ptr-native 指令, 提取 (op, a3, tb) ----
# ptr-native ops = POINTER_MODE_RECIPES 中含 native_call 的
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
PTR_NATIVE_OPS = set()
for op, (delta, ops) in XPerseusVM.POINTER_MODE_RECIPES.items():
    if any(p == "native_call" for _, p in ops):
        PTR_NATIVE_OPS.add(op)
print("\nptr-native ops: %s" % " ".join("0x%X" % o for o in sorted(PTR_NATIVE_OPS)))


def iter_bcs():
    """yield (bc_base, cnt) — mo = holder-8, cnt = *(u32*)mo"""
    for holder, bc_base in sorted(holders.items()):
        mo = holder - 8
        cnt = r32(mo) or 0
        ibc = rq(mo + 8)
        if ibc != bc_base or not cnt or cnt > 200000:
            cnt = 20000  # 兜底: 保守扫描
        yield bc_base, cnt


bc_records = Counter()   # (op, a3, tb) -> cnt
bad = 0
for bc_base, cnt in iter_bcs():
    for pc in range(cnt):
        a = bc_base + pc * 48
        opv = r32(a)
        if opv is None:
            break
        opv &= 0xFFFF
        if opv not in PTR_NATIVE_OPS:
            continue
        P = rq(a + 8)     # f8 field
        if P is None:
            continue
        a3 = r32(P)
        tb = rq(P + 8)
        if a3 is None or tb is None:
            bad += 1
            continue
        bc_records[(opv, a3, tb)] += 1

print("\n=== bc 中 ptr-native 记录 (op, a3, tb) vs trace (lr->op, a3, tb) ===")
# trace 侧: lr -> op
trace_ops = Counter()
unmapped = Counter()
for (lr, a3, tb), c in lr_a3_tb.items():
    op = lr_to_op(lr)
    if op is None:
        unmapped[lr] += c
        continue
    trace_ops[(op, a3, tb)] += c
if unmapped:
    print("未映射 lr: %s" % ", ".join("0x%X(x%d)" % (k, v) for k, v in unmapped.most_common(10)))

bc_set = set(bc_records)
tr_set = set(trace_ops)
both = bc_set & tr_set
only_bc = bc_set - tr_set
only_tr = tr_set - bc_set
print("交集 %d, 仅bc %d, 仅trace %d" % (len(both), len(only_bc), len(only_tr)))
for k in sorted(only_tr)[:25]:
    print("  仅trace: op=0x%03X a3=%d tb=0x%X (x%d)" % (k[0], k[1], k[2], trace_ops[k]))
for k in sorted(only_bc)[:25]:
    print("  仅bc:    op=0x%X a3=%d tb=0x%X (x%d)" % (k[0], k[1], k[2], bc_records[k]))

# ---- 3. 抽样打印 op22E / op2D9 记录内容 ----
print("\n=== 抽样: f8 记录 16 字节 ===")
shown = 0
for bc_base, cnt in iter_bcs():
    if shown >= 8:
        break
    for pc in range(cnt):
        a = bc_base + pc * 48
        opv = r32(a)
        if opv is None:
            break
        opv &= 0xFFFF
        if opv not in (0x22E, 0x2D9) or shown >= 8:
            continue
        P = rq(a + 8)
        if P is None:
            continue
        b, buf = _find(P)
        if b is None:
            continue
        raw = bytes(buf[P - b:P - b + 16])
        print("bc=0x%X pc=%d op=0x%03X P=0x%X: a3=%d tb=0x%X raw=%s"
              % (bc_base, pc, opv, P, r32(P), rq(P + 8), raw.hex()))
        shown += 1

# ---- 4. deref_deref_add 抽样 (op1A2 f8 / op267 f24) ----
print("\n=== 抽样: op1A2/op267 deref 字段 ===")
shown = 0
for bc_base, cnt in iter_bcs():
    if shown >= 6:
        break
    for pc in range(cnt):
        a = bc_base + pc * 48
        opv = r32(a)
        if opv is None:
            break
        opv &= 0xFFFF
        if opv not in (0x1A2, 0x267) or shown >= 6:
            continue
        # op1A2: f8@+8;  op267: f24@+0x18
        foff = 8 if opv == 0x1A2 else 0x18
        P = rq(a + foff)
        if P is None:
            continue
        t1 = rq(P + 8)
        t2 = rq(t1) if t1 else None
        s16v = r32(P + 2)
        s16v = struct.unpack("<h", struct.pack("<H", s16v & 0xFFFF))[0] if s16v is not None else -1
        print("bc=0x%X pc=%d op=0x%03X P=0x%X: s16@P+2=%d u64@P+8=0x%X *(P+8)=0x%X"
              % (bc_base, pc, opv, P, s16v,
                 t1 if t1 is not None else 0,
                 t2 if t2 is not None else 0))
        shown += 1
