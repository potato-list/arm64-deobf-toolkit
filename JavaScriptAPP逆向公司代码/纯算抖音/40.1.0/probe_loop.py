# -*- coding: utf-8 -*-
"""探针: 追踪 insn limit 前的最后指令, 找出循环位置。"""
import os
import sys
from collections import deque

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

# 提高 insn 上限以追踪更多
it.max_insns = 20_500_000

# 环形缓冲: 最后 40 条
LAST = deque(maxlen=40)
_orig = it.trace_hook

def hook(pc, txt):
    LAST.append((pc, txt, it.cur_entry, it.cur_end, it.regs[30], it.sp))
    if _orig:
        _orig(pc, txt)

it.trace_hook = hook

# 运行
try:
    runner.run_cf(0x2D1E18, "op22/loop")
    print("OK: 完成")
except InterpError as e:
    print("!!! %s" % e)
    print("\n=== 最后 40 条指令 ===")
    for i, (pc, txt, ce, cend, x30, sp) in enumerate(LAST):
        print("[%2d] 0x%X  cur=0x%X-0x%X  %-42s x30=0x%X sp=0x%X" %
              (i, pc, ce, cend, txt, x30, sp))

    # 统计 PC 出现次数 (找热点)
    from collections import Counter
    pc_counts = Counter(pc for pc, _, _, _, _, _ in LAST)
    print("\n=== 热点 PC (最后40条内) ===")
    for pc, cnt in pc_counts.most_common(5):
        print("  0x%X: %d 次" % (pc, cnt))
