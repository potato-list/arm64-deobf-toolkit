# -*- coding: utf-8 -*-
"""诊断: _m0_replay_lookup 对 pc=554, cf=0x2D25AC 是否走 cross-PC fallback。"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
print("frame_base (init) = 0x%X" % getattr(vm, "frame_base", 0))
print("_m0_replay entries = %d" % len(vm._m0_replay))
print("_m0_before entries = %d" % len(vm._m0_before))

# 加载 mem_image 模拟 live 模式
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=True)
print("after load_mem_image frame_base = 0x%X" % vm.frame_base)
print("_m0_replay entries (after load) = %d" % len(vm._m0_replay))

# 手动检查 0x2D25AC 的所有条目
target_cf = 0x2D25AC
hits = [(k, ch) for k, ch in vm._m0_replay.items() if k.endswith(":0x%X" % target_cf)]
print("\n0x2D25AC entries in _m0_replay: %d" % len(hits))
for k, ch in hits:
    print("  %s -> %s" % (k, ch))

# 测试 lookup
pc = 554
key, changes = vm._m0_replay_lookup(pc, target_cf)
print("\n_m0_replay_lookup(pc=%d, cf=0x%X):" % (pc, target_cf))
print("  key = %r" % key)
print("  changes = %r" % changes)

# 也测试 pc=662 的 0x2D2300
pc2 = 662
cf2 = 0x2D2300
key2, changes2 = vm._m0_replay_lookup(pc2, cf2)
print("\n_m0_replay_lookup(pc=%d, cf=0x%X):" % (pc2, cf2))
print("  key = %r" % key2)
print("  changes = %r" % changes2)
