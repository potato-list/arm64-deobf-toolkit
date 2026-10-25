# -*- coding: utf-8 -*-
"""探针: 检查 0x1878EC (and w0, w2, #0x8000) 和 0x1878F0 的实际执行。"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

# 也检查缓存的指令
def check_cache():
    for entry, f in it.cache.funcs.items():
        for ins in f["insns"]:
            if ins["addr"] in (0x1878EC, 0x1878F0, 0x1878F4):
                print("CACHE 0x%X: txt=%r m=%r ops=%r" %
                      (ins["addr"], ins["txt"], ins["m"], ins["ops"]))

check_cache()

# 触发一次执行来填充缓存
SEEN = [0]

_orig_exec = it._exec
def traced_exec(ins, pc):
    if pc in (0x1878E0, 0x1878E4, 0x1878E8, 0x1878EC, 0x1878F0, 0x1878F4, 0x1878F8, 0x18790C, 0x187910):
        SEEN[0] += 1
        print("\n=== BEFORE 0x%X: %s ===" % (pc, ins["txt"]))
        print("  ins: m=%r ops=%r" % (ins["m"], ins["ops"]))
        print("  x0=%X x1=%X x2=%X x13=%X x14=%X x15=%X x16=%X x17=%X" %
              (it.regs[0], it.regs[1], it.regs[2], it.regs[13],
               it.regs[14], it.regs[15], it.regs[16], it.regs[17]))
        result = _orig_exec(ins, pc)
        print("  AFTER: x0=%X x1=%X x2=%X x15=%X x17=%X" %
              (it.regs[0], it.regs[1], it.regs[2], it.regs[15], it.regs[17]))
        return result
    return _orig_exec(ins, pc)

it._exec = traced_exec

vm.max_insns = 2000000
try:
    vm.run()
except (InterpError, arm_interp.UnknownFunction) as e:
    print("\n!!! %s" % e)
except Exception as e:
    print("\ntop: %r" % e)
