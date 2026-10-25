# -*- coding: utf-8 -*-
"""综合诊断:
1. X25 表 (0x3E1E58) opcode->handler 映射 + lr 归属
2. live 程序 (Program A) opcode 直方图
3. op22E (0x22E) 语义验证: a3=*(u32*)f8, tb=*(u64*)(f8+8), tbl=*(u64*)tb,
   mo=*(u64*)(tbl+8*a3), kind=*(mo+0x58); f16 描述符 {b0,b1,s16}
4. 与 trace [CF op22E] / [CF op22] 条目交叉核对 (pc, f8, f16)
"""
import os, sys, json, struct, zlib, re
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "main_entry")
with open(os.path.join(IMG, "manifest.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)
heap = {}
for r in manifest["regions"]:
    begin = int(r["begin"], 0)
    heap[begin] = zlib.decompress(open(os.path.join(IMG, r["file"]), "rb").read())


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


def r16(a):
    b, buf = _find(a)
    return struct.unpack_from("<H", buf, a - b)[0] if b is not None else None


def r8(a):
    b, buf = _find(a)
    return buf[a - b] if b is not None else None


X25 = 0x3E1E58
LRS = [0x2FA7E4, 0x2FBCA0, 0x2E87C4, 0x2F8790, 0x2FC428, 0x2F1838,
       0x2F13B0, 0x2FFD60, 0x2F5440, 0x2FC208, 0x2FAA68, 0x2FF480,
       0x2EF494, 0x2FE0E8, 0x2F83C4, 0x2FA45C, 0x2EF740, 0x30DFCC,
       0x2FFE70, 0x2F9C28, 0x2F0E84, 0x2F4ECC, 0x2F40EC, 0x2F12D8]

op2h = {}
for op in range(0x400):
    h = rq(X25 + 8 * op)
    if h and 0x2E0000 <= h < 0x400000:
        op2h[op] = h

lr2entry = {}
for lr in LRS:
    cands = [(h, op) for op, h in op2h.items() if lr - 0x100 <= h <= lr]
    cands.sort(key=lambda x: -x[0])
    lr2entry[lr] = cands[0] if cands else None

print("=== lr -> (opcode, handler entry) ===")
for lr in LRS:
    e = lr2entry.get(lr)
    if e:
        print("lr=0x%X -> op=0x%03X entry=0x%X (delta=0x%X)" % (lr, e[1], e[0], lr - e[0]))
    else:
        print("lr=0x%X -> ???" % lr)

# ---- live 程序 ----
bc_base = int(manifest["bc_base"], 0)
mo = int(manifest["holder_x0"], 0) - 8
cnt = r32(mo)
print("\n=== live 程序: bc_base=0x%X cnt=%d ===" % (bc_base, cnt))
# 区域覆盖检查
b, buf = _find(bc_base)
print("bc_base 所在 region: %s (len=0x%X, 需要 0x%X)" % (
    ("0x%X" % b) if b is not None else "无", len(buf) if buf else 0, cnt * 48))
# 各 region 覆盖范围
print("全部 regions:")
for base in sorted(heap):
    print("  0x%X - 0x%X (0x%X)" % (base, base + len(heap[base]), len(heap[base])))

hist = Counter()
ptr_hist = Counter()
insns = {}
for pc in range(cnt):
    op = r16(bc_base + 48 * pc)
    if op is None:
        continue
    hist[op] += 1
    if op >= 0x100:
        f8 = rq(bc_base + 48 * pc + 8)
        f16 = rq(bc_base + 48 * pc + 16)
        insns[pc] = (op, f8 or 0, f16 or 0)
        ptr_hist[op] += 1

print("\n--- 全部 opcode 直方图 (top 60) ---")
for op, c in hist.most_common(60):
    h = op2h.get(op, 0)
    print("op=0x%03X n=%-4d h=0x%X" % (op, c, h))

print("\n--- pointer-mode (>=0x100) 直方图 + handler ---")
for op, c in sorted(ptr_hist.items()):
    h = op2h.get(op, 0)
    # 找该 handler 属于哪个已知 lr 家族
    lr_tag = ""
    for lr, e in lr2entry.items():
        if e and e[0] == h:
            lr_tag = " (lr=0x%X)" % lr
    print("op=0x%03X n=%-4d h=0x%X%s" % (op, c, h, lr_tag))

# ---- op22E 语义验证 ----
print("\n=== op22E (0x22E) 验证 ===")
samples = [pc for pc, (op, f8, f16) in sorted(insns.items()) if op == 0x22E][:8]
for pc in samples:
    op, f8, f16 = insns[pc]
    a3 = r32(f8) if f8 else None
    tb = rq(f8 + 8) if f8 else None
    tbl = rq(tb) if tb and tb >= 0x1000 else None
    mo = rq(tbl + 8 * a3) if tbl and tbl >= 0x1000 and a3 is not None else None
    kind = rq(mo + 0x58) if mo and mo >= 0x1000 else None
    b0 = r8(f16) if f16 else None
    b1 = r8(f16 + 1) if f16 else None
    off = r16(f16 + 2) if f16 else None
    print("pc=%-5d f8=0x%X f16=0x%X | a3=%s tb=0x%s tbl=0x%s mo=0x%s kind=%s | desc b0=%s b1=%s off=%d"
          % (pc, f8, f16, a3, ("0x%X" % tb) if tb else "-",
             ("0x%X" % tbl) if tbl else "-", ("0x%X" % mo) if mo else "-",
             kind, b0, b1, off - 0x10000 if off and off >= 0x8000 else off))

# ---- trace 交叉核对 ----
tlog = os.path.join(IMG, "trace_main_entry.log")
if os.path.exists(tlog):
    pat = re.compile(r"\[CF (\w+)\] h=0x([0-9A-F]+) pc=(\d+) op=0x([0-9A-F]+) f8=0x([0-9A-F]+) f16=0x([0-9A-F]+)")
    cf = defaultdict(list)
    with open(tlog, "r", encoding="utf-8", errors="replace") as f:
        for ln in f:
            m = pat.search(ln)
            if m:
                cf[m.group(1)].append((int(m.group(3)), int(m.group(4), 16),
                                       int(m.group(5), 16), int(m.group(6), 16)))
    print("\n=== trace [CF *] 条目统计 ===")
    for k, v in cf.items():
        print("%s: %d 条" % (k, len(v)))

    # op22E: 比对 trace f8/f16 与镜像指令字段
    print("\n--- [CF op22E] trace vs 镜像 ---")
    n_ok = n_bad = 0
    for pc, op, f8, f16 in cf.get("op22E", [])[:200]:
        if pc in insns:
            o2, f8b, f16b = insns[pc]
            if o2 == op and f8b == f8 and f16b == f16:
                n_ok += 1
            else:
                n_bad += 1
                if n_bad <= 5:
                    print("  MISMATCH pc=%d trace(op=0x%X f8=0x%X f16=0x%X) img(op=0x%X f8=0x%X f16=0x%X)"
                          % (pc, op, f8, f16, o2, f8b, f16b))
    print("  op22E 比对: ok=%d bad=%d (of %d in-trace)" % (n_ok, n_bad, len(cf.get("op22E", []))))

    # trace 里 op22E 的 dispatch: 用 trace f8 计算链并对照 emu mo?
    # trace 无 mo; 但可验证 a3/tb 链在镜像中有效
    print("\n--- [CF op22E] 用 trace f8/f16 走解引用链 ---")
    for pc, op, f8, f16 in cf.get("op22E", [])[:8]:
        a3 = r32(f8)
        tb = rq(f8 + 8)
        tbl = rq(tb) if tb and tb >= 0x1000 else None
        mo = rq(tbl + 8 * a3) if tbl and tbl >= 0x1000 else None
        kind = rq(mo + 0x58) if mo and mo >= 0x1000 else None
        print("  pc=%-5d a3=%-3d tb=0x%X tbl=0x%s mo=0x%s kind=%s"
              % (pc, a3, tb, ("0x%X" % tbl) if tbl else "-", ("0x%X" % mo) if mo else "-", kind))

    # op22: f16 是 tb (第1层), tbl=*(u64*)f16, mo=*(tbl+8*a3)
    print("\n--- [CF op22] 用 trace f8/f16 走解引用链 ---")
    for pc, op, f8, f16 in cf.get("op22", [])[:8]:
        a3 = f8 & 0xFFFFFFFF
        tbl = rq(f16)
        mo = rq(tbl + 8 * a3) if tbl and tbl >= 0x1000 else None
        kind = rq(mo + 0x58) if mo and mo >= 0x1000 else None
        print("  pc=%-5d a3=%-3d f16=0x%X tbl=0x%s mo=0x%s kind=%s"
              % (pc, a3, f16, ("0x%X" % tbl) if tbl else "-", ("0x%X" % mo) if mo else "-", kind))
