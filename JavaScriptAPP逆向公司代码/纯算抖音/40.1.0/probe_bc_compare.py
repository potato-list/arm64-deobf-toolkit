# -*- coding: utf-8 -*-
"""验证: vm_init_bc.bin 是否为 m1_3006A3C0.bin 的前缀; 重放表主 VM 最大 pc。"""
import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
a = open(os.path.join(HERE, "vm_init_bc.bin"), "rb").read()
b = open(os.path.join(HERE, "vmrun", "m1_3006A3C0.bin"), "rb").read()
print("vm_init_bc=%d B (%d insns), m1_3006A3C0=%d B (%d insns)" %
      (len(a), len(a)//48, len(b), len(b)//48))
print("prefix match:", b[:len(a)] == a)
if b[:len(a)] != a:
    # 找第一个分歧点
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]:
            print("first diff at byte %d (insn %d, off %d)" % (i, i//48, i % 48))
            print("  a:", a[max(0,i-8):i+8].hex())
            print("  b:", b[max(0,i-8):i+8].hex())
            break

for f in ("full_replay_table.json",):
    j = json.load(open(os.path.join(HERE, f), encoding="utf-8"))
    pcs = {}
    for k in j:
        bc, pc = k.split(":")
        pcs.setdefault(bc, []).append(int(pc))
    for bc, lst in sorted(pcs.items()):
        print("%s: %d keys, pc range %d..%d" % (bc, len(lst), min(lst), max(lst)))
