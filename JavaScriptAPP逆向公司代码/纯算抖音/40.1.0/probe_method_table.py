# -*- coding: utf-8 -*-
"""检查方法表 (_PTR_NATIVE_TABLE_BASE = 0x304CF420) 在内存镜像中的状态。
同时追踪 ptr_native 调用失败时 (bad mo) 的实际地址。"""
import os
import sys
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=True)
fr = vm.frame

TABLE_BASE = 0x304CF420

print("=== 方法表 @ 0x%X (前 32 项) ===" % TABLE_BASE)
for i in range(32):
    addr = TABLE_BASE + 8 * i
    try:
        mo = fr.heap_read64(addr)
    except Exception as e:
        mo = 0
    if mo:
        try:
            kind = fr.heap_read64(mo + 0x58)
            cf = fr.heap_read64(mo)
            cnt = fr.heap_read32(mo)
            ibc = fr.heap_read64(mo + 8)
            print("  [%2d] @0x%X mo=0x%X kind=%d cf=0x%X cnt=%d ibc=0x%X"
                  % (i, addr, mo, kind, cf, cnt, ibc))
        except Exception as e:
            print("  [%2d] @0x%X mo=0x%X ERR=%r" % (i, addr, mo, e))
    else:
        print("  [%2d] @0x%X mo=0x0 (空)" % (i, addr))

# 检查 full_replay_table 中第一次 bad mo 的上下文
print("\n=== full_replay_table 中 ptr_native 条目 (前 20) ===")
cnt = 0
for key, changes in sorted(vm._full_replay.items()):
    if cnt >= 20:
        break
    if ":0" in key or ":648" in key or ":674" in key or ":281" in key or ":302" in key or ":397" in key:
        print("  %s: %d changes" % (key, len(changes)))
        for slot, val in sorted(changes.items())[:8]:
            print("    s%d = 0x%X" % (slot, val))
        cnt += 1

# 检查哪些 (frame:pc) 在重放表中但对应 ptr_native 在 live 模式下 mo=0
print("\n=== 检查重放表中 ptr_native 的 frame:pc 在 live 模式下的 mo ===")
# 模拟 _prim_native_call 的 tb 读取
# 从重放表中取 frame:pc 对应的 slot 值, 看 s1 (通常是 mo/tb) 是否非零
for key in sorted(vm._full_replay.keys()):
    if not key.endswith(":648") and not key.endswith(":674"):
        continue
    changes = vm._full_replay[key]
    s1 = changes.get(1, 0)
    print("  %s: s1=0x%X" % (key, s1))
