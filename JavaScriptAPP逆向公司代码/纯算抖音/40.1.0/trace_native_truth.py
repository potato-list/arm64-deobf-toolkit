# -*- coding: utf-8 -*-
"""emu ground-truth 追踪: native call 全貌 (CF slots / M1 内层 VM / PC 恢复 / helper)。

输出: trace_native_truth.log
运行: python -u trace_native_truth.py  (init ~40s + 调用 ~60s, 建议后台)
"""
import os, sys, time, struct, faulthandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
faulthandler.enable()
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import (
    UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X19,
    UC_ARM64_REG_LR)
from xperseus_emu import MetasecEmu, parse_header_buffer

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(HERE, "trace_native_truth.log")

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


L("=== init emu ===")
emu = MetasecEmu(SO, verbose=False)
uc = emu.uc
L("=== init done ===")

vm_entries = [0]


def h_2e7fe8(uc_, address, size, ud):
    x0 = uc_.reg_read(UC_ARM64_REG_X0)
    x1 = uc_.reg_read(UC_ARM64_REG_X1)
    vm_entries[0] += 1
    try:
        bcbase = rq(uc_, x0)
        L("[VM#%d 2E7FE8] holder=0x%X bc=0x%X frame=0x%X | %s"
          % (vm_entries[0], x0, bcbase, x1, dump_slots(uc_, x1)))
    except Exception as e:
        L("[VM#%d 2E7FE8] err %r" % (vm_entries[0], e))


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
                if mi == 1 and ibc:
                    try:
                        line += " ibc_head=%s" % rd(uc_, ibc, 24).hex()
                    except Exception:
                        pass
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

try:
    buf = emu.call_http_callback(url, cronet)
    L("=== call done, ret=%d bytes ===" % len(buf))
    sigs = parse_header_buffer(buf)
    for k, v in sorted(sigs.items()):
        L("OUT %s: %s" % (k, v[:80] + ("..." if len(v) > 80 else "")))
except Exception as e:
    import traceback
    L("CALL FAILED: %r" % e)
    L(traceback.format_exc())

L("=== END ===")
log.close()
print("trace written to", LOG_PATH)
