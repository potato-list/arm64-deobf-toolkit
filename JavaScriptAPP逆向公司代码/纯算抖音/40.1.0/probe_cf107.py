# -*- coding: utf-8 -*-
"""追踪 pc=107 的 CF (0x2D1E18 -> sub_2E0120 单例初始化):
记录 calls/stores/对 0x46AC70/0x46AC78 的读写, 找出为何 live 没有填充单例。"""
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
TARGET_CF = 0x2D1E18          # pc=107 M0 CF (emu trace 确认)
log = {"active": False, "stores": [], "calls": []}

it = runner.interp

_orig_wr = it._wr


def _wr(addr, data):
    if log["active"] and ((0x40000 <= addr < 0x470000)
                          or (0x10700000 <= addr < 0x10800000)
                          or (0x30000000 <= addr < 0x31000000)
                          or (0x48000000 <= addr < 0x49000000)):
        log["stores"].append((it._insn_count, addr, data))
        # 抓写 0x281C24 / 0x281D38 的指令 (闭包 fnptr 来源)
        v = int.from_bytes(data, "little") if len(data) == 8 else None
        if v in (0x281C24, 0x281D38):
            print("   [fnptr-store] insn=%d [0x%X] <- 0x%X"
                  % (it._insn_count, addr, v))
    # 假帧槽: stub 会从 [S+0x390]/[S+0x398] 恢复 x29/x30
    if log["active"] and (0x48000BF0 <= addr < 0x48000C40):
        v = int.from_bytes(data, "little") if len(data) == 8 else -1
        print("   [fakeslot] insn=%d [0x%X] <- %s (0x%X)"
              % (it._insn_count, addr, data.hex(), v & 0xFFFFFFFFFFFFFFFF))
    return _orig_wr(addr, data)


it._wr = _wr

_orig_dispatch = it.dispatch


def _dispatch(tgt, interp, is_tail=False):
    impl = _orig_dispatch(tgt, interp, is_tail)
    if log["active"]:
        kind = "shim:%s" % getattr(impl, "__name__", "?") if callable(impl) \
            else "native"
        log["calls"].append((it._insn_count, tgt, kind,
                             "x0=0x%X x1=0x%X" % (interp.regs[0],
                                                  interp.regs[1])))
    return impl


it.dispatch = _dispatch

# 环形记录最后 80 条指令 (定位提前返回/边界逃逸)
from collections import deque
_tail = deque(maxlen=80)
_win = []
_orig_trace_hook = it.trace_hook


def _trace(pc, txt):
    if log["active"]:
        _tail.append((pc, txt))
        if 4280 <= it._insn_count <= 4400:
            _win.append((it._insn_count, pc, txt))
    if _orig_trace_hook is not None:
        _orig_trace_hook(pc, txt)


it.trace_hook = _trace

# 定位 blr 前的闭包指针: pc 0x1840C0..0x1840D4 时打印 x8 链
_orig_exec = it._exec


def _exec(ins, pc):
    if log["active"] and 0x1840C0 <= pc <= 0x1840D8:
        x8 = it.regs[8]
        x9 = it.regs[9]
        txt = ins["txt"]
        line = "pc=0x%X %s | x8=0x%X x9=0x%X" % (pc, txt, x8, x9)
        if x8 and 0x10000 < x8 < 0x48000000:
            try:
                line += " *x8=0x%X" % int.from_bytes(it._rd(x8, 8), "little")
            except Exception:
                pass
        print("   [blr-trace] " + line)
    if log["active"] and pc == 0x281C38:
        print("   [stub-ret] x29=0x%X x30=0x%X sp=0x%X depth=%d cur=0x%X"
              % (it.regs[29], it.regs[30], it.sp, it.depth, it.cur_entry))
    return _orig_exec(ins, pc)


it._exec = _exec

# _run 进出日志: 看解链层级
import arm_interp as _ai
_orig_run = _ai.ARMInterp._run


def _run(self, entry):
    if log["active"]:
        print("   [run-in] d=%d entry=0x%X" % (self.depth, entry))
    r = _orig_run(self, entry)
    if log["active"] and self.depth < 3:
        print("   [run-out] d=%d entry=0x%X r=%s x30=0x%X"
              % (self.depth, entry, "TAIL_DONE" if r is _ai.TAIL_DONE
                 else ("x0=0x%X" % (r or 0)), self.regs[30]))
    return r


_ai.ARMInterp._run = _run

_orig_run_cf = cf_live.CFRunner.run_cf


def run_cf(self, cf, tag=""):
    if cf == TARGET_CF:
        log["active"] = True
        log["stores"].clear()
        log["calls"].clear()
        try:
            r = _orig_run_cf(self, cf, tag)
        except Exception as e:
            r = None
            print("  [CF EXC] %r" % e)
        finally:
            log["active"] = False
            try:
                rv = int(r) & 0xFFFFFFFFFFFFFFFF
            except (TypeError, ValueError):
                rv = r
            print("[CF 0x%X %s] ret=%s insns=%d"
                  % (cf, tag, rv, self.interp._insn_count))
            print("  last insns:")
            for pc, txt in list(_tail)[-40:]:
                print("   0x%X: %s" % (pc, txt))
            print("  window 4280-4400:")
            for c, pc, txt in _win:
                print("   #%d 0x%X: %s" % (c, pc, txt))
            print("  *(0x46AC78) = 0x%X (want 0x3001DAE0)"
                  % fr.heap_read64(0x46AC78))
            print("  *(0x46AC70) = 0x%02X" % fr.heap_read(0x46AC70, 1)[0])
            from collections import Counter
            regs = Counter()
            for c, a, d in log["stores"]:
                ai = int(a)
                for lo, hi, nm in (
                        (0x46AC00, 0x46AD00, "46AC78-area"),
                        (0x30000000, 0x31000000, "heap300"),
                        (0x48000000, 0x49000000, "scratch"),
                        (0x10700000, 0x10800000, "stack"),
                        (0x40000, 0x470000, "so-data")):
                    if lo <= ai < hi:
                        regs[nm] += 1
                        break
                else:
                    regs["other"] += 1
            print("  store regions: %s" % dict(regs))
            for c, a, d in log["stores"]:
                ai = int(a)
                if 0x30000000 <= ai < 0x31000000 or 0x46AC00 <= ai < 0x46AD00:
                    print("   heap-store insn=%d [0x%X] <- %s" % (c, ai, d.hex()))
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
