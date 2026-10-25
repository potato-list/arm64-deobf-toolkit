# -*- coding: utf-8 -*-
"""CF 0x2D20E0 探针 v5: 在 0x182598 (add x16, x16, x11) 和 0x18265C (add x16, x16, x17, lsl #1)
抓全部寄存器值, 找出 0x281D3C = table[w14] + table[w13] 的两个加数。"""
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
_active = [False]
_add_hits = []


def _trace(pc, txt):
    if not _active[0]:
        return
    if pc == 0x182598:
        w10 = it.regs[10] & 0xFFFFFFFF
        w12 = (w10 >> 17) & 0x1F    # ubfx w12, w10, #0x11, #5
        w13 = (w10 >> 12) & 0x1F    # ubfx w13, w10, #0xC, #5
        w14 = (w10 >> 22) & 0x1F    # ubfx w14, w10, #0x16, #5
        w17 = (w10 >> 27) & 0x1F    # lsr w17, w10, #0x1b
        x4 = it.regs[4]
        x11 = it.regs[11]   # table[w13]
        x16 = it.regs[16]   # table[w14]
        try:
            v13 = int.from_bytes(fr.heap_read(x4 + w13 * 8, 8), "little")
            v14 = int.from_bytes(fr.heap_read(x4 + w14 * 8, 8), "little")
        except Exception:
            v13 = v14 = None
        _add_hits.append({
            "pc": pc, "w10": w10, "w12": w12, "w13": w13, "w14": w14,
            "w17": w17, "x4": x4,
            "x11": x11, "x16": x16, "sum": (x16 + x11) & 0xFFFFFFFFFFFFFFFF,
            "tbl13": v13, "tbl14": v14,
        })
    elif pc == 0x18265C:
        w10 = it.regs[10] & 0xFFFFFFFF
        w12 = (w10 >> 17) & 0x1F
        w13 = (w10 >> 12) & 0x1F
        w14 = (w10 >> 22) & 0x1F
        x4 = it.regs[4]
        x16 = it.regs[16]
        x17 = it.regs[17]
        _add_hits.append({
            "pc": pc, "w10": w10, "w12": w12, "w13": w13, "w14": w14,
            "x4": x4,
            "x16": x16, "x17": x17,
            "sum": (x16 + (x17 << 1)) & 0xFFFFFFFFFFFFFFFF,
        })


it.trace_hook = _trace

_orig_run_cf = cf_live.CFRunner.run_cf


def run_cf(self, cf, tag=""):
    if cf == TARGET_CF:
        _active[0] = True
        _add_hits.clear()
        try:
            r = _orig_run_cf(self, cf, tag)
        except Exception as e:
            r = None
            print("  [CF EXC] %r" % e)
        _active[0] = False
        print("[CF 0x%X %s] insns=%d" % (cf, tag, self.interp._insn_count))
        print("--- ADD 路径 (0x182598 / 0x18265C) hits ---")
        for i, h in enumerate(_add_hits):
            tgt = h["x4"] + h["w12"] * 8
            if h["pc"] == 0x182598:
                print("  #%d: 0x182598 add: w10=0x%08X w12=%d w13=%d w14=%d"
                      "  tbl[%d]=0x%X + tbl[%d]=0x%X = 0x%X -> [0x%X idx=%d]"
                      % (i, h["w10"], h["w12"], h["w13"], h["w14"],
                         h["w13"], h["tbl13"] or 0, h["w14"], h["tbl14"] or 0,
                         h["sum"], tgt, h["w12"]))
            else:
                print("  #%d: 0x18265C add*2: w10=0x%08X w12=%d w13=%d w14=%d"
                      "  x16=0x%X + x17*2=0x%X = 0x%X -> [0x%X idx=%d]"
                      % (i, h["w10"], h["w12"], h["w13"], h["w14"],
                         h["x16"], h["x17"], h["sum"], tgt, h["w12"]))
        os._exit(0)
    return _orig_run_cf(self, cf, tag)


cf_live.CFRunner.run_cf = run_cf

try:
    vm.run()
except Exception as e:
    import traceback
    traceback.print_exc()
