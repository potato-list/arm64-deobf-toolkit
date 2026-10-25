# -*- coding: utf-8 -*-
"""离线重放 trace_native_truth.log 的 native 调用:
正确解引用链 mo = *( *(field16) + 8*a3 ), mi = *(mo+0x58), cf = *(mo)。
依赖 vm_init_meta.json + vm_init_heap.bin + vm_init_pointed_regions.json 提供内存。
"""
import re, json, struct, os, collections, sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import xperseus_pure as xp

vm = xp.XPerseusVM(BASE)
meta = os.path.join(BASE, "vm_init_meta.json")
vm.load_state(meta,
              os.path.join(BASE, "vm_init_frame.bin"),
              os.path.join(BASE, "vm_init_heap.bin"),
              os.path.join(BASE, "vm_init_pointed_regions.json"))
fr = vm.frame

def rq(addr):
    return struct.unpack("<Q", fr.heap_read(addr, 8))[0]

def r32(addr):
    return struct.unpack("<I", fr.heap_read(addr, 4))[0]

mi_cnt = collections.Counter()
cf_by_mi = collections.defaultdict(collections.Counter)
mo_info = {}
callseq = []   # (pc, lr, a3, mo, mi, cf)
bad = 0
n = 0
for l in open(os.path.join(BASE, "trace_native_truth.log"), encoding="utf-8", errors="replace"):
    i = l.find("[358E14]")
    if i < 0:
        continue
    n += 1
    m = re.search(r"lr=0x([0-9A-F]+) frame=0x([0-9A-F]+) a3=(\d+) tb=0x([0-9A-F]+)", l)
    if not m:
        continue
    lr, frame, a3, tb = m.groups()
    a3 = int(a3)
    tb = int(tb, 16)
    p1 = rq(tb) if tb else 0
    mo = rq(p1 + 8 * a3) if p1 else 0
    if mo and mo > 0x10000:
        mi = rq(mo + 0x58)
        cf = rq(mo)
        cnt = r32(mo)
        ibc = rq(mo + 8)
    else:
        mi, cf, cnt, ibc = -1, 0, 0, 0
        bad += 1
    mi_cnt[mi] += 1
    cf_by_mi[mi][cf] += 1
    pcm = re.search(r"pc=(\d+)", l)
    pc = int(pcm.group(1)) if pcm else -1
    callseq.append((pc, lr, a3, mo, mi, cf, cnt, ibc))
    if mo not in mo_info:
        mo_info[mo] = (mi, cf, cnt, ibc)

print("total [358E14]:", n, "parsed:", len(callseq), "bad(mo=0):", bad)
print("mi distribution:", dict(mi_cnt))
for mi in sorted(cf_by_mi):
    print("mi=%s (%d):" % (hex(mi) if mi >= 0 else mi, sum(cf_by_mi[mi].values())),
          {hex(k) if isinstance(k, int) else k: v for k, v in cf_by_mi[mi].most_common(8)})
print()
print("unique method objs:", len(mo_info))
for mo, (mi, cf, cnt, ibc) in sorted(mo_info.items()):
    print("mo=0x%X mi=%d cf=0x%X cnt=%d ibc=0x%X" % (mo, mi, cf, cnt, ibc))

# 保存调用序列
out = {"calls": [{"pc": c[0], "lr": c[1], "a3": c[2], "mo": c[3], "mi": c[4],
                  "cf": c[5], "cnt": c[6], "ibc": c[7]} for c in callseq]}
with open(os.path.join(BASE, "vmrun", "native_calls_resolved.json"), "w") as f:
    json.dump(out, f, indent=1)
print("saved vmrun/native_calls_resolved.json")
