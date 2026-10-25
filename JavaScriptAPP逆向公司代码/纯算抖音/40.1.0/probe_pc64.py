# -*- coding: utf-8 -*-
"""解剖首个分歧: pc=64 的指令、CF、replay 变更、方法表解析。"""
import json
import io
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
cf_live.install(vm)
vm.populate_method_tables()

fr = vm.frame
pc = 64
insn = Insn(vm.bc, pc * 48)
print("pc=64: op=0x%X b0=%d b1=%d hb=%d hw=%d f8=0x%08X f16=0x%X"
      % (insn.opcode, insn.byte0, insn.byte1, insn.hibyte,
         insn.hiword, insn.field8, insn.field16))

a3 = insn.field8 & 0xFFFFFFFF
f16 = insn.field16
tb = fr.heap_read64(f16)
print("a3=%d field16=0x%X -> tb=*f16=0x%X" % (a3, f16, tb))
mo = fr.heap_read64(tb + 8 * a3) if tb else 0
print("mo = *(tb+8*a3) = 0x%X" % mo)
if mo:
    kind = fr.heap_read64(mo + 0x58)
    cf = fr.heap_read64(mo)
    print("kind=0x%X cf=0x%X" % (kind, cf))

# M1 信息
m1 = vm._m1_objs.get(mo)
print("m1_objs entry: %r" % (m1,))

# replay/before 表 :64
for name in ("full_replay_table.json", "full_replay_table_before.json"):
    p = os.path.join(HERE, name)
    d = json.load(io.open(p, encoding="utf-8"))
    for k, v in d.items():
        if k.endswith(":64"):
            print("\n%s[%s]:" % (name, k))
            print(json.dumps(v, indent=1))

# 镜像里 0x30043B00 / 0x30046200 附近数据
for addr in (0x30043B00, 0x30046200):
    try:
        d = fr.heap_read(addr - 16, 48)
        print("\nheap@0x%X-16: %s" % (addr, d.hex()))
    except Exception as e:
        print("\nheap@0x%X: 读取失败 %r" % (addr, e))
