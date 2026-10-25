# -*- coding: utf-8 -*-
"""最终全量 dump: 主 bc (via X20) + 32 个 M1/M2 方法对象 + 内层 bc 全量 + 主 frame。
输出: vmrun/ 目录 (主 frame/bc + 方法对象表 + m1 bc 全量), 供纯算 VM 使用。
"""
import os, sys, time, struct, json, faulthandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
faulthandler.enable()
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import UC_ARM64_REG_X20, UC_ARM64_REG_X19, UC_ARM64_REG_X0
from xperseus_emu import MetasecEmu, parse_header_buffer

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "vmrun")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "dump.log"), "w", encoding="utf-8")
T0 = time.time()


def L(msg):
    LOG.write("[%7.1fs] %s\n" % (time.time() - T0, msg))


def rd(uc_, a, n):
    return bytes(uc_.mem_read(a, n))


def rq(uc_, a):
    return struct.unpack("<Q", rd(uc_, a, 8))[0]


saved = {"main_bc": False, "main_frame": False}
m1_objs = {}      # v3 -> raw 0x60
m1_bc_saved = set()
first_m1_frame = [None]


def try_save_bc(uc_, holder, tag):
    """holder: *(holder)=bc_ptr; *(holder+8)=insn_count(推测)"""
    if holder in (0, None):
        return
    try:
        bc_ptr = rq(uc_, holder)
        if not bc_ptr or bc_ptr < 0x1000:
            return
        # insn_count: 试 +8, 拿到合理值 (< 200000, *48 < 64MB)
        cnt = rq(uc_, holder + 8)
        name = os.path.join(OUT, "bc_%s_%X.bin" % (tag, holder))
        if cnt and 0 < cnt < 200000:
            blob = rd(uc_, bc_ptr, cnt * 48)
            open(name, "wb").write(blob)
            L("BC[%s] holder=0x%X bc=0x%X cnt=%d (%d B)" % (tag, holder, bc_ptr, cnt, len(blob)))
            return
        # cnt 不合理 -> dump 固定 8192 条
        blob = rd(uc_, bc_ptr, 8192 * 48)
        open(name, "wb").write(blob)
        L("BC[%s] holder=0x%X bc=0x%X cnt?=0x%X fixed8192" % (tag, holder, bc_ptr, cnt or 0))
    except Exception as e:
        L("BC[%s] err %r" % (tag, e))


def h_2e87c4(uc_, address, size, ud):
    """handler 0x16 返回点: X20 = 当前 VM 的 bc holder"""
    if saved["main_bc"]:
        return
    x20 = uc_.reg_read(UC_ARM64_REG_X20)
    if x20:
        saved["main_bc"] = True
        try_save_bc(uc_, x20, "first")


def h_2e66d0(uc_, address, size, ud):
    x0 = uc_.reg_read(UC_ARM64_REG_X0)
    try:
        v3 = rq(uc_, x0 + 8)
        frame = rq(uc_, rq(uc_, x0))
        if first_m1_frame[0] is None:
            first_m1_frame[0] = frame
            # 主 frame 全量 dump (32KB)
            try:
                open(os.path.join(OUT, "main_frame.bin"), "wb").write(rd(uc_, frame, 0x8000))
                L("MAIN FRAME=0x%X dumped 32KB" % frame)
            except Exception as e:
                L("main frame err %r" % e)
        if v3 and v3 not in m1_objs:
            obj = rd(uc_, v3, 0x60)
            m1_objs[v3] = obj.hex()
            kind = struct.unpack_from("<Q", obj, 0x58)[0]
            ibc = struct.unpack_from("<Q", obj, 8)[0]
            cnt = struct.unpack_from("<I", obj, 0)[0]
            L("M v3=0x%X kind=%d ibc=0x%X cnt=%d" % (v3, kind, ibc, cnt))
            if kind == 1 and ibc and (v3 not in m1_bc_saved):
                m1_bc_saved.add(v3)
                try:
                    n = cnt if 0 < cnt < 200000 else 4096
                    open(os.path.join(OUT, "m1_%X.bin" % v3), "wb").write(rd(uc_, ibc, n * 48))
                except Exception as e:
                    L("m1 bc err %r" % e)
    except Exception as e:
        L("M1 err %r" % e)


def h_2e67a8(uc_, address, size, ud):
    x0 = uc_.reg_read(UC_ARM64_REG_X0)
    try:
        # a1[1] = x0+8 处的方法对象; v3 = *(obj+0x20)
        obj = rq(uc_, x0 + 8)
        if obj and obj not in m1_objs:
            raw = rd(uc_, obj, 0x60)
            m1_objs[obj] = raw.hex()
            kind = struct.unpack_from("<Q", raw, 0x58)[0]
            L("M2 obj=0x%X kind=%d raw=%s" % (obj, kind, raw.hex()))
            v3 = struct.unpack_from("<Q", raw, 0x20)[0]
            if v3 and v3 not in m1_objs:
                raw2 = rd(uc_, v3, 0x60)
                m1_objs[v3] = raw2.hex()
                ibc = struct.unpack_from("<Q", raw2, 8)[0]
                cnt = struct.unpack_from("<I", raw2, 0)[0]
                L("M2 inner v3=0x%X cnt=%d ibc=0x%X" % (v3, cnt, ibc))
                if ibc and (v3 not in m1_bc_saved):
                    m1_bc_saved.add(v3)
                    n = cnt if 0 < cnt < 200000 else 4096
                    open(os.path.join(OUT, "m2_%X.bin" % v3), "wb").write(rd(uc_, ibc, n * 48))
    except Exception as e:
        L("M2 err %r" % e)


L("=== init ===")
emu = MetasecEmu(SO, verbose=False)
uc = emu.uc
for addr, cb in ((0x2E87C4, h_2e87c4), (0x2E66D0, h_2e66d0), (0x2E67A8, h_2e67a8)):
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
    L("=== call done ret=%d ===" % len(buf))
    sigs = parse_header_buffer(buf)
    for k, v in sorted(sigs.items()):
        L("OUT %s: %s" % (k, v[:64]))
except Exception as e:
    import traceback
    L("CALL FAILED: %r" % e)
    L(traceback.format_exc())

json.dump({hex(k): v for k, v in m1_objs.items()},
          open(os.path.join(OUT, "method_objs.json"), "w"), indent=1)
L("=== END objs=%d ===" % len(m1_objs))
LOG.close()
print("vmrun dump done")
