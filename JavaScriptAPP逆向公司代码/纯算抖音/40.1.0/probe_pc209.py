# -*- coding: utf-8 -*-
"""诊断: pc=209 ptr_native 后路径偏离 (emu->220, pure->554)。"""
import os, sys, json, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=True)
print("frame_base=0x%X bc_base=0x%X bc_len=%d" % (vm.frame_base,
      vm.vm_bc, len(vm.bc)))

# 读 pc=205..230 的指令
print("\n=== 指令 pc=205..230 ===")
for pc in range(205, 231):
    off = pc * 48
    if off + 48 > len(vm.bc):
        break
    raw = vm.bc[off:off+48]
    op = struct.unpack_from("<H", raw, 0)[0]
    b0 = raw[8]; b1 = raw[9]; hib = raw[10]
    hiword = struct.unpack_from("<h", raw, 10)[0]
    f16 = struct.unpack_from("<Q", raw, 16)[0]
    f8 = struct.unpack_from("<Q", raw, 24)[0] if len(raw) >= 32 else 0
    print("  pc=%d op=0x%03X b0=%d b1=%d hib=%d hiword=%d f16=0x%X"
          % (pc, op, b0, b1, hib, hiword, f16))

# pc=220 before 状态
with open(os.path.join(HERE, "full_replay_table_before.json"), "r", encoding="utf-8") as f:
    fb = json.load(f)
print("\n=== pc=220 before (emu 期望) ===")
k = "0x30061EE0:220"
if k in fb:
    for s, v in sorted(fb[k].items(), key=lambda x: int(x[0])):
        print("  slot%s = %s" % (s, v))

# pc=209 after (replay 应用后)
with open(os.path.join(HERE, "full_replay_table.json"), "r", encoding="utf-8") as f:
    fa = json.load(f)
print("\n=== pc=209 after (replay) ===")
k = "0x30061EE0:209"
if k in fa:
    for s, v in sorted(fa[k].items(), key=lambda x: int(x[0])):
        print("  slot%s = %s" % (s, v))

# pc=220 after
print("\n=== pc=220 after (replay) ===")
k = "0x30061EE0:220"
if k in fa:
    for s, v in sorted(fa[k].items(), key=lambda x: int(x[0])):
        print("  slot%s = %s" % (s, v))
