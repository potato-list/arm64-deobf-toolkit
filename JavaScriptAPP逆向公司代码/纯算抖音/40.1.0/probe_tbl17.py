# -*- coding: utf-8 -*-
"""CF 0x2D20E0 探针 v4: 全量跟踪 table 区域 (0x48000E98..0x48000FA0) 写入,
找到 0x281D3C 首次写入 table[17] (0x48000F20) 的时刻。"""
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
_tbl_writes = []   # (pc, txt, addr, val)

TBL_LO = 0x48000E98
TBL_HI = 0x48000FA0


def _trace(pc, txt):
    if not _active[0]:
        return
    _tail.append((pc, txt))


it.trace_hook = _trace

_orig_exec = it._exec


def _exec_wrap(ins, pc):
    if _active[0]:
        # 在执行前快照 table 区域
        snap = {}
        for a in range(TBL_LO, TBL_HI, 8):
            try:
                snap[a] = int.from_bytes(fr.heap_read(a, 8), "little")
            except Exception:
                snap[a] = None
        r = _orig_exec(ins, pc)
        # 执行后 diff
        for a in range(TBL_LO, TBL_HI, 8):
            try:
                after = int.from_bytes(fr.heap_read(a, 8), "little")
            except Exception:
                after = None
            if snap[a] != after:
                idx = (a - TBL_LO) // 8
                _tbl_writes.append((pc, ins["txt"], a, idx, snap[a], after))
        return r
    return _orig_exec(ins, pc)


it._exec = _exec_wrap

_orig_run_cf = cf_live.CFRunner.run_cf


def run_cf(self, cf, tag=""):
    if cf == TARGET_CF:
        _active[0] = True
        _tail.clear()
        _tbl_writes.clear()
        try:
            r = _orig_run_cf(self, cf, tag)
        except Exception as e:
            r = None
            print("  [CF EXC] %r" % e)
        _active[0] = False
        print("[CF 0x%X %s] ret=%s insns=%d"
              % (cf, tag, r, self.interp._insn_count))
        # 找 table[17] = 0x281D3C 的首次写入
        print("--- table[17] (0x48000F20) 写入历史 ---")
        for i, (pc, txt, addr, idx, old, new) in enumerate(_tbl_writes):
            if idx == 17:
                print("  #%d: 0x%X: %-40s [%d] 0x%X -> 0x%X"
                      % (i, pc, txt, idx, old if old else 0, new))
        # 找所有写入 0x281D3C 的
        print("\n--- 所有写入 0x281D3C 的时刻 ---")
        for i, (pc, txt, addr, idx, old, new) in enumerate(_tbl_writes):
            if new == 0x281D3C:
                print("  #%d: 0x%X: %-40s [0x%X idx=%d] 0x%X -> 0x%X"
                      % (i, pc, txt, addr, idx, old if old else 0, new))
        # 打印前 50 条 table 写入
        print("\n--- 前 50 条 table 写入 ---")
        for i, (pc, txt, addr, idx, old, new) in enumerate(_tbl_writes[:50]):
            print("  #%d: 0x%X: %-40s [0x%X idx=%d] 0x%X -> 0x%X"
                  % (i, pc, txt, addr, idx, old if old else 0, new))
        os._exit(0)
    return _orig_run_cf(self, cf, tag)


cf_live.CFRunner.run_cf = run_cf

try:
    vm.run()
except Exception as e:
    import traceback
    traceback.print_exc()
