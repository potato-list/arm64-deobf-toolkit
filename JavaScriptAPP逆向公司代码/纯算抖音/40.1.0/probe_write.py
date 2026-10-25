# -*- coding: utf-8 -*-
"""探针 v2: RET 命中时 dump 栈窗 + 记录窗口内全部写入 (含 pc)。"""
import os
import sys
import struct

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

W_LO, W_HI = 0x48000A20, 0x48000AC0
NEEDLE = struct.pack("<Q", 0x3A3680)

writes = []
ret_hits = []
_state = {"pc": 0}


def write2(addr, data):
    if W_LO <= addr < W_HI and len(writes) < 40:
        writes.append((addr, len(data), data.hex(), _state["pc"],
                       it.cur_entry, it.regs[30], it.sp))
    return orig_write(addr, data)


fm = runner.mem
orig_write = fm.write
fm.write = write2

_orig_exec = arm_interp.ARMInterp._exec


def exec2(self, ins, pc):
    _state["pc"] = pc
    if pc == 0x3A36AC and len(ret_hits) < 4:
        sp = it.sp
        win = fm.read(sp - 0x80, 0xC0)
        ret_hits.append((it.cur_entry, it.regs[30], sp, win))
    if pc == 0x3A3650 and len(ret_hits) == 0 and len(writes) < 40:
        pass
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2

try:
    ret = runner.run_cf(0x2D1E18, "probe")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)

print("--- RET 3A36AC 命中 (entry, x30, sp) + 栈窗 ---")
for entry, x30, sp, win in ret_hits:
    print("entry=0x%X x30=0x%X sp=0x%X" % (entry, x30, sp))
    for i in range(0, 0xC0, 8):
        v = struct.unpack("<Q", win[i:i + 8])[0]
        tag = "  <-- x30" if sp - 0x80 + i == x30 else ""
        print("   [0x%X] = 0x%X%s" % (sp - 0x80 + i, v, tag))
print("--- 窗口写入 (addr,len,data,pc,entry,x30,sp) ---")
for w in writes:
    print("  [0x%X] len=%d data=%s pc=0x%X entry=0x%X x30=0x%X sp=0x%X" % w)
