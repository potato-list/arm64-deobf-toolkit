# -*- coding: utf-8 -*-
"""跟踪主 VM 字节码 pc=210 起的每条指令, 定位分支到 pc=500 (而非 pc=220) 的分歧点。
记录 pc/op/关键槽读, 直到 pc 越过 220 或到达 500。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
runner = cf_live.install(vm)
vm.populate_method_tables()
vm.max_insns = 2000000

# 标记: 在 pc=209 派发后开始记录, 到 pc=500 或 pc>220 停止
_state = {"start": False, "done": False}
_log = []
_prev = {"pc": -1}

_orig_run = vm.run


def run_wrapped():
    bc = vm.bc
    n = len(bc) // 48
    vm.halted = False
    vm.insn_count = 0
    while not vm.halted:
        if vm.frame.pc < 0 or vm.frame.pc >= n:
            break
        if vm.insn_count >= vm.max_insns:
            break
        vm.insn_count += 1
        off = vm.frame.pc * 48
        insn = Insn(bc, off)
        pc = vm.frame.pc
        op = insn.opcode
        # 在 pc>=210 (pc=209 派发后) 开始记录, 到 pc=220/500 或派发时停止
        if pc >= 210 and pc <= 510:
            _state["start"] = True
        if _state["start"] and not _state["done"]:
            # 记录关键槽 (3,5,8,9) 与 main32[hibyte] 用于分支判定
            s3 = vm.frame.r_sec64(3)
            s5 = vm.frame.r_sec64(5)
            s8 = vm.frame.r_sec64(8)
            s9 = vm.frame.r_sec64(9)
            _log.append((pc, op, hex(s3), hex(s5), hex(s8), hex(s9)))
        h = vm.handlers.get(op)
        if h is None:
            print("[HALT] 未实现 op 0x%X pc=%d" % (op, pc))
            break
        try:
            h(insn)
        except Exception as e:
            print("[HALT] exc op=0x%X pc=%d: %r" % (op, pc, e))
            break
    print("=== STOP insns=%d pc=%d halted=%s ===" % (vm.insn_count, vm.frame.pc, vm.halted))
    print("=== bc log (%d) ===" % len(_log))
    for e in _log:
        print("  " + repr(e))


vm.run = run_wrapped

# 包装派发: 在记录期间发生 native 派发时, 记录并停止
_orig_nd = vm._native_dispatch


def _nd_wrap(field16, a3, tag, check_snap=None):
    if _state["start"] and not _state["done"]:
        _log.append(("DISPATCH", vm.frame.pc, tag, field16, a3))
        _state["done"] = True
    return _orig_nd(field16, a3, tag, check_snap=check_snap)


vm._native_dispatch = _nd_wrap

_orig_prim = vm._prim_native_call


def _prim_wrap(op, insn):
    if _state["start"] and not _state["done"]:
        _log.append(("PRIM_DISPATCH", vm.frame.pc, "ptr_native", None, None))
        _state["done"] = True
    return _orig_prim(op, insn)


vm._prim_native_call = _prim_wrap

try:
    vm.run()
except Exception as e:
    print("!!! run exc: %r" % e)
    import traceback
    traceback.print_exc()
