# -*- coding: utf-8 -*-
"""探针: 追踪 x19 (tpidr) 的变化。"""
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

LAST_X19 = [0x20000000]
COUNT = [0]

_orig_exec = it._exec
def traced_exec(ins, pc):
    result = _orig_exec(ins, pc)
    cur_x19 = it.regs[19]
    if cur_x19 != LAST_X19[0]:
        LAST_X19[0] = cur_x19
        COUNT[0] += 1
        if COUNT[0] <= 200:
            print("x19 CHANGE @0x%X %-40s  0x%X -> 0x%X  sp=0x%X cur_entry=0x%X" %
                  (pc, ins["txt"], LAST_X19[0], cur_x19, it.sp, it.cur_entry))
    return result

it._exec = traced_exec

vm.max_insns = 2000000
try:
    vm.run()
except (InterpError, arm_interp.UnknownFunction) as e:
    print("\n!!! %s" % e)
    print("final x19=0x%X" % it.regs[19])
except Exception as e:
    print("\ntop: %r" % e)
