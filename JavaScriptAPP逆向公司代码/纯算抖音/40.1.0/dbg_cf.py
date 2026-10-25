# -*- coding: utf-8 -*-
"""调试单个 CF: trace 最近指令 + dispatch 记录。"""
import os
import sys
import json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
from arm_interp import InterpError, UnknownFunction

CF = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x2D1D5C

vm = XPerseusVM(HERE)
manifest = vm.load_mem_image(os.path.join(HERE, "main_entry"),
                             live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

trail = []


def hook(pc, txt):
    trail.append((pc, txt))


it.trace_hook = hook

# 记录 dispatch 序列 (必须替换 interp.dispatch 本体, 而非 runner._dispatch)
disp_log = []
_orig_disp = it.dispatch


def disp(tgt, interp, is_tail):
    disp_log.append((tgt, is_tail))
    return _orig_disp(tgt, interp, is_tail)


it.dispatch = disp

try:
    ret = runner.run_cf(CF, "dbg")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)

print("--- dispatch targets (last 30) ---")
for t, tail in disp_log[-30:]:
    name = runner.shim_names.get(t)
    print("  0x%X %s %s" % (t, name or "", "TAIL" if tail else ""))
print("--- sp/scratch after ---")
print("  sp=0x%X scratch[0xF80..0x1000]=%s" % (
    it.sp, it.mem.read(0x48000F80, 0x80).hex()))
print("--- last 40 insns ---")
for pc, txt in trail[-40:]:
    print("  0x%X %s" % (pc, txt))
