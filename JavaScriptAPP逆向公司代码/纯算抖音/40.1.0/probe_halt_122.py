# -*- coding: utf-8 -*-
"""定位 run_live 早停 (halted pc=0 insns=122) 的根因: 跟踪最后 N 条字节码
+ native 调用, 看 VM 在哪条 handler/哪次 native 后停。"""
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

_tail = deque(maxlen=60)
_orig_h = vm._h22 if hasattr(vm, "_h22") else None


def _trace_pc(insn):
    pc = vm.frame.pc
    op = insn.opcode
    _tail.append((pc, op, len(vm.native_call_log)))


# 包装 step: 拦截每条字节码执行
_orig_run = vm.run


def run_wrapped():
    # 在 run 循环外手动单步以便记录; 直接复用 run 但插入 trace
    bc = vm.bc
    n = len(bc) // 48
    from xperseus_pure import Insn
    vm.halted = False
    vm.insn_count = 0
    while not vm.halted:
        if vm.frame.pc < 0 or vm.frame.pc >= n:
            print("[HALT] pc out of range pc=%d" % vm.frame.pc)
            break
        if vm.insn_count >= vm.max_insns:
            print("[HALT] max_insns")
            break
        vm.insn_count += 1
        off = vm.frame.pc * 48
        insn = Insn(bc, off)
        pc = vm.frame.pc
        op = insn.opcode
        n_before = len(vm.native_call_log)
        _tail.append((pc, op, n_before, "pre"))
        h = vm.handlers.get(op)
        if h is None:
            print("[HALT] 未实现 opcode 0x%X pc=%d" % (op, pc))
            break
        try:
            h(insn)
        except Exception as e:
            print("[HALT] handler exc op=0x%X pc=%d: %r" % (op, pc, e))
            import traceback
            traceback.print_exc()
            break
        _tail.append((vm.frame.pc, op, n_before, "post->pc=%d" % vm.frame.pc))
    print("=== STOP insns=%d pc=%d halted=%s ===" % (vm.insn_count, vm.frame.pc, vm.halted))
    print("last %d steps:" % len(_tail))
    for e in _tail:
        print("  " + repr(e))


vm.run = run_wrapped
# 复用 run_live 的结束逻辑
try:
    vm.run()
except Exception as e:
    print("!!! run exc: %r" % e)
    import traceback
    traceback.print_exc()

print("CF calls=%d" % runner.calls)
print("native_log=%s" % dict((k, sum(1 for e in vm.native_call_log if e[0].startswith(k)))
                            for k in set(e[0].split("/")[0] for e in vm.native_call_log)))
