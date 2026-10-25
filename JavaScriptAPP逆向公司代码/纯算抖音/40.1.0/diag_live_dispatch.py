# -*- coding: utf-8 -*-
"""诊断 live 内存镜像的 dispatch 表: field16 值分布 + 表内容验证。"""
import os, sys, json, struct
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, KIND_M0, KIND_M1, KIND_M2

vm = XPerseusVM(HERE)
manifest = vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
fr = vm.frame

print("=== region map ===")
for a in sorted(fr.heap.keys()):
    print("  0x%X len=0x%X" % (a, len(fr.heap[a])))


def rq(a):
    try:
        return fr.heap_read64(a)
    except Exception:
        return 0


def r32(a):
    try:
        return fr.heap_read32(a)
    except Exception:
        return 0


# 1) 旧静态表地址在镜像中的状态
print("\n=== static table addrs in image ===")
for a in (0x304CF420, 0x304CF520, 0x304CB550):
    r = fr._find_region(a)
    print("  0x%X -> %s" % (a, ("OK q=0x%X" % rq(a)) if r else "UNMAPPED"))

# 2) 主 bc 中 op22(0x16)/op1(0x01)/0x22E 的 field16 分布
bc = vm.bc
n = len(bc) // 48
f16_by_op = {0x16: Counter(), 0x01: Counter(), 0x22E: Counter()}
for pc in range(n):
    op = struct.unpack_from("<H", bc, pc * 48)[0]
    if op in f16_by_op:
        f16 = struct.unpack_from("<Q", bc, pc * 48 + 16)[0]
        f8 = struct.unpack_from("<Q", bc, pc * 48 + 8)[0]
        f16_by_op[op][(f16, op)] += 1
print("\n=== field16 distribution (top5 each) ===")
for op, cnt in f16_by_op.items():
    print(" op 0x%X: %d distinct" % (op, len(cnt)))
    for (f16, _), c in cnt.most_common(5):
        print("   f16=0x%X x%d" % (f16, c))

# 3) 验证 op22 field16 表内容: tb = f16 或 *f16; mo = tb+8*a3; kind=mo+0x58
print("\n=== op22 table validation ===")
checked = 0
ok_single = ok_double = bad = 0
samples = []
for pc in range(n):
    op = struct.unpack_from("<H", bc, pc * 48)[0]
    if op != 0x16 or checked >= 12:
        continue
    checked += 1
    f16 = struct.unpack_from("<Q", bc, pc * 48 + 16)[0]
    f8 = struct.unpack_from("<Q", bc, pc * 48 + 8)[0]
    a3 = f8 & 0xFFFFFFFF
    mo1 = rq(f16 + 8 * a3)
    tb = rq(f16)
    mo2 = rq(tb + 8 * a3) if tb and tb >= 0x1000 else 0
    k1 = rq(mo1 + 0x58) if mo1 and mo1 >= 0x1000 else -1
    k2 = rq(mo2 + 0x58) if mo2 and mo2 >= 0x1000 else -1
    tag = ""
    if mo1 and mo1 >= 0x1000 and k1 in (KIND_M0, KIND_M1, KIND_M2):
        ok_single += 1
        tag = "single"
    elif mo2 and mo2 >= 0x1000 and k2 in (KIND_M0, KIND_M1, KIND_M2):
        ok_double += 1
        tag = "double"
    else:
        bad += 1
        tag = "BAD"
    if len(samples) < 12:
        samples.append("  pc=%-5d f16=0x%X a3=%-3d mo1=0x%X k1=%d mo2=0x%X k2=%d %s"
                       % (pc, f16, a3, mo1, k1, mo2, k2, tag))
print("\n".join(samples))
print("  ok_single=%d ok_double=%d bad=%d" % (ok_single, ok_double, bad))

# 4) dispatch_full.json 的 key 分布 vs live f16
dp = os.path.join(HERE, "dispatch_full.json")
if os.path.exists(dp):
    dt = json.load(open(dp, encoding="utf-8"))
    tbs = Counter()
    for (tbs_, a3) in dt.keys():
        tbs_[tbs_] += 1
    print("\n=== dispatch_full.json tb keys (top8) ===")
    for t, c in tbs.most_common(8):
        print("   tb=%s x%d" % (t, c))

# 5) 0x3006A4E0 附近表内容 (M1 table 候选)
print("\n=== table dump @0x3006A4E0 (16 entries) ===")
for i in range(16):
    mo = rq(0x3006A4E0 + 8 * i)
    if mo and mo >= 0x1000:
        kind = rq(mo + 0x58)
        cf = rq(mo)
        ibc = rq(mo + 8)
        cnt = r32(mo)
        print("  [%2d] mo=0x%X kind=%d cf=0x%X cnt=%d ibc=0x%X" % (i, mo, kind, cf, cnt, ibc))
    else:
        print("  [%2d] mo=0x%X" % (i, mo))
