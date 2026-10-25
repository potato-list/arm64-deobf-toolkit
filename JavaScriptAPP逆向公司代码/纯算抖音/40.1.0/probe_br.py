# -*- coding: utf-8 -*-
"""探针: 抓 0x18054C 虚派发现场 (x9/idx/x1 + 内存 hexdump)。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError, UnknownFunction

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

SEEN = [0]
_orig_exec = arm_interp.ARMInterp._exec


def hexdump(addr, n):
    out = []
    for i in range(0, n, 16):
        try:
            b = it.mem.read(addr + i, 16)
        except Exception as e:
            out.append("  0x%X: <err %s>" % (addr + i, e))
            continue
        words = " ".join("%08x" % w for w in
                         (int.from_bytes(b[j:j + 4], "little") for j in range(0, 16, 4)))
        out.append("  0x%X: %s" % (addr + i, words))
    return "\n".join(out)


def exec2(self, ins, pc):
    m = ins["m"]
    if m == "br" and pc == 0x180574 and SEEN[0] < 3:
        SEEN[0] += 1
        x9 = self.regs[9]
        x1 = self.regs[1]
        print("=== BR #%d @0x180574: x9=0x%X idx=%d x1=0x%X" %
              (SEEN[0], x9, self.regs[8] & 0xFFFFFFFF, x1))
        print("--- vtable 区 [x9-16, +96) ---")
        print(hexdump(x9 - 16, 112))
        print("--- ctx 区 (进入 0x18054C 时 x0 已被覆盖, 用栈上 lr 回溯省略) ---")
    if pc == 0x18054C and SEEN[0] < 3:
        print("--- 0x18054C 入口: x0(ctx)=0x%X ---" % self.regs[0])
        print(hexdump(self.regs[0], 0x30))
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    ret = runner.run_cf(0x2D1E18, "brprobe")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)
