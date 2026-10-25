# -*- coding: utf-8 -*-
"""pointer-mode native call 全面诊断 (不读 .so):
1. 完整反汇编 11 个 native_call 类 pointer handler:
   - bl 358E14 时 x0 的来源 (field8+8 模式 / &field16 模式 / 其他)
   - PC delta (add wN, wM, #K + str wN,[x19,#0xC])
   - bl 前后的其他原语
2. 从 main_entry 镜像验证 desc 链: a3=*(u32*)f8, tb=*(u64*)(f8+8),
   tbl=*(u64*)tb, mo=*(tbl+8*a3), kind=*(mo+0x58)
3. 与 trace_main_entry.log 的 [358E14] 序列对照 (pc -> a3)
"""
import os, re, json, struct, zlib
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "main_entry")

with open(os.path.join(IMG, "manifest.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)
regions = []
for r in manifest["regions"]:
    begin = int(r["begin"], 0)
    buf = zlib.decompress(open(os.path.join(IMG, r["file"]), "rb").read())
    regions.append([begin, buf])


def read_va(va, n):
    for base, buf in regions:
        if base <= va < base + len(buf):
            off = va - base
            return buf[off:off + n]
    return None


def r8(va):
    b = read_va(va, 1)
    return b[0] if b else None


def r16(va):
    b = read_va(va, 2)
    return struct.unpack("<H", b)[0] if b and len(b) == 2 else None


def r32(va):
    b = read_va(va, 4)
    return struct.unpack("<I", b)[0] if b and len(b) == 4 else None


def r64(va):
    b = read_va(va, 8)
    return struct.unpack("<Q", b)[0] if b and len(b) == 8 else None


md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

# ---- 主 bc ----
bc_base = int(manifest["bc_base"], 0)
holder = int(manifest["holder_x0"], 0)
mo_main = holder - 8
cnt = r32(mo_main)
ibc = r64(mo_main + 8)
print("main mo=0x%X cnt=%d ibc=0x%X (manifest bc_base=0x%X)"
      % (mo_main, cnt, ibc, bc_base))
# bc 实际可用长度: 到所在 region 末尾 (mo 的 cnt 字段并非指令数上限)
avail = 0
for base, buf in regions:
    if base <= bc_base < base + len(buf):
        avail = base + len(buf) - bc_base
        break
cnt = min(cnt, avail // 48)
print("bc avail=%d bytes -> using cnt=%d insns" % (avail, cnt))
bc = read_va(bc_base, cnt * 48)

# 指令清单
NATIVE_PTR_OPS = [0x123, 0x159, 0x15E, 0x1CD, 0x22E, 0x26C, 0x270,
                  0x292, 0x2A3, 0x2D9, 0x2FD]
insns_by_op = {}
for pc in range(cnt):
    op = struct.unpack_from("<H", bc, pc * 48)[0]
    if op in NATIVE_PTR_OPS:
        f8 = struct.unpack_from("<Q", bc, pc * 48 + 8)[0]
        f16 = struct.unpack_from("<Q", bc, pc * 48 + 16)[0]
        insns_by_op.setdefault(op, []).append((pc, f8, f16))

# ---- 1. handler 反汇编分析 ----
X25 = 0x3E1E58  # dispatch table


def handler_of(op):
    return r64(X25 + 8 * op)


def analyze_handler(op):
    h = handler_of(op)
    if not h or not (0x2E0000 <= h < 0x400000):
        return None
    blob = read_va(h, 0x120)
    out = {"handler": h, "pc_delta": None, "x0_at_bl": None,
           "pre_native": [], "post_native": [], "warn": []}
    seen_bl = False
    for ins in md.disasm(blob, h):
        m, o = ins.mnemonic, ins.op_str.replace(" ", "")
        if not seen_bl:
            out["pre_native"].append("0x%X: %s %s" % (ins.address, m, o))
        else:
            out["post_native"].append("0x%X: %s %s" % (ins.address, m, o))
        if m == "bl" and "0x358e14" in o:
            seen_bl = True
        # PC delta: add wN, wM, #K 紧邻 str wN, [x19, #0xc]
        if m == "add":
            mm = re.match(r"(w\d+),(w\d+),#(0x[0-9a-f]+|\d+)$", o)
            if mm:
                out["_last_add"] = (mm.group(1), int(mm.group(3), 0))
        if m == "str" and re.match(r"w\d+,\[x(19|23),#0xc\]", o):
            la = out.pop("_last_add", None)
            if la and la[0] == o.split(",")[0]:
                out["pc_delta"] = la[1]
        # x0 来源: ldr w2, [x0], #8 → x0=field8+8 模式; add x0, x8, #0x10 → &field16
        if m == "ldr" and o == "w2,[x0],#8":
            out["x0_at_bl"] = "field8+8 (post-inc)"
        if m == "add" and o == "x0,x8,#0x10":
            out["x0_at_bl"] = "&field16"
        if seen_bl and len(out["post_native"]) >= 14:
            break
        if len(out["pre_native"]) > 80:
            break
    return out


print("\n=== 1. native pointer handler 分析 ===")
for op in NATIVE_PTR_OPS:
    a = analyze_handler(op)
    if not a:
        print("op=0x%03X handler 非法" % op)
        continue
    print("op=0x%03X h=0x%X pc_delta=%s x0=%s"
          % (op, a["handler"], a["pc_delta"], a["x0_at_bl"]))
    print("   pre : %s" % " | ".join(x.split(": ", 1)[1] for x in a["pre_native"][-12:]))
    print("   post: %s" % " | ".join(x.split(": ", 1)[1] for x in a["post_native"][:8]))

# ---- 2. desc 链验证 ----
print("\n=== 2. desc 链验证 (镜像) ===")
for op in NATIVE_PTR_OPS:
    for (pc, f8, f16) in insns_by_op.get(op, [])[:4]:
        a3 = r32(f8) if r8(f8) is not None else None
        tb = r64(f8 + 8) if a3 is not None else None
        tbl = r64(tb) if tb and tb >= 0x1000 else None
        mo = r64(tbl + 8 * a3) if tbl and tbl >= 0x1000 else None
        kind = r64(mo + 0x58) if mo and mo >= 0x1000 else None
        # 对照 field16 operand
        b0 = r8(f16)
        print("op=0x%03X pc=%-5d f8=0x%X f16=0x%X | a3=%s tb=0x%X tbl=0x%X mo=0x%X kind=%s | f16.b0=%s"
              % (op, pc, f8, f16, a3, tb or 0, tbl or 0, mo or 0, kind, b0))

# ---- 3. trace 对照 ----
print("\n=== 3. trace [358E14] 对照 ===")
tb_set = set()
trace_seq = []  # (pc, a3, lr)
pat = re.compile(r"\[358E14\] lr=0x([0-9a-fA-F]+) frame=0x([0-9a-fA-F]+) a3=(\d+) tb=0x([0-9a-fA-F]+).*\| pc=(\d+)")
with open(os.path.join(IMG, "trace_main_entry.log"), "r", encoding="utf-8") as f:
    for line in f:
        m = pat.search(line)
        if m:
            lr, frame, a3, tb, pc = int(m.group(1), 16), int(m.group(2), 16), \
                int(m.group(3)), int(m.group(4), 16), int(m.group(5))
            if frame == int(manifest["frame_x1"], 0):
                tb_set.add(tb)
                trace_seq.append((pc, a3, lr))
print("trace 主 frame 358E14 次数=%d  不同 tb=%s" % (len(trace_seq), [hex(x) for x in tb_set]))

# 用 (pc->a3) 与镜像指令核对
ok = bad = 0
for (pc, a3, lr) in trace_seq:
    if pc >= cnt:
        continue
    op = struct.unpack_from("<H", bc, pc * 48)[0]
    if op in NATIVE_PTR_OPS:
        f8 = struct.unpack_from("<Q", bc, pc * 48 + 8)[0]
        exp = r32(f8)
        if exp == a3:
            ok += 1
        else:
            bad += 1
            if bad <= 8:
                print("MISMATCH op=0x%X pc=%d trace_a3=%d img_a3=%s" % (op, pc, a3, exp))
print("ptr native (pc->a3) 核对: ok=%d bad=%d" % (ok, bad))
