# -*- coding: utf-8 -*-
"""定位主 VM 早停: 记录每条 (pc, op, dispatch 事件) 直到 halted。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
cf_live.install(vm)
vm.populate_method_tables()

trace = []
for op, fn in list(vm.handlers.items()):
    def mk(op, fn):
        def wrapper(insn):
            trace.append((vm.frame.pc, op))
            return fn(insn)
        return wrapper
    vm.handlers[op] = mk(op, fn)

vm.max_insns = 5000
vm.run()
print("halted=%s pc=%d insns=%d" % (vm.halted, vm.frame.pc, vm.insn_count))
print("trace len=%d" % len(trace))
print("--- 全部 pc 序列 ---")
print(" ".join("%d:0x%X" % (pc, op) for pc, op in trace))
print("--- native 日志 ---")
for e in vm.native_call_log:
    print(e)
