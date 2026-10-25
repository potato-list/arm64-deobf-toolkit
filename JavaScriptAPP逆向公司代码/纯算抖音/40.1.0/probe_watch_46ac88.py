# -*- coding: utf-8 -*-
"""监视 0x46AC88 (engine+0x10) 全部写入路径 (heap_write/8/32/64)。
确定该字段是否由 CF 实算 / bytecode 写入, 还是由 image dump 时机导致缺失。"""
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
vm.max_insns = 2000000

WATCH_LO = 0x46AC78
WATCH_HI = 0x46ACF8
_writes = []
fr = vm.frame

_orig_hw = fr.heap_write
_orig_hw8 = fr.heap_write8
_orig_hw32 = fr.heap_write32
_orig_hw64 = fr.heap_write64


def _hit(addr, n, data):
    _writes.append((addr, n, data, vm.frame.pc,
                    getattr(runner.interp, "cur_entry", 0)))


def _hw_wrap(addr, data):
    if WATCH_LO <= addr < WATCH_HI:
        _hit(addr, len(data), bytes(data)[:8])
    return _orig_hw(addr, data)


def _hw8_wrap(addr, val):
    if WATCH_LO <= addr < WATCH_HI:
        _hit(addr, 1, bytes([val & 0xFF]))
    return _orig_hw8(addr, val)


def _hw32_wrap(addr, val):
    if WATCH_LO <= addr < WATCH_HI:
        _hit(addr, 4, (val & 0xFFFFFFFF).to_bytes(4, "little"))
    return _orig_hw32(addr, val)


def _hw64_wrap(addr, val):
    if WATCH_LO <= addr < WATCH_HI:
        _hit(addr, 8, (val & 0xFFFFFFFFFFFFFFFF).to_bytes(8, "little"))
    return _orig_hw64(addr, val)


fr.heap_write = _hw_wrap
fr.heap_write8 = _hw8_wrap
fr.heap_write32 = _hw32_wrap
fr.heap_write64 = _hw64_wrap

try:
    vm.run()
except Exception as e:
    print("!!! run exc: %r" % e)
    import traceback
    traceback.print_exc()

print("=== halted=%s pc=%d insns=%d ===" % (vm.halted, vm.frame.pc, vm.insn_count))
print("=== writes to [0x%X..0x%X) (%d) ===" % (WATCH_LO, WATCH_HI, len(_writes)))
for w in _writes[:50]:
    print("  addr=0x%X len=%d data=%s bcpc=%d cf=0x%X"
          % (w[0], w[1], w[2].hex(), w[3], w[4]))
print("=== engine area final ===")
for off in range(0, 0x80, 8):
    v = int.from_bytes(vm.frame.heap_read(0x46AC78 + off, 8), "little")
    if v:
        print("  +0x%02X = 0x%X" % (off, v))
