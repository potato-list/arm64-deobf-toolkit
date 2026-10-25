# -*- coding: utf-8 -*-
"""追踪 pc=209 的 CF (0x2D23E0): 拦截 interp._wr 记录对 emu 栈区 0x107xxxxx /
scratch 0x480xxxx 的全部 store, 检查 *(0x107DEDE8) 是否写出 0x3001DAE0。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
runner = cf_live.install(vm)
vm.populate_method_tables()
vm.stop_on_mismatch = True
vm.max_insns = 2000000

fr = vm.frame
TARGET_CF = 0x2D23E0          # pc=209 M0 CF (emu trace 确认)
log = {"active": False, "stores": []}

it = runner.interp

# 包裹实例 _wr: 所有 store 的底层写入
_orig_wr = it._wr


def _wr(addr, data):
    if log["active"] and ((0x10000000 <= addr < 0x10800000)
                          or (0x48000000 <= addr < 0x49000000)):
        log["stores"].append((it._insn_count, addr, data))
    return _orig_wr(addr, data)


it._wr = _wr

# 包裹 dispatch: 记录 CF 内部调用 (shim vs native)
_orig_dispatch = it.dispatch
_calls = []


def _dispatch(tgt, interp, is_tail=False):
    impl = _orig_dispatch(tgt, interp, is_tail)
    if log["active"]:
        kind = "shim:%s" % getattr(impl, "__name__", "?") if callable(impl) \
            else "native"
        _calls.append((it._insn_count, tgt, kind,
                       "x0=0x%X x1=0x%X" % (interp.regs[0], interp.regs[1])))
    return impl


it.dispatch = _dispatch

# 包裹 run_cf: 只对目标 CF 激活记录
_orig_run_cf = cf_live.CFRunner.run_cf


def run_cf(self, cf, tag=""):
    if cf == TARGET_CF:
        log["active"] = True
        log["stores"].clear()
        entry_sp = self.interp.sp
        r = _orig_run_cf(self, cf, tag)
        log["active"] = False
        print("[CF 0x%X %s] entry_sp=0x%X insn_count=%d stores=%d"
              % (cf, tag, entry_sp, self.interp._insn_count, len(log["stores"])))
        for s in log["stores"][-50:]:
            print("   insn=%-7d [0x%X] <- %s" % (s[0], s[1], s[2].hex()))
        print("   calls=%d" % len(_calls))
        for c in _calls:
            print("   call insn=%-7d tgt=0x%X %s %s" % c)
        v = fr.heap_read64(0x107DEDE8)
        print("   heap@0x107DEDE8 = 0x%X (want 0x3001DAE0)" % v)
    else:
        return _orig_run_cf(self, cf, tag)


cf_live.CFRunner.run_cf = run_cf

try:
    vm.run()
except Exception as e:
    import traceback
    traceback.print_exc()
print("halted=%s pc=%d insns=%d mismatch=%d"
      % (vm.halted, vm.frame.pc, vm.insn_count, vm.mismatch_count))
