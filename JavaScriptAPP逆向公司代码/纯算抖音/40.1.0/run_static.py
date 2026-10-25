# -*- coding: utf-8 -*-
"""静态模式验证: live_dispatch=False, 全量使用重放表, 确认管道正确。"""
import os
import sys
import json
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=False)
print("=== STATIC 镜像加载 (%d regions) ===" % len(manifest["regions"]))

vm.max_insns = 5000000

try:
    vm.run()
    print("halted=%s pc=%d insns=%d" % (vm.halted, vm.frame.pc, vm.insn_count))
except Exception as e:
    print("!!! 异常: %r" % e)
    import traceback
    traceback.print_exc()

cnt = Counter()
for e in vm.native_call_log:
    tag = e[0]
    cnt[tag.split("/")[0]] += 1
print("native 日志: %s" % dict(cnt))

out = vm.collect_output()
print("--- output %d headers ---" % len(out))
for k, v in sorted(out.items()):
    print("OUT %s: %s" % (k, repr(v[:72])))

ref_path = os.path.join(img_dir, "ref_output.json")
if os.path.exists(ref_path):
    with open(ref_path, "r", encoding="utf-8") as f:
        ref = json.load(f)["output"]
    print("--- 对比 ---")
    for k in sorted(ref):
        got = out.get(k)
        if got == ref[k]:
            print("MATCH  %s" % k)
        elif got is None:
            print("MISS   %s" % k)
        elif got == ref[k][:len(got)] and len(got) < len(ref[k]):
            print("PARTIAL %s (%d/%d)" % (k, len(got), len(ref[k])))
        else:
            print("DIFF   %s" % k)
            print("  got=%s" % got[:72])
            print("  ref=%s" % ref[k][:72])
