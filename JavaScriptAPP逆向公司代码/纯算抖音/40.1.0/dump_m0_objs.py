# -*- coding: utf-8 -*-
"""补 dump M0 方法对象: hook 2E6694 入口, v3 = rq(x0+8), dump 0x60B 去重。
同时记录主 frame (2E7FE8 x1 第一次) 与其 bc holder (x0)。
输出: vmrun/m0_objs.json, vmrun/main_vm.json
"""
import os, sys, time, struct, json, faulthandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
faulthandler.enable()
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import UC_ARM64_REG_X0, UC_ARM64_REG_X1
from xperseus_emu import MetasecEmu, parse_header_buffer

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "vmrun")
LOG = open(os.path.join(OUT, "dump_m0.log"), "w", encoding="utf-8")


def L(msg):
    LOG.write("%s\n" % msg)


def rd(uc_, a, n):
    return bytes(uc_.mem_read(a, n))


def rq(uc_, a):
    return struct.unpack("<Q", rd(uc_, a, 8))[0]


m0_objs = {}
main_vm = {}


def h_2e6694(uc_, address, size, ud):
    x0 = uc_.reg_read(UC_ARM64_REG_X0)
    try:
        v3 = rq(uc_, x0 + 8)
        if v3 and v3 not in m0_objs:
            raw = rd(uc_, v3, 0x60)
            m0_objs[v3] = raw.hex()
            cf = struct.unpack_from("<Q", raw, 0)[0]
            kind = struct.unpack_from("<Q", raw, 0x58)[0]
            L("M0 v3=0x%X kind=%d CF=0x%X raw=%s" % (v3, kind, cf, raw.hex()))
    except Exception as e:
        L("M0 err %r" % e)


def h_2e7fe8(uc_, address, size, ud):
    if main_vm:
        return
    x0 = uc_.reg_read(UC_ARM64_REG_X0)
    x1 = uc_.reg_read(UC_ARM64_REG_X1)
    try:
        main_vm["holder"] = x0
        main_vm["frame"] = x1
        main_vm["bc_ptr"] = rq(uc_, x0)
        open(os.path.join(OUT, "main_frame2.bin"), "wb").write(rd(uc_, x1, 0x8000))
        L("MAINVM holder=0x%X frame=0x%X bc=0x%X" % (x0, x1, main_vm["bc_ptr"]))
    except Exception as e:
        L("mainvm err %r" % e)


L("=== init ===")
emu = MetasecEmu(SO, verbose=False)
uc = emu.uc
for addr, cb in ((0x2E6694, h_2e6694), (0x2E7FE8, h_2e7fe8)):
    uc.hook_add(UC_HOOK_CODE, cb, begin=addr, end=addr)
L("=== hooks ok ===")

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
    "accept-encoding": "gzip", "sdk-version": "2", "aid": "1128",
    "accept": "application/json",
    "content-type": "application/x-www-form-urlencoded",
    "x-ss-dp": "1128",
    "pass-through": "x-gorgon|x-khronos|x-ladon|x-argus|x-gorgon",
}
cronet = "\r\n".join([str(k) + "\r\n" + str(v) for k, v in headers.items()]) + "\r\n"

try:
    buf = emu.call_http_callback(url, cronet)
    L("=== done ret=%d ===" % len(buf))
    for k, v in sorted(parse_header_buffer(buf).items()):
        L("OUT %s: %s" % (k, v[:48]))
except Exception as e:
    import traceback
    L("FAIL %r" % e)
    L(traceback.format_exc())

json.dump({hex(k): v for k, v in m0_objs.items()},
          open(os.path.join(OUT, "m0_objs.json"), "w"), indent=1)
if main_vm:
    json.dump({k: (hex(v) if isinstance(v, int) else v) for k, v in main_vm.items()},
              open(os.path.join(OUT, "main_vm.json"), "w"), indent=1)
L("=== END m0=%d ===" % len(m0_objs))
LOG.close()
print("m0 dump done")
