# -*- coding: utf-8 -*-
"""主 VM 入口 (首次 2E7FE8) 全量 dump + 一致性 trace + 非确定性事件记录。

输出 main_entry/:
  manifest.json   内存区域 (零跳过 runs) + 入口寄存器 + 入口时刻
  memblob.bin     所有非零 run 的拼接 blob
  events.json     入口后的 rand/srand/time/getrandom/... 事件序列
  ref_output.json 本次运行产生的 8 个头 (纯算 VM 的比对目标)
  trace_main_entry.log  与 trace_native_truth 同格式的执行 trace

运行: python -u dump_main_entry.py  (init ~45s + 调用 ~15s, 建议后台)
"""
import os, sys, time, struct, json, faulthandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
faulthandler.enable()
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import (
    UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3,
    UC_ARM64_REG_X4, UC_ARM64_REG_X5, UC_ARM64_REG_X6, UC_ARM64_REG_X7,
    UC_ARM64_REG_X8, UC_ARM64_REG_X9, UC_ARM64_REG_X10, UC_ARM64_REG_X11,
    UC_ARM64_REG_X12, UC_ARM64_REG_X13, UC_ARM64_REG_X14, UC_ARM64_REG_X15,
    UC_ARM64_REG_X16, UC_ARM64_REG_X17, UC_ARM64_REG_X18, UC_ARM64_REG_X19,
    UC_ARM64_REG_X20, UC_ARM64_REG_X21, UC_ARM64_REG_X22, UC_ARM64_REG_X23,
    UC_ARM64_REG_X24, UC_ARM64_REG_X25, UC_ARM64_REG_X26, UC_ARM64_REG_X27,
    UC_ARM64_REG_X28, UC_ARM64_REG_X29, UC_ARM64_REG_X30,
    UC_ARM64_REG_SP, UC_ARM64_REG_PC, UC_ARM64_REG_LR)
from xperseus_emu import MetasecEmu, parse_header_buffer

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "main_entry")
os.makedirs(OUT, exist_ok=True)
LOG_PATH = os.path.join(OUT, "trace_main_entry.log")
log = open(LOG_PATH, "w", encoding="utf-8")
T0 = time.time()


def L(msg):
    log.write("[%7.1fs] %s\n" % (time.time() - T0, msg))


def rd(uc_, a, n):
    return bytes(uc_.mem_read(a, n))


def rq(uc_, a):
    return struct.unpack("<Q", rd(uc_, a, 8))[0]


def dump_slots(uc_, frame):
    try:
        slots = struct.unpack("<16Q", rd(uc_, frame + 0x6070, 128))
        pc = struct.unpack("<I", rd(uc_, frame + 0xC, 4))[0]
        f0 = rd(uc_, frame, 1)[0]
        nz = [(i, hex(v)) for i, v in enumerate(slots) if v]
        return "pc=%d f0=%d slotsNZ=%s" % (pc, f0, nz)
    except Exception as e:
        return "slotfail(%r)" % e


# ======================================================================
# 1. init emu
# ======================================================================
L("=== init emu ===")
emu = MetasecEmu(SO, verbose=False)
uc = emu.uc
L("=== init done ===")

# ======================================================================
# 2. 非确定性事件记录 (入口后)
# ======================================================================
events = []
rec_on = [False]


def _rec(kind, val):
    if rec_on[0]:
        events.append([kind, val])


_orig_rand = MetasecEmu._imp_rand
_orig_srand = MetasecEmu._imp_srand
_orig_time = MetasecEmu._imp_time
_orig_cgt = MetasecEmu._imp_clock_gettime
_orig_sys = MetasecEmu._do_syscall


def _patched_rand(self, uc_):
    v = _orig_rand(self, uc_)
    _rec("rand", v)
    return v


def _patched_srand(self, uc_):
    s = uc_.reg_read(UC_ARM64_REG_X0)
    _rec("srand", s & 0xFFFFFFFFFFFFFFFF)
    return _orig_srand(self, uc_)


def _patched_time(self, uc_):
    v = _orig_time(self, uc_)
    _rec("time", v)
    return v


def _patched_cgt(self, uc_):
    t = time.time()
    _rec("clock_gettime", [int(t), int((t % 1) * 1e9)])
    return _orig_cgt(self, uc_)


def _patched_sys(self, nr, uc_):
    if nr == 113:                                   # clock_gettime
        t = time.time()
        s, ns = int(t), int(t % 1 * 1e9)
        _rec("svc_clock_gettime", [s, ns])
        uc_.mem_write(uc_.reg_read(UC_ARM64_REG_X1), struct.pack("<qq", s, ns))
        return 0
    if nr == 169:                                   # gettimeofday
        t = time.time()
        s, us = int(t), int(t % 1 * 1e6)
        _rec("svc_gettimeofday", [s, us])
        uc_.mem_write(uc_.reg_read(UC_ARM64_REG_X0), struct.pack("<qq", s, us))
        return 0
    if nr == 278:                                   # getrandom
        n = min(uc_.reg_read(UC_ARM64_REG_X1), 256)
        import random
        blob = bytes(random.getrandbits(8) for _ in range(n))
        _rec("svc_getrandom", blob.hex())
        uc_.mem_write(uc_.reg_read(UC_ARM64_REG_X0), blob)
        return n
    return _orig_sys(self, nr, uc_)


MetasecEmu._imp_rand = _patched_rand
MetasecEmu._imp_srand = _patched_srand
MetasecEmu._imp_time = _patched_time
MetasecEmu._imp_clock_gettime = _patched_cgt
MetasecEmu._do_syscall = _patched_sys

# ======================================================================
# 3. 主 VM 入口 dump (首次 2E7FE8)
# ======================================================================
dumped = [False]


def dump_memory(uc_):
    """全量 dump: 每 region 裁掉首尾全零页 (64KB) 后 zlib 压缩存盘。"""
    import zlib
    PAGE = 0x10000
    regions = []
    idx = 0
    for r in uc_.mem_regions():
        if isinstance(r, tuple):
            begin, end, perms = r[0], r[1], r[2]
        else:
            begin, end, perms = r.begin, r.end, r.perms
        size = end - begin + 1
        buf = bytearray()
        off = 0
        CH = 0x100000
        while off < size:
            n = min(CH, size - off)
            try:
                buf += rd(uc_, begin + off, n)
            except Exception:
                buf += b"\x00" * n
            off += n
        # 裁剪首尾全零页
        first = last = None
        npage = len(buf) // PAGE
        for i in range(npage):
            seg = buf[i * PAGE:(i + 1) * PAGE]
            if seg.count(0) != len(seg):
                if first is None:
                    first = i
                last = i
        if first is None:
            first, last = 0, 0
        lo = first * PAGE
        hi = min(len(buf), (last + 1) * PAGE)
        kept = bytes(buf[lo:hi])
        comp = zlib.compress(kept, 6)
        name = "mem_%02d.zlib" % idx
        idx += 1
        open(os.path.join(OUT, name), "wb").write(comp)
        regions.append({
            "begin": "0x%X" % (begin + lo), "orig_begin": "0x%X" % begin,
            "end": "0x%X" % (begin + hi), "orig_end": "0x%X" % end,
            "perms": perms, "raw_size": hi - lo, "comp_size": len(comp),
            "file": name})
        L("  region 0x%X-0x%X kept=0x%X..0x%X raw=%d comp=%d"
          % (begin, end, begin + lo, begin + hi, hi - lo, len(comp)))
    return regions


def h_2e7fe8(uc_, address, size, ud):
    x0 = uc_.reg_read(UC_ARM64_REG_X0)
    x1 = uc_.reg_read(UC_ARM64_REG_X1)
    try:
        bcbase = rq(uc_, x0)
        L("[2E7FE8] holder=0x%X bc=0x%X frame=0x%X | %s"
          % (x0, bcbase, x1, dump_slots(uc_, x1)))
    except Exception as e:
        bcbase = 0
        L("[2E7FE8] err %r" % e)
    if not dumped[0]:
        dumped[0] = True
        rec_on[0] = True
        t = time.time()
        regs = {}
        names = [("x%d" % i, r) for i, r in enumerate([
            UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3,
            UC_ARM64_REG_X4, UC_ARM64_REG_X5, UC_ARM64_REG_X6, UC_ARM64_REG_X7,
            UC_ARM64_REG_X8, UC_ARM64_REG_X9, UC_ARM64_REG_X10, UC_ARM64_REG_X11,
            UC_ARM64_REG_X12, UC_ARM64_REG_X13, UC_ARM64_REG_X14, UC_ARM64_REG_X15,
            UC_ARM64_REG_X16, UC_ARM64_REG_X17, UC_ARM64_REG_X18, UC_ARM64_REG_X19,
            UC_ARM64_REG_X20, UC_ARM64_REG_X21, UC_ARM64_REG_X22, UC_ARM64_REG_X23,
            UC_ARM64_REG_X24, UC_ARM64_REG_X25, UC_ARM64_REG_X26, UC_ARM64_REG_X27,
            UC_ARM64_REG_X28, UC_ARM64_REG_X29, UC_ARM64_REG_X30,
            UC_ARM64_REG_SP, UC_ARM64_REG_PC])]
        for nm, r in names:
            regs[nm] = "0x%X" % uc_.reg_read(r)
        L("=== MAIN VM ENTRY: dumping memory ===")
        regions = dump_memory(uc_)
        manifest = {
            "regions": regions,
            "entry_regs": regs,
            "holder_x0": "0x%X" % x0,
            "frame_x1": "0x%X" % x1,
            "bc_base": "0x%X" % bcbase,
            "entry_time_int": int(t),
        }
        json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
        L("=== memory dumped: %d regions ===" % len(regions))


# ======================================================================
# 4. trace hooks (同 trace_native_truth)
# ======================================================================
def h_358e14(uc_, address, size, ud):
    x0 = uc_.reg_read(UC_ARM64_REG_X0)
    x1 = uc_.reg_read(UC_ARM64_REG_X1)
    w2 = uc_.reg_read(UC_ARM64_REG_X2)
    lr = uc_.reg_read(UC_ARM64_REG_LR)
    try:
        tb = rq(uc_, x0)
        line = "[358E14] lr=0x%X frame=0x%X a3=%d tb=0x%X" % (lr, x1, w2, tb)
        if tb:
            v3 = rq(uc_, tb + 8 * (w2 & 0xFFFFFFFF))
            line += " v3=0x%X" % v3
            if v3:
                mi = struct.unpack("<I", rd(uc_, v3 + 0x58, 4))[0]
                cf = rq(uc_, v3)
                ibc = rq(uc_, v3 + 8)
                line += " mi=%d CF=0x%X ibc=0x%X" % (mi, cf, ibc)
        line += " | " + dump_slots(uc_, x1)
        L(line)
    except Exception as e:
        L("[358E14] err %r" % e)


def h_2e6694(uc_, address, size, ud):
    x0 = uc_.reg_read(UC_ARM64_REG_X0)
    try:
        x8, x9 = struct.unpack("<QQ", rd(uc_, x0, 16))
        frame = rq(uc_, x8)
        cf = rq(uc_, x9)
        L("[2E6694-M0in] frame=0x%X v3=0x%X CF=0x%X | %s"
          % (frame, x9, cf, dump_slots(uc_, frame)))
    except Exception as e:
        L("[2E6694] err %r" % e)


def h_2e66b4(uc_, address, size, ud):
    x19 = uc_.reg_read(UC_ARM64_REG_X19)
    L("[2E66B4-M0out] | %s" % dump_slots(uc_, x19))


def h_2e66d0(uc_, address, size, ud):
    x0 = uc_.reg_read(UC_ARM64_REG_X0)
    try:
        v3 = rq(uc_, x0 + 8)
        frame = rq(uc_, rq(uc_, x0))
        ibc = rq(uc_, v3 + 8)
        chain = rq(uc_, frame + 0x10)
        L("[2E66D0-M1in] frame=0x%X v3=0x%X ibc=0x%X chain10=0x%X | %s"
          % (frame, v3, ibc, chain, dump_slots(uc_, frame)))
    except Exception as e:
        L("[2E66D0] err %r" % e)


def h_2f8790(uc_, address, size, ud):
    x19 = uc_.reg_read(UC_ARM64_REG_X19)
    L("[2F8790-022Epost] | %s" % dump_slots(uc_, x19))


def h_2e87c4(uc_, address, size, ud):
    x19 = uc_.reg_read(UC_ARM64_REG_X19)
    L("[2E87C4-op22post] | %s" % dump_slots(uc_, x19))


def mk_helper(name):
    def cb(uc_, address, size, ud):
        x0 = uc_.reg_read(UC_ARM64_REG_X0)
        x1 = uc_.reg_read(UC_ARM64_REG_X1)
        try:
            opd = rd(uc_, x0, 16).hex()
        except Exception:
            opd = "?"
        L("[helper %s] x0=0x%X x1=0x%X opd=%s" % (name, x0, x1, opd))
    return cb


for addr, cb in (
        (0x2E7FE8, h_2e7fe8),
        (0x358E14, h_358e14),
        (0x2E6694, h_2e6694),
        (0x2E66B4, h_2e66b4),
        (0x2E66D0, h_2e66d0),
        (0x2F8790, h_2f8790),
        (0x2E87C4, h_2e87c4),
        (0x309604, mk_helper("309604")),
        (0x30B3B0, mk_helper("30B3B0")),
        (0x30DDBC, mk_helper("30DDBC")),
):
    uc.hook_add(UC_HOOK_CODE, cb, begin=addr, end=addr)

# ---- 控制流骨架钩子: op22/0x22E/op1/RETURN/分支 入口 ----
# 记录 emu 真实执行的 (pc, u16 opcode, handler, a3) — 用于对齐纯算 VM。
MAIN_FRAME = 0x107D91D0
BR_LO, BR_HI = 40, 140


def _h_insn(tag):
    def cb(uc_, address, size, ud):
        x19 = uc_.reg_read(UC_ARM64_REG_X19)
        if x19 != MAIN_FRAME:
            return
        try:
            pc = struct.unpack("<I", rd(uc_, x19 + 0xC, 4))[0]
            if tag in ("br010", "br070", "br092") and not (BR_LO <= pc <= BR_HI):
                return
            x8 = uc_.reg_read(UC_ARM64_REG_X8)
            op = struct.unpack("<H", rd(uc_, x8, 2))[0]
            f8 = struct.unpack("<Q", rd(uc_, x8 + 8, 8))[0]
            f16 = struct.unpack("<Q", rd(uc_, x8 + 16, 8))[0]
            L("[CF %s] h=0x%X pc=%d op=0x%04X f8=0x%X f16=0x%X"
              % (tag, address, pc, op, f8, f16))
        except Exception:
            pass
    return cb


for addr, tag in (
        (0x2E87B4, "op22"),
        (0x2F875C, "op22E"),
        (0x2E807C, "op1"),
        (0x2EBC2C, "ret"),
        (0x2E8508, "br010"),
        (0x2EA374, "br070"),
        (0x2EAE28, "br092"),
):
    uc.hook_add(UC_HOOK_CODE, _h_insn(tag), begin=addr, end=addr)

L("=== hooks installed, calling sub_2E01B8 ===")

url = ("https://aweme.snssdk.com/aweme/v1/general/search/single/"
       "?keyword=test&offset=0&count=10&search_source=normal_search"
       "&device_id=3839455012295091&iid=17978832456789&aid=1128"
       "&version_code=400900&device_type=LE2110&device_brand=OnePlus"
       "&ts=%d&_rticket=%d&cdid=12345678-1234-1234-1234-123456789012"
       % (1788322000, 1788322000000))
headers = {
    "host": "aweme.snssdk.com",
    "user-agent": ("com.ss.android.ugc.aweme/400901 (Linux; U; Android 14;"
                   " zh_CN; LE2110; Build/RKQ1.211119.001;)"),
    "accept-encoding": "gzip",
    "sdk-version": "2",
    "aid": "1128",
    "accept": "application/json",
    "content-type": "application/x-www-form-urlencoded",
    "x-ss-dp": "1128",
    "pass-through": "x-gorgon|x-khronos|x-ladon|x-argus|x-gorgon",
}
cronet = "\r\n".join([str(k) + "\r\n" + str(v) for k, v in headers.items()]) + "\r\n"

ref_out = {}
try:
    buf = emu.call_http_callback(url, cronet)
    L("=== call done, ret=%d bytes ===" % len(buf))
    sigs = parse_header_buffer(buf)
    for k, v in sorted(sigs.items()):
        L("OUT %s: %s" % (k, v))
        ref_out[k] = v
except Exception as e:
    import traceback
    L("CALL FAILED: %r" % e)
    L(traceback.format_exc())

json.dump({"url": url, "cronet": cronet, "output": ref_out},
          open(os.path.join(OUT, "ref_output.json"), "w"), indent=1)
json.dump({"entry_index": 0, "events": events},
          open(os.path.join(OUT, "events.json"), "w"))
L("=== END events=%d ===" % len(events))
log.close()
print("dump_main_entry done ->", OUT)
