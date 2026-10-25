# -*- coding: utf-8 -*-
"""CF 0x2D20E0 探针 v9: 精确定位 v1 被篡改的指令。
在每条指令前后都读 vregs[1], 抓到第一次不一致。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
runner = cf_live.install(vm)
vm.populate_method_tables()
vm.stop_on_mismatch = True
vm.max_insns = 2000000

TARGET_CF = 0x2D20E0
it = runner.interp

_active = [False]
_changes = []


def _v1():
    v = it.vregs[1]
    return (
        v & 0xFFFFFFFF,
        (v >> 32) & 0xFFFFFFFF,
        (v >> 64) & 0xFFFFFFFF,
        (v >> 96) & 0xFFFFFFFF,
    )


_orig_exec = it._exec


def _exec_wrap(ins, pc):
    if not _active[0]:
        return _orig_exec(ins, pc)
    before = _v1()
    r = _orig_exec(ins, pc)
    after = _v1()
    if before != after:
        _changes.append((pc, ins["txt"], before, after))
    return r


it._exec = _exec_wrap

_orig_run_cf = cf_live.CFRunner.run_cf


def run_cf(self, cf, tag=""):
    if cf == TARGET_CF:
        _active[0] = True
        try:
            r = _orig_run_cf(self, cf, tag)
        except Exception as e:
            r = None
            print("  [CF EXC] %r" % e)
        _active[0] = False
        print("--- ALL v1 changes (%d) ---" % len(_changes))
        for pc, txt, b, a in _changes:
            print("  0x%X: %-45s [%08X,%08X,%08X,%08X] -> [%08X,%08X,%08X,%08X]"
                  % (pc, txt, b[0], b[1], b[2], b[3], a[0], a[1], a[2], a[3]))
        os._exit(0)
    return _orig_run_cf(self, cf, tag)


cf_live.CFRunner.run_cf = run_cf

try:
    vm.run()
except Exception as e:
    import traceback
    traceback.print_exc()
