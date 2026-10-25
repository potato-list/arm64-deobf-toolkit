# -*- coding: utf-8 -*-
"""从 vm_init 堆 dump 静态提取 native 调用表:
   遍历主 bc 的 native 类指令 -> (a3, field16) -> 方法对象 -> kind/CF/ibc
输出: native_table.json + m1_bc_full_<v3>.bin (内层 bc 全量)
"""
import struct, os, json, collections

HERE = os.path.dirname(os.path.abspath(__file__))
bc = open(os.path.join(HERE, "vm_init_bc.bin"), "rb").read()
heap = open(os.path.join(HERE, "vm_init_heap.bin"), "rb").read()
meta = json.load(open(os.path.join(HERE, "vm_init_meta.json"), encoding="utf-8"))

print("bc=%d bytes (%d insns)" % (len(bc), len(bc) // 48))
print("heap=%d bytes" % len(heap))
print("meta keys:", list(meta.keys())[:20])

# heap 布局: meta.heap_regions [{offset, addr, size}...]
regions = meta.get("heap_regions") or meta.get("pointed_regions_summary") or []
print("heap regions:", len(regions))
if regions:
    print("region[0]:", {k: regions[0][k] for k in list(regions[0])[:6]})


def _int(v):
    return int(v, 16) if isinstance(v, str) else v


def heap_read(addr, n):
    for r in regions:
        a = _int(r.get("addr", r.get("guest_addr")))
        size = _int(r.get("size", r.get("len")))
        off = _int(r.get("offset", r.get("file_offset", 0)))
        if a is not None and a <= addr and addr + n <= a + size:
            return heap[off + (addr - a): off + (addr - a) + n]
    return None


def rq(addr):
    b = heap_read(addr, 8)
    return struct.unpack("<Q", b)[0] if b else None


NATIVE_OPS = {0x0016, 0x0001, 0x022E, 0x01A7, 0x0211, 0x02A1}
n = len(bc) // 48
calls = []
vtables = {}
methods = {}

for i in range(n):
    off = i * 48
    op = struct.unpack_from("<H", bc, off)[0]
    if op not in NATIVE_OPS:
        continue
    a3 = struct.unpack_from("<I", bc, off + 8)[0]
    f16 = struct.unpack_from("<Q", bc, off + 16)[0]
    ent = {"pc": i, "op": op, "a3": a3, "f16": f16}
    vt_base = rq(f16)
    if vt_base is None:
        ent["err"] = "vt_base unreadable"
        calls.append(ent)
        continue
    ent["vt_base"] = vt_base
    mobj = rq(vt_base + 8 * a3)
    if mobj is None:
        ent["err"] = "mobj unreadable"
        calls.append(ent)
        continue
    ent["mobj"] = mobj
    if mobj not in methods:
        obj_raw = heap_read(mobj, 0x60)
        if obj_raw is None:
            ent["err"] = "mobj body unreadable"
            methods[mobj] = None
            continue
        kind = struct.unpack_from("<Q", obj_raw, 0x58)[0]
        m = {"kind": kind, "raw_hex": obj_raw.hex()}
        if kind == 0:
            m["cf"] = struct.unpack_from("<Q", obj_raw, 0)[0]
        else:
            ibc = struct.unpack_from("<Q", obj_raw, 8)[0]
            m["ibc"] = ibc
            cnt = struct.unpack_from("<I", obj_raw, 0)[0]
            m["insn_count_field0"] = cnt
        methods[mobj] = m
    ent["method"] = methods[mobj]
    calls.append(ent)

print("\n=== native 类指令: %d ===" % len(calls))
opcnt = collections.Counter(c["op"] for c in calls)
print("by op:", dict(opcnt))
errs = collections.Counter(c.get("err", "") for c in calls)
print("errs:", dict(errs))

kindcnt = collections.Counter()
cfcnt = collections.Counter()
for c in calls:
    m = c.get("method")
    if m:
        kindcnt[m["kind"]] += 1
        if m["kind"] == 0:
            cfcnt["0x%X" % m["cf"]] += 1
print("by kind:", dict(kindcnt))
print("\n=== M0 CF 分布 (静态) ===")
for cf, k in cfcnt.most_common(40):
    print(f"  {cf}: {k}")

json.dump({"calls": calls, "methods": {hex(k): v for k, v in methods.items()}},
          open(os.path.join(HERE, "native_table.json"), "w", encoding="utf-8"),
          indent=1)
print("\nwrote native_table.json")

# dump M1 内层 bc 全量
os.makedirs(os.path.join(HERE, "m1_full"), exist_ok=True)
for mobj, m in methods.items():
    if m and m.get("kind") == 1 and m.get("ibc"):
        ibc = m["ibc"]
        cnt = m.get("insn_count_field0", 0)
        blob = heap_read(ibc, max(cnt, 1) * 48) if cnt else None
        if blob is None:
            # 逐步扩展尝试 (最多 4096 条)
            blob = heap_read(ibc, 4096 * 48)
        if blob:
            with open(os.path.join(HERE, "m1_full", "m1_%X_%d.bin" % (mobj, cnt)), "wb") as f:
                f.write(blob)
print("dumped m1_full/")
