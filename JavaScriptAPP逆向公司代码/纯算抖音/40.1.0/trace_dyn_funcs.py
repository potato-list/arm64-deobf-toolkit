# -*- coding: utf-8 -*-
"""收集一次完整 generate 调用中实际执行的所有函数 (动态函数集)。

方法: UC_HOOK_BLOCK 记录 .text (0x0-0x3C0000) 所有基本块入口,
运行完后用 disasm_lib 的函数边界把块映射回函数。
输出: dyn_funcs.json {func_addr: [executed_block_addrs...]}
      dyn_blocks.json [all executed block addrs]
运行: 后台 CIM 启动, python -u trace_dyn_funcs.py
"""
import os, sys, time, struct, faulthandler, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
faulthandler.enable()
from unicorn import UC_HOOK_BLOCK
from xperseus_emu import MetasecEmu, parse_header_buffer

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = os.path.dirname(os.path.abspath(__file__))
TEXT_LO, TEXT_HI = 0x0, 0x3C0000

T0 = time.time()


def L(msg):
    print("[%7.1fs] %s" % (time.time() - T0, msg), flush=True)


L("=== init emu ===")
emu = MetasecEmu(SO, verbose=False)
uc = emu.uc
L("=== init done ===")

blocks = set()


def hook_blk(uc_, address, size, ud):
    if TEXT_LO <= address < TEXT_HI:
        blocks.add(address)


uc.hook_add(UC_HOOK_BLOCK, hook_blk, begin=TEXT_LO, end=TEXT_HI - 1)
L("=== block hook installed ===")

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

L("=== calling sub_2E01B8 ===")
try:
    buf = emu.call_http_callback(url, cronet)
    L("=== call done, ret=%d bytes ===" % len(buf))
    sigs = parse_header_buffer(buf)
    for k, v in sorted(sigs.items()):
        L("OUT %s: %s" % (k, v[:60] + ("..." if len(v) > 60 else "")))
except Exception as e:
    import traceback
    L("CALL FAILED: %r" % e)
    L(traceback.format_exc())

L("executed blocks: %d" % len(blocks))

# ---- 映射块 -> 函数 ----
sys.path.insert(0, HERE)
from disasm_lib import read_va, _is_prologue

L("building function table (linear scan of .text)...")
func_start = []  # sorted list of function starts
va = TEXT_LO
# 用 prologue 启发式线性扫描函数入口 (stp pre-index / pacibsp / sub sp)
import capstone
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_LITTLE_ENDIAN)
code = read_va(TEXT_LO, TEXT_HI - TEXT_LO)
L("text bytes: %d" % len(code))

# 函数入口识别: pacibsp 或 stp xN,xM,[sp,#-x]! (pre-index writeback)
prev_ret = False
off = 0
while off + 4 <= len(code):
    w = struct.unpack_from("<I", code, off)[0]
    is_start = False
    if w == 0xD503237F:  # pacibsp
        is_start = True
    elif (w >> 22) == 0b1010100101:  # stp pre-index #-imm!
        is_start = True
    elif prev_ret and (w >> 24) != 0xD5 and w != 0xD503201F:
        # ret/nop 后的第一条非系统指令也可能是入口 (无 pacibsp 的函数)
        is_start = False  # 太噪声, 只用强信号
    if is_start:
        func_start.append(TEXT_LO + off)
    prev_ret = (w & 0xFFFFFC1F) == 0xD65F03C0  # ret
    off += 4

func_start = sorted(set(func_start))
L("candidate function entries: %d" % len(func_start))

import bisect
fn_map = {}
for b in blocks:
    i = bisect.bisect_right(func_start, b) - 1
    if i >= 0:
        fn_map.setdefault(func_start[i], []).append(b)

L("distinct functions executed: %d" % len(fn_map))
with open(os.path.join(HERE, "dyn_blocks.json"), "w") as f:
    json.dump(sorted(blocks), f)
with open(os.path.join(HERE, "dyn_funcs.json"), "w") as f:
    json.dump({hex(k): [hex(x) for x in v] for k, v in sorted(fn_map.items())}, f, indent=1)
L("saved dyn_funcs.json / dyn_blocks.json")
L("=== END ===")
