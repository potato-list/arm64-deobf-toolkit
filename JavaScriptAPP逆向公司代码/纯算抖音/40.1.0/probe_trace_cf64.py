# -*- coding: utf-8 -*-
"""跟踪 pc=64 CF (0x2D1D5C -> sub_2C8AE8 -> sub_3A6B94) 的 ARM 执行,
找写入 0x46AC88 的代码路径 (或定位为何没写)。"""
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
runner = cf_live.install(vm)
vm.populate_method_tables()
vm.max_insns = 2000000

it = runner.interp
TRACE_CF = 0x2D1D5C   # pc=64 的 CF
_done = [False]
_tail = deque(maxlen=4000)
_func_depth = [0]
_bl_log = []
_writes_to_watch = []


def _trace(pc, txt):
    _tail.append((pc, txt))
    # 记录 bl/blr 目标 (函数调用链)
    if txt.startswith("bl ") or txt.startswith("blr "):
        _bl_log.append((pc, txt, _func_depth[0]))


it.trace_hook = _trace

# 包装 heap_write 系列以抓 0x46AC78 区写入 (含写后归零)
fr = vm.frame
_orig_hw = fr.heap_write
_orig_hw32 = fr.heap_write32
_orig_hw64 = fr.heap_write64


def _hw(addr, data):
    if 0x46AC70 <= addr < 0x46AD00:
        _writes_to_watch.append(("hw", addr, bytes(data)[:8], it.cur_entry, list(_tail)[-3:]))
    return _orig_hw(addr, data)


def _hw32(addr, val):
    if 0x46AC70 <= addr < 0x46AD00:
        _writes_to_watch.append(("hw32", addr, (val & 0xFFFFFFFF).to_bytes(4, "little"), it.cur_entry, list(_tail)[-3:]))
    return _orig_hw32(addr, val)


def _hw64(addr, val):
    if 0x46AC70 <= addr < 0x46AD00:
        _writes_to_watch.append(("hw64", addr, (val & 0xFFFFFFFFFFFFFFFF).to_bytes(8, "little"), it.cur_entry, list(_tail)[-3:]))
    return _orig_hw64(addr, val)


fr.heap_write = _hw
fr.heap_write32 = _hw32
fr.heap_write64 = _hw64

_orig_run_cf = cf_live.CFRunner.run_cf


def run_cf(self, cf, tag=""):
    if cf == TRACE_CF and not _done[0]:
        _done[0] = True
        _tail.clear()
        _bl_log.clear()
        try:
            r = _orig_run_cf(self, cf, tag)
        except Exception as e:
            r = None
            print("  [CF EXC] %r" % e)
        print("[CF 0x%X %s] ret=%s insns=%d" % (cf, tag, r, it._insn_count))
        print("  bl/blr 调用链 (%d):" % len(_bl_log))
        for pc, txt, d in _bl_log[:60]:
            print("    0x%X: %s  depth=%d" % (pc, txt, d))
        print("  写 0x46AC78 区 (%d):" % len(_writes_to_watch))
        for w in _writes_to_watch[:20]:
            print("    %s addr=0x%X data=%s cf=0x%X tail=%s"
                  % (w[0], w[1], w[2].hex(), w[3], [(t[0], t[1]) for t in w[4]]))
        # 末尾指令
        print("  末尾 30 条:")
        for pc, txt in list(_tail)[-30:]:
            print("    0x%X: %s" % (pc, txt))
        os._exit(0)
    return _orig_run_cf(self, cf, tag)


cf_live.CFRunner.run_cf = run_cf

try:
    vm.run()
except Exception as e:
    import traceback
    traceback.print_exc()
