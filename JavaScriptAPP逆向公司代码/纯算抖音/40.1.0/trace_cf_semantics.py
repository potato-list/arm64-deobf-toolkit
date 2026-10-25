# -*- coding: utf-8 -*-
"""trace CF 语义: 每个 M0 CF 的 (输入slots -> 输出slots) + M1 方法对象/内层bc 全量 dump。

hook 点:
  0x358E3C  358E14 内, STR X11,[X10,#0x6070] 之后 —— PC 已入 slot f0, CF 未执行 (输入快照)
  0x2E66B4  2E6694 出口, CF 已执行, PC 未恢复 (输出快照)
  0x2E66D0  M1 入口 —— dump 方法对象 v3 (0x60B) + 内层 bc 前 64B + bc 全量到文件
输出: cf_semantics.log + m1_bc_<addr>.bin
"""
import os, sys, time, struct, faulthandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
faulthandler.enable()
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X19
from xperseus_emu import MetasecEmu, parse_header_buffer

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = open(os.path.join(HERE, "cf_semantics.log"), "w", encoding="utf-8")
T0 = time.time()


def L(msg):
    LOG.write("[%7.1fs] %s\n" % (time.time() - T0, msg))


def rd(uc_, a, n):
    return bytes(uc_.mem_read(a, n))


def dump_state(uc_, frame):
    """frame 头部 u8x16 + pc + 全部 64 slots 的非零项"""
    head = rd(uc_, frame, 16)
    pc = struct.unpack("<I", rd(uc_, frame + 0xC, 4))[0]
    slots = struct.unpack("<64Q", rd(uc_, frame + 0x6070, 512))
    nz = ["%d:%x" % (i, v) for i, v in enumerate(slots) if v]
    return head.hex(), pc, nz


def h_358e3c(uc_, address, size, ud):
    x1 = uc_.reg_read(UC_ARM64_REG_X1)
    st = dump_state(uc_, x1)
    L("IN  frame=0x%X head=%s pc=%d slots=[%s]" % (x1, st[0], st[1], " ".join(st[2])))


def h_2e66b4(uc_, address, size, ud):
    x19 = uc_.reg_read(UC_ARM64_REG_X19)
    st = dump_state(uc_, x19)
    L("OUT frame=0x%X head=%s pc=%d slots=[%s]" % (x19, st[0], st[1], " ".join(st[2])))


m1_dumped = set()


def h_2e66d0(uc_, address, size, ud):
    x0 = uc_.reg_read(UC_ARM64_REG_X0)
    try:
        v3 = rd(uc_, x0 + 8, 8)
        v3 = struct.unpack("<Q", v3)[0]
        frame = struct.unpack("<Q", rd(uc_, uc_.reg_read(UC_ARM64_REG_X0), 8))[0]
        if v3 and v3 not in m1_dumped:
            m1_dumped.add(v3)
            obj = rd(uc_, v3, 0x60)
            ibc = struct.unpack("<Q", obj[8:16])[0]
            L("M1 v3=0x%X frame=0x%X obj=%s" % (v3, frame, obj.hex()))
            if ibc:
                # bc 数量: holder 布局 *(holder)=bc_ptr, *(holder+8)=insn_count?
                holder_meta = rd(uc_, v3 + 8, 32).hex()
                L("M1 v3=0x%X holder=%s" % (v3, holder_meta))
                blob = rd(uc_, ibc, 96 * 48)
                with open(os.path.join(HERE, "m1_bc_%X.bin" % v3), "wb") as f:
                    f.write(blob)
                L("M1 v3=0x%X ibc=0x%X dumped 96 insns head=%s"
                  % (v3, ibc, rd(uc_, ibc, 48).hex()))
    except Exception as e:
        L("M1 err %r" % e)


L("=== init ===")
emu = MetasecEmu(SO, verbose=False)
uc = emu.uc
for addr, cb in ((0x358E3C, h_358e3c), (0x2E66B4, h_2e66b4), (0x2E66D0, h_2e66d0)):
    uc.hook_add(UC_HOOK_CODE, cb, begin=addr, end=addr)
L("=== hooks ok, call 2E01B8 ===")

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
    L("=== done ret=%d ===" % len(buf))
    sigs = parse_header_buffer(buf)
    for k, v in sorted(sigs.items()):
        L("OUT %s: %s" % (k, v[:64]))
except Exception as e:
    import traceback
    L("CALL FAILED: %r" % e)
    L(traceback.format_exc())
L("=== END (M1 v3 dumped: %d) ===" % len(m1_dumped))
LOG.close()
print("cf_semantics written")
