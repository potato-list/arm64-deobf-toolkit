# -*- coding: utf-8 -*-
"""探针: 修复 before-check 存档伪影后, stop_on_mismatch 定位首个真实分歧。"""
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=True)
print("=== LIVE 镜像加载 (%d regions) frame=0x%X ===" % (len(manifest["regions"]), vm.frame_base))

runner = cf_live.install(vm)
vm.populate_method_tables()
vm.max_insns = 2000000
vm.stop_on_mismatch = True

try:
    vm.run()
    print("halted=%s pc=%d insns=%d" % (vm.halted, vm.frame.pc, vm.insn_count))
except Exception as e:
    print("!!! 异常: %r" % e)
    traceback.print_exc()

print("CF 调用: %d" % runner.calls)
print("\n=== MISMATCH / native 日志 (最后 25) ===")
for e in vm.native_call_log[-25:]:
    print("  %r" % (e,))
