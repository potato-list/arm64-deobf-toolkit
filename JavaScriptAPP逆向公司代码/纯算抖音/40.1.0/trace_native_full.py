# -*- coding: utf-8 -*-
"""捕获全部 native dispatch 的方法对象 (正确双重间接寻址)。

sub_358E14 真实派发 (反汇编确认):
    x10 = M[x0]              # T0
    x10 = M[x10]             # T1 = M[T0]
    v3  = M[T1 + 8*a3]       # method object
    kind = M[v3+0x58]; cf = M[v3]; ibc = M[v3+8]; cnt = M[v3+0x20]
    handler = off_3E41D8[kind]

输出: native_calls_full.json  [{tb, a3, v3, kind, cf, ibc, cnt, slots, pc}, ...]
运行: CIM 后台, python -u trace_native_full.py
"""
import os, sys, time, struct, faulthandler, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
faulthandler.enable()
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import UC_ARM64_REG_X0 as RX0, UC_ARM64_REG_X1 as RX1, UC_ARM64_REG_X2 as RX2, UC_ARM64_REG_LR
from xperseus_emu import MetasecEmu, parse_header_buffer

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = os.path.dirname(os.path.abspath(__file__))

T0 = time.time()


def L(msg):
    print("[%7.1fs] %s" % (time.time() - T0, msg), flush=True)


L("=== init emu ===")
emu = MetasecEmu(SO, verbose=False)
uc = emu.uc
L("=== init done ===")


def rd(a, n):
    return bytes(uc.mem_read(a, n))


def rq(a):
    return struct.unpack("<Q", rd(a, 8))[0]


records = []


def h_358e14(uc_, address, size, ud):
    x0 = uc_.reg_read(RX0)
    frame = uc_.reg_read(RX1)
    a3 = uc_.reg_read(RX2) & 0xFFFFFFFF
    lr = uc_.reg_read(UC_ARM64_REG_LR)
    rec = {"lr": hex(lr), "frame": hex(frame), "a3": a3}
    try:
        t0 = rq(x0)
        t1 = rq(t0) if t0 else 0
        v3 = rq(t1 + 8 * a3) if t1 else 0
        rec["tb"] = hex(t0)
        rec["t1"] = hex(t1)
        rec["v3"] = hex(v3)
        if v3:
            rec["kind"] = int.from_bytes(rd(v3 + 0x58, 4), "little")
            rec["cf"] = hex(rq(v3))
            rec["ibc"] = hex(rq(v3 + 8))
            rec["cnt"] = hex(rq(v3 + 0x20))
        # slots 快照
        pc = struct.unpack("<I", rd(frame + 0xC, 4))[0]
        f0 = rd(frame, 1)[0]
        slots = struct.unpack("<16Q", rd(frame + 0x6070, 128))
        rec["pc"] = pc
        rec["f0"] = f0
        rec["slots"] = {i: hex(v) for i, v in enumerate(slots) if v}
    except Exception as e:
        rec["err"] = repr(e)
    records.append(rec)


uc.hook_add(UC_HOOK_CODE, h_358e14, begin=0x358E14, end=0x358E14)
L("=== hook installed, calling sub_2E01B8 ===")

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

out = {}
try:
    buf = emu.call_http_callback(url, cronet)
    L("=== call done, ret=%d bytes ===" % len(buf))
    sigs = parse_header_buffer(buf)
    out["sigs"] = sigs
    for k, v in sorted(sigs.items()):
        L("OUT %s: %s" % (k, v[:50]))
except Exception as e:
    import traceback
    L("CALL FAILED: %r" % e)
    L(traceback.format_exc())

L("native dispatches captured: %d" % len(records))
out["records"] = records
with open(os.path.join(HERE, "native_calls_full.json"), "w") as f:
    json.dump(out, f, indent=1)
L("saved native_calls_full.json")
L("=== END ===")
