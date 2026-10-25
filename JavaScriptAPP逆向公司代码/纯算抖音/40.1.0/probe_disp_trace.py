# -*- coding: utf-8 -*-
"""跟踪每次 native dispatch 的 pc / replay 命中 / 槽位变更, 定位主 VM 早停根因。
对照参考 trace (bc=0x30061EE0 dispatch @ pc=64,77,80,107,209,220,...,311)。"""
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

# 包装 _try_full_replay 与 _native_dispatch_live 记录每次派发
_log = []
_orig_try = vm._try_full_replay


def _try_wrap(tag="", slot_snap=None, slot_lo=0, slot_hi=0, check_snap=None):
    pc = vm.frame.pc
    bc = getattr(vm, "vm_bc", 0)
    hit = _orig_try(tag, slot_snap=slot_snap, slot_lo=slot_lo,
                    slot_hi=slot_hi, check_snap=check_snap)
    key = "0x%X:%d" % (bc, pc)
    ch = vm._full_replay.get(key)
    _log.append((pc, tag, hit, key, len(ch) if ch else 0))
    return hit


vm._try_full_replay = _try_wrap

# 也记录 _native_dispatch 入口 (op22/op1)
_orig_nd = vm._native_dispatch


def _nd_wrap(field16, a3, tag, check_snap=None):
    _log.append(("BL", vm.frame.pc, tag, field16, a3))
    return _orig_nd(field16, a3, tag, check_snap=check_snap)


vm._native_dispatch = _nd_wrap

# 记录 _prim_native_call (ptr_native)
_orig_prim = vm._prim_native_call


def _prim_wrap(op, insn):
    _log.append(("BL", vm.frame.pc, "ptr_native_" + str(op), None, None))
    return _orig_prim(op, insn)


vm._prim_native_call = _prim_wrap

try:
    vm.run()
except Exception as e:
    print("!!! run exc: %r" % e)
    import traceback
    traceback.print_exc()

print("=== halted=%s pc=%d insns=%d ===" % (vm.halted, vm.frame.pc, vm.insn_count))
print("=== dispatch log (%d) ===" % len(_log))
for e in _log:
    if e[0] == "BL":
        print("  BL pc=%d %s field16=%s a3=%s" % (e[1], e[2], hex(e[3]) if e[3] else "-", e[4]))
    else:
        print("  pc=%d %s replay=%s key=%s changes=%d" % e)
