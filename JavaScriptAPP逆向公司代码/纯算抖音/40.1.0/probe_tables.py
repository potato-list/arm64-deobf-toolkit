# -*- coding: utf-8 -*-
"""验证: 检查 VM 的重放表是否正确加载。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
print("base_dir: %s" % vm.base_dir)
print("_full_replay entries: %d" % len(vm._full_replay))
print("_full_before entries: %d" % len(getattr(vm, "_full_before", {})))
print("_m0_replay entries: %d" % len(getattr(vm, "_m0_replay", {})))
print("_m0_before entries: %d" % len(getattr(vm, "_m0_before", {})))
print("_dispatch_table entries: %d" % len(vm._dispatch_table))

# 看前几个 full_replay 条目
print("\n=== full_replay 前 3 条 ===")
for i, (k, v) in enumerate(vm._full_replay.items()):
    if i >= 3:
        break
    print("  %s -> %s" % (k, dict(list(v.items())[:3])))

# 看 frame_base 是否匹配
print("\n=== 检查 frame_base 匹配 ===")
# full_replay 的 key 格式是 "frame_base:pc"
# 看 full_replay 里有哪些 frame_base
fbs = set()
for k in vm._full_replay:
    parts = k.split(":")
    if len(parts) >= 2:
        fbs.add(parts[0])
print("full_replay 中的 frame_base: %s" % list(fbs)[:5])

# 加载镜像看 frame_base
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=False)
print("VM frame_base: 0x%X" % vm.frame_base)
print("manifest frame_x1: %s" % manifest.get("frame_x1", "?"))

# 检查 frame_base 是否在 full_replay 的 frame_base 列表中
fb_str = "0x%X" % vm.frame_base
print("frame_base 在 full_replay 中? %s" % (fb_str in fbs))
