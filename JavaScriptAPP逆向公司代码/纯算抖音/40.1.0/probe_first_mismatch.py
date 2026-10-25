# -*- coding: utf-8 -*-
"""跑到首个 MISMATCH 即停, 打印期望 vs 实际槽位详情。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
cf_live.install(vm)
pop = vm.populate_method_tables()
print("populate: %d" % pop)
vm.stop_on_mismatch = True
vm.max_insns = 2000000
try:
    vm.run()
except Exception as e:
    print("!!! %r" % e)

print("halted=%s pc=%d insns=%d mismatch=%d"
      % (vm.halted, vm.frame.pc, vm.insn_count, vm.mismatch_count))

# 打印 MISMATCH 详情 (前 5 条)
n = 0
for e in vm.native_call_log:
    if isinstance(e[0], str) and e[0].startswith("MISMATCH"):
        print("MISMATCH:", e)
        n += 1
        if n >= 5:
            break

# 最后 10 条 native 日志
print("--- 最后 10 条 ---")
for e in vm.native_call_log[-10:]:
    print("  ", e)
