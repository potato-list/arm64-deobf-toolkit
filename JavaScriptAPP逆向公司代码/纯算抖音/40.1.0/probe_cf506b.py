# -*- coding: utf-8 -*-
"""CF 0x2D20E0 探针 v2: 定位 br x2 (x2=0x48000DF0) 的 x2 来源 + 0x48000EB8 写入者。
- 全量 120 条 trace (不再截半)
- x2 变化跟踪 (记录每次 x2 被写的 pc/新值)
- 写 0x48000EB8 的观察点
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp as _ai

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
_tail = deque(maxlen=4000)
_x2_log = deque(maxlen=4000)      # (pc, txt, new_x2)
_watch_writes = []                # writes to 0x48000EB8
_active = [False]


def _trace(pc, txt):
    if not _active[0]:
        return
    _tail.append((pc, txt))
    if txt.startswith(("mov x2,", "mov w2,", "ldr x2,", "ldr w2,", "add x2,",
                       "movk x2,", "orr x2,", "mul x2,", "lsl x2,")):
        try:
            _x2_log.append((pc, txt, it.regs[2]))
        except Exception:
            pass


it.trace_hook = _trace

# 写观察点: 拦 _FrameMem.write / heap_write 太深, 直接在 exec 前后 diff 0x48000EB8
_prev_val = [None]


def _check_descript():
    try:
        return int.from_bytes(fr.heap_read(0x48000EB8, 8), "little")
    except Exception:
        return None


_orig_exec = it._exec


def _exec_wrap(ins, pc):
    before = None
    if _active[0]:
        before = _check_descript()
    r = _orig_exec(ins, pc)
    if _active[0]:
        after = _check_descript()
        if before is not None and after is not None and before != after:
            _watch_writes.append((pc, ins["txt"], before, after))
    return r


it._exec = _exec_wrap

_orig_run_cf = cf_live.CFRunner.run_cf


def run_cf(self, cf, tag=""):
    if cf == TARGET_CF:
        _active[0] = True
        _tail.clear()
        _x2_log.clear()
        _watch_writes.clear()
        try:
            r = _orig_run_cf(self, cf, tag)
        except Exception as e:
            r = None
            print("  [CF EXC] %r" % e)
        _active[0] = False
        print("[CF 0x%X %s] ret=%s insns=%d"
              % (cf, tag, r, self.interp._insn_count))
        print("--- 0x48000EB8 写入 (最后 20) ---")
        for pc, txt, b, a in _watch_writes[-20:]:
            print("  0x%X: %-40s 0x%X -> 0x%X" % (pc, txt, b, a))
        print("--- x2 写入 (最后 25) ---")
        for pc, txt, v in _x2_log[-25:]:
            print("  0x%X: %-40s x2=0x%X" % (pc, txt, v))
        print("--- last 50 insns ---")
        for pc, txt in list(_tail)[-50:]:
            print("  0x%X: %s" % (pc, txt))
        os._exit(0)
    return _orig_run_cf(self, cf, tag)


cf_live.CFRunner.run_cf = run_cf

try:
    vm.run()
except Exception as e:
    import traceback
    traceback.print_exc()
