# -*- coding: utf-8 -*-
"""探针: 复现 CF 0x2D1E18 失败并 dump cache 覆盖状态。"""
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

# 记录 extend 调用
_ext = arm_interp.FuncCache.extend
EXT_LOG = []


def extend(self, entry, need_pc):
    f = self.funcs.get(entry)
    lo_before = f["end"] if f else None
    r = _ext(self, entry, need_pc)
    ok = need_pc in r["idx"]
    EXT_LOG.append((entry, need_pc, lo_before, r["end"], ok))
    return r


arm_interp.FuncCache.extend = extend

# 记录 _run 嵌套
_orig_run = arm_interp.ARMInterp._run
RUN_LOG = []


def run2(self, entry):
    RUN_LOG.append(entry)
    try:
        return _orig_run(self, entry)
    except InterpError as e:
        print("[run-layer] entry=0x%X raised: %s (lr=0x%X sp=0x%X)"
              % (entry, e, self.regs[30], self.sp))
        raise


arm_interp.ARMInterp._run = run2

try:
    ret = runner.run_cf(0x2D1E18, "probe")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)

print("--- extend log ---")
for e in EXT_LOG[-15:]:
    print("  entry=0x%X need=0x%X lo=%s -> end=0x%X covered=%s" % e)

print("--- run layers (last 30, innermost last) ---")
for x in RUN_LOG[-30:]:
    print("  0x%X" % x)

f = it.cache.funcs.get(0x2D4B30)
if f:
    print("--- cache[0x2D4B30] ---")
    print("  end=0x%X insns=%d" % (f["end"], len(f["insns"])))
    print("  0x3A3680 in idx: %s" % (0x3A3680 in f["idx"]))
    ks = sorted(f["idx"])
    print("  idx range: 0x%X .. 0x%X" % (ks[0], ks[-1]))
    # 找 idx 中 0x3A36xx 附近
    near = [k for k in ks if 0x3A3600 <= k <= 0x3A3700]
    print("  idx keys 0x3A3600-0x3A3700: %s" % [hex(k) for k in near])

# 直接看 mem 中 0x3A3670..0x3A36A0 字节 + capstone 解码
mem = it.mem
try:
    b = mem.read(0x3A3670, 0x40)
    print("--- bytes 0x3A3670..0x3A36B0 ---")
    print(" ", b.hex())
    import capstone
    md = arm_interp._md
    for ins in md.disasm(b, 0x3A3670):
        print("  0x%X %s" % (ins.address, ins.mnemonic + " " + ins.op_str))
except Exception as e:
    print("read err:", e)
