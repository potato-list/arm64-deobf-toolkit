# -*- coding: utf-8 -*-
"""运行纯算 X-Perseus VM 并诊断。
数据: vm_init_* (frame/heap/regions) + vmrun/m1_3006A3C0.bin (主 bc, 3351 条)。
"""
import os, sys, json
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

LOG = open(os.path.join(HERE, "run_pure.log"), "w", encoding="utf-8")


def L(msg):
    try:
        LOG.write(msg + "\n")
        print(msg)
    except UnicodeEncodeError:
        s = msg.encode("ascii", "replace").decode("ascii")
        LOG.write(msg + "\n")
        print(s)


vm = XPerseusVM(HERE)
LIVE = len(sys.argv) > 1 and sys.argv[1] == "live"
if LIVE:
    vm.stop_on_mismatch = "debug" in sys.argv  # 首个前置状态不符即停
    img_dir = os.path.join(HERE, "main_entry")
    manifest = vm.load_mem_image(img_dir, live_dispatch=True)
    L("=== LIVE 模式: 内存镜像 main_entry (%d regions) ==="
      % len(manifest["regions"]))
    L("frame=0x%X bc_base=0x%X" % (vm.frame_base,
                                   int(manifest["bc_base"], 0)))
else:
    meta = vm.load_state(
        os.path.join(HERE, "vm_init_meta.json"),
        os.path.join(HERE, "vm_init_frame.bin"),
        os.path.join(HERE, "vm_init_heap.bin"),
        os.path.join(HERE, "vm_init_pointed_regions.json"),
    )

# ---- 诊断: heap 覆盖检查 ----
def cov(addr, name):
    r = vm.frame._find_region(addr)
    L("cov %-14s 0x%X -> %s" % (name, addr, "OK len=%d" % len(r[1]) if r else "MISSING"))


cov(0x30061EE0, "main ibc")
cov(0x3006A3C0, "main mo")
cov(0x3006A4E0, "M1 table")
cov(0x107CC550, "frame base")

# 主 bc 指向的 op22 表: 从前 200 条指令抽 field16 检查
import struct
missing_tb = 0
checked = 0
for pc in range(min(len(vm.bc) // 48, 3351)):
    op = struct.unpack_from("<H", vm.bc, pc * 48)[0]
    if op == 0x0016:
        f16 = struct.unpack_from("<Q", vm.bc, pc * 48 + 16)[0]
        checked += 1
        if vm.frame._find_region(f16) is None:
            missing_tb += 1
            if missing_tb <= 5:
                L("op22@%d field16=0x%X MISSING" % (pc, f16))
L("op22 insns=%d missing_table=%d" % (checked, missing_tb))

# ---- 加载主 bc 并运行 (vm_init_bc.bin 已由 load_state 加载, 106<insns) ----
L("bc insns=%d  frame[0]=%d  init pc=%d" %
  (len(vm.bc) // 48, vm.frame.frame_mem[0], vm.frame.pc))

vm.max_insns = 500000
vm.run()
L("halted=%s pc=%d insns=%d" % (vm.halted, vm.frame.pc, vm.insn_count))
# 诊断: halt 原因
if vm.halted and vm.frame.pc < len(vm.bc) // 48:
    import struct as _s
    op = _s.unpack_from("<H", vm.bc, vm.frame.pc * 48)[0]
    L("halt op=0x%X pc=%d" % (op, vm.frame.pc))
# 最后 5 个 native calls
L("last natives: %s" % vm.native_call_log[-5:])

# ---- native 调用统计 ----
cnt = Counter()
unknown_cf = Counter()
for e in vm.native_call_log:
    tag, note = e[0], (e[-1] if isinstance(e[-1], str) and not e[-1].isdigit() else "")
    cnt[(tag, note)] += 1
    if "unknown CF" in str(note):
        unknown_cf[note] += 1
for k, v in cnt.most_common(40):
    L("NATIVE %s x%d" % (k, v))

# ---- 输出 ----
out = vm.collect_output()
L("--- output %d headers ---" % len(out))
for k, v in sorted(out.items()):
    L("OUT %s: %s" % (k, repr(v[:80])))

# ---- no replay 详情 ----
L("\n=== no replay details ===")
for e in vm.native_call_log:
    note = e[-1] if isinstance(e[-1], str) else ""
    if "no replay" in str(note):
        L("  pc=%d %s" % (vm.frame.pc, e))

# ---- 全部 native 调用详情 ----
L("\n=== all native calls ===")
for i, e in enumerate(vm.native_call_log):
    L("  [%d] %s" % (i, e))

LOG.close()
