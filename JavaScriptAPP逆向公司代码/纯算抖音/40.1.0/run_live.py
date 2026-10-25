# -*- coding: utf-8 -*-
"""live 全链路: 内存镜像 + CF 实算 (ARM64 解释器) 端到端运行。

对照 ref_output.json 验证。运行: python -u run_live.py
"""
import os
import sys
import json
import traceback
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live

LOG = open(os.path.join(HERE, "run_live.log"), "w", encoding="utf-8")


def L(msg):
    try:
        LOG.write(msg + "\n")
        print(msg)
    except UnicodeEncodeError:
        LOG.write(msg + "\n")
        print(msg.encode("ascii", "replace").decode())


vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=True)
L("=== LIVE 镜像加载 (%d regions) frame=0x%X bc=0x%X ==="
  % (len(manifest["regions"]), vm.frame_base, int(manifest["bc_base"], 0)))

runner = cf_live.install(vm)
L("CFRunner 就绪 (shims=%d)" % len(runner.shim_names))

# 填充方法表 (镜像 dump 时为空, 用静态导出补全)
pop = vm.populate_method_tables()
L("方法表填充: %d 条" % pop)
L("M1 objs 加载: %d 条" % len(vm._m1_objs))

vm.max_insns = 2000000
import sys
try:
    vm.run()
    L("halted=%s pc=%d insns=%d" % (vm.halted, vm.frame.pc, vm.insn_count))
except Exception as e:
    L("!!! 异常: %r" % e)
    L(traceback.format_exc())

L("CF 调用次数: %d" % runner.calls)
if runner.missing_shims:
    L("缺失 shims: %s" % runner.missing_shims)
if runner.fmt_log:
    L("printf 格式串: %s" % runner.fmt_log[:10])

cnt = Counter()
for e in vm.native_call_log:
    tag = e[0]
    cnt[tag.split("/")[0]] += 1
L("native 日志: %s" % dict(cnt))

out = vm.collect_output()
L("--- output %d headers ---" % len(out))
for k, v in sorted(out.items()):
    L("OUT %s: %s" % (k, repr(v[:72])))

# 与 ref 对比
ref_path = os.path.join(img_dir, "ref_output.json")
if os.path.exists(ref_path):
    with open(ref_path, "r", encoding="utf-8") as f:
        ref = json.load(f)["output"]
    L("--- 对比 ---")
    for k in sorted(ref):
        got = out.get(k)
        if got == ref[k]:
            L("MATCH  %s" % k)
        elif got is None:
            L("MISS   %s" % k)
        elif got == ref[k][:len(got)] and len(got) < len(ref[k]):
            L("PARTIAL %s (%d/%d)" % (k, len(got), len(ref[k])))
        else:
            L("DIFF   %s\n  got=%s\n  ref=%s" % (k, got[:72], ref[k][:72]))
LOG.close()
