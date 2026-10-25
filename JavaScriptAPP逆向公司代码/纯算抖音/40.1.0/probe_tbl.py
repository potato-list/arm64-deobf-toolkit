# -*- coding: utf-8 -*-
"""CF 0x2D20E0 探针 v3: 在 0x183C1C (orr x14,x16,x14) 抓 x14/x16/w12/w13/w11 值,
以及在 0x1840D4 (blr x8) 抓 x8/x2, 定位 0x281D3C 的计算来源。"""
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
TARGET_CF = 0x2D20E0
it = runner.interp

from collections import deque
_tail = deque(maxlen=5000)
_active = [False]
_hits = []


def _trace(pc, txt):
    if not _active[0]:
        return
    _tail.append((pc, txt))
    if pc == 0x183C1C:
        x14 = it.regs[14]
        x16 = it.regs[16]
        w12 = it.regs[12] & 0xFFFFFFFF
        w13 = it.regs[13] & 0xFFFFFFFF
        w11 = it.regs[11] & 0xFFFFFFFF
        x4 = it.regs[4]
        _hits.append({
            "x4": x4, "w11": w11, "w12": w12, "w13": w13,
            "x14": x14, "x16": x16, "orr": x14 | x16,
        })


it.trace_hook = _trace

_orig_run_cf = cf_live.CFRunner.run_cf


def run_cf(self, cf, tag=""):
    if cf == TARGET_CF:
        _active[0] = True
        _tail.clear()
        _hits.clear()
        try:
            r = _orig_run_cf(self, cf, tag)
        except Exception as e:
            r = None
            print("  [CF EXC] %r" % e)
        _active[0] = False
        print("[CF 0x%X %s] ret=%s insns=%d"
              % (cf, tag, r, self.interp._insn_count))
        print("--- 0x183C1C hits (orr x14,x16,x14) ---")
        for i, h in enumerate(_hits):
            tgt = h["x4"] + h["w12"] * 8
            print("  #%d: x4=0x%X w11=%d w12=%d w13=%d"
                  "  x14=0x%X x16=0x%X  OR=0x%X  -> [0x%X]"
                  % (i, h["x4"], h["w11"], h["w12"], h["w13"],
                     h["x14"], h["x16"], h["orr"], tgt))
            # 检查 table[w11] 和 table[w13] 的原始值
            try:
                v11 = int.from_bytes(
                    fr.heap_read(h["x4"] + h["w11"] * 8, 8), "little")
                v13 = int.from_bytes(
                    fr.heap_read(h["x4"] + h["w13"] * 8, 8), "little")
                print("       table[%d]=0x%X table[%d]=0x%X"
                      " (post-orr pre-str)"
                      % (h["w11"], v11, h["w13"], v13))
            except Exception:
                pass
        print("--- last 30 insns ---")
        for pc, txt in list(_tail)[-30:]:
            print("  0x%X: %s" % (pc, txt))
        os._exit(0)
    return _orig_run_cf(self, cf, tag)


cf_live.CFRunner.run_cf = run_cf

try:
    vm.run()
except Exception as e:
    import traceback
    traceback.print_exc()
