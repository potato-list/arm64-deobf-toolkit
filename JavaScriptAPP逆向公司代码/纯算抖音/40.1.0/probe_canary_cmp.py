# -*- coding: utf-8 -*-
"""探针: 追踪 0x281C24 cmp x8, x9 的 canary 比较, 看为什么不匹配。"""
import os
import sys
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

CMP_PC = 0x281C24
BNE_PC = 0x281C28
_seen = [0]

_orig = it.trace_hook

def hook(pc, txt):
    if pc == CMP_PC and _seen[0] < 3:
        _seen[0] += 1
        x8 = it.regs[8]
        x9 = it.regs[9]
        x19 = it.regs[19]
        x29 = it.regs[29]
        print("\n=== canary cmp @0x%X (第 %d 次) ===" % (pc, _seen[0]))
        print("  x8 (TLS canary)    = 0x%016X" % x8)
        print("  x9 (saved canary)  = 0x%016X" % x9)
        print("  x19 (tpidr?)       = 0x%016X" % x19)
        print("  x29 (fp)           = 0x%016X" % x29)
        print("  match? %s" % ("YES" if x8 == x9 else "NO"))
        if x19 != 0x20000000:
            print("  !!! x19 不是 tpidr(0x20000000) — x19 被篡改了!")
        # 读 TLS canary 真值
        try:
            tls_canary = struct.unpack("<Q", it.mem.read(0x20000028, 8))[0]
            print("  TLS[0x20000028]    = 0x%016X" % tls_canary)
        except Exception as e:
            print("  TLS read err: %s" % e)
        # 读 x19+0x28 的值
        if x19:
            try:
                v19 = struct.unpack("<Q", it.mem.read(x19 + 0x28, 8))[0]
                print("  [x19+0x28]         = 0x%016X" % v19)
            except Exception as e:
                print("  [x19+0x28] read err: %s" % e)
        # 读 fp-8 的值
        try:
            vfp = struct.unpack("<Q", it.mem.read(x29 - 8, 8))[0]
            print("  [fp-8]             = 0x%016X" % vfp)
        except Exception as e:
            print("  [fp-8] read err: %s" % e)
    if _orig:
        _orig(pc, txt)

it.trace_hook = hook

# 运行 (提高 insn 上限避免被 limit 截断前看不到 cmp)
it.max_insns = 30_000_000
try:
    runner.run_cf(0x2D1E18, "op22/canary")
    print("\nOK: 完成")
except InterpError as e:
    print("\n!!! %s" % e)
