# -*- coding: utf-8 -*-
"""CF 0x2D20E0 探针 v6: 在 0x187A10 (写 tbl[21]) 和 0x188DDC (写 tbl[2]) 抓 x17/x15 来源,
以及之前的计算链, 定位 +4 偏差的根因。"""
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

fr = vm.frame
TARGET_CF = 0x2D20E0
it = runner.interp

from collections import deque
_tail = deque(maxlen=20000)
_active = [False]
_hits = []


def _trace(pc, txt):
    if not _active[0]:
        return
    _tail.append((pc, txt))
    if pc in (0x187A10, 0x188DDC):
        _hits.append({
            "pc": pc, "txt": txt,
            "x0": it.regs[0], "x14": it.regs[14], "x15": it.regs[15],
            "x16": it.regs[16], "x17": it.regs[17],
        })


it.trace_hook = _trace

_orig_run_cf = cf_live.CFRunner.run_cf


def run_cf(self, cf, tag=""):
    if cf == TARGET_CF:
        _active[0] = True
        _tail.clear()
        _hits.clear()
        try:
            r = _orig_run_cf(self, cf, tag)
        except Exception as e:
            r = None
            print("  [CF EXC] %r" % e)
        _active[0] = False
        print("[CF 0x%X %s] insns=%d" % (cf, tag, self.interp._insn_count))
        print("--- 写入点 ---")
        for h in _hits:
            if h["pc"] == 0x187A10:
                idx = h["x14"] * 8
                print("  0x187A10: x17=0x%X -> tbl[x14=%d] (addr +0x%X)"
                      % (h["x17"], h["x14"], idx))
            elif h["pc"] == 0x188DDC:
                idx = h["x0"] * 8
                print("  0x188DDC: x15=0x%X -> tbl[x0=%d] (addr +0x%X)"
                      % (h["x15"], h["x0"], idx))
        # 找 0x187A10 前的 40 条指令
        tail_list = list(_tail)
        for target in (0x187A10, 0x188DDC):
            for i, (pc, txt) in enumerate(tail_list):
                if pc == target:
                    print("\n--- 0x%X 前 40 条 ---" % target)
                    for j in range(max(0, i - 40), i + 1):
                        print("  0x%X: %s" % tail_list[j])
                    break
        os._exit(0)
    return _orig_run_cf(self, cf, tag)


cf_live.CFRunner.run_cf = run_cf

try:
    vm.run()
except Exception as e:
    import traceback
    traceback.print_exc()
