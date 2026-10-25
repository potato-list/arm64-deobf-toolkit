# -*- coding: utf-8 -*-
"""sanity: bc 键控 replay 表加载 + vm_bc 设置 + 主/链式键内容对比。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
print("vm_bc=0x%X frame_base=0x%X live=%s" % (vm.vm_bc, vm.frame_base, vm.live_dispatch))
print("full_replay entries=%d" % len(vm._full_replay))

for k in ("0x30061EE0:77", "0x3004BF10:77", "0x30061EE0:302", "0x3004BF10:302"):
    ch = vm._full_replay.get(k)
    print("%s -> %s" % (k, {s: hex(v) for s, v in ch.items()} if ch else None))

# 子 VM vm_bc 模拟: spawn 一个假 sub 检查继承
sub = vm._spawn_subvm(b"\x00" * 48)
print("sub.vm_bc 继承 = 0x%X (应等于主 vm_bc)" % sub.vm_bc)
sub.vm_bc = 0x3004BF10
print("sub.vm_bc 覆盖 = 0x%X" % sub.vm_bc)
