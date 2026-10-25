# -*- coding: utf-8 -*-
"""探针: 检查 VM pc=267 附近字节码, 找循环原因。"""
import os
import sys
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=True)
runner = cf_live.install(vm)

# 运行到 halt, 不 stop_on_mismatch
vm.max_insns = 5000000
try:
    vm.run()
except Exception as e:
    print("!!! %r" % e)

print("halted=%s pc=%d insns=%d" % (vm.halted, vm.frame.pc, vm.insn_count))
print("CF calls: %d" % runner.calls)

# 看 pc=267 附近的字节码
pc = vm.frame.pc
print("\n=== pc=%d 附近字节码 ===")
bc = vm.bc
ENTRY_SIZE = 48  # 每条字节码 48 字节
for i in range(max(0, pc-5), min(len(bc)//ENTRY_SIZE, pc+5)):
    off = i * ENTRY_SIZE
    raw = bc[off:off+ENTRY_SIZE]
    # 简单解析: opcode, field8, field16
    opcode = struct.unpack_from("<B", raw, 0)[0] if len(raw) > 0 else 0
    field8 = struct.unpack_from("<I", raw, 4)[0] if len(raw) > 4 else 0
    field16 = struct.unpack_from("<Q", raw, 8)[0] if len(raw) > 8 else 0
    mark = " <== pc" if i == pc else ""
    print("  [%d] op=%d f8=0x%X f16=0x%X%s" % (i, opcode, field8, field16, mark))

# 看最后几个 native_call_log
print("\n=== 最后 10 条 native_call_log ===")
for e in vm.native_call_log[-10:]:
    print("  %s" % (e,))

# 统计 native_call_log 中的 pc 分布
from collections import Counter
pc_cnt = Counter()
for e in vm.native_call_log:
    if len(e) >= 2 and isinstance(e[1], (int, str)):
        # 提取 pc 从 key (如果是 "frame:pc" 格式)
        v = str(e[1])
        if ":" in v:
            pc_val = v.split(":")[-1]
            pc_cnt[pc_val] += 1
        elif isinstance(e[1], int):
            pc_cnt[e[1]] += 1
print("\n=== native_call_log pc 分布前 10 ===")
for pc_val, cnt in pc_cnt.most_common(10):
    print("  pc=%s: %d 次" % (pc_val, cnt))
