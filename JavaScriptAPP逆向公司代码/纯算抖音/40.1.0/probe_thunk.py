# -*- coding: utf-8 -*-
"""探针: 反汇编 PLT 0x3C6160 与 je_malloc 头部, 读 GOT 目标。"""
import os
import sys
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp
mem = it.mem
md = arm_interp._md


def dis(addr, n=12, tag=""):
    print("--- %s 0x%X ---" % (tag, addr))
    b = mem.read(addr, n * 4)
    for ins in md.disasm(b, addr):
        print("  0x%X %s" % (ins.address, ins.mnemonic + " " + ins.op_str))


dis(0x3C6160, 6, "PLT thunk")
dis(0x3A78D4, 14, "je_malloc head")
dis(0x3A7900, 8, "je_malloc cont")

# thunk 里 adrp+ldr 的 GOT 地址: 手算
# 直接读 thunk 字节解析
b = mem.read(0x3C6160, 16)
print("thunk bytes:", b.hex())

# je_malloc 头部附近再往后
dis(0x3A78F4, 10, "after call site 0x3A78F4")

# shims.json 里 0x3C6160 是什么名字
import json
with open(os.path.join(HERE, "shims.json"), encoding="utf-8") as f:
    shims = json.load(f)
print("shims[0x3C6160] =", shims.get("0x3c6160"), shims.get("0x3C6160"))
