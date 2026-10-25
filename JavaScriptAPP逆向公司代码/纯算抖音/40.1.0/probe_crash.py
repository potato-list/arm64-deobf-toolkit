# -*- coding: utf-8 -*-
"""探针: 在 BLR x8 @0x1840D4 前dump 0x48000CC8 的值, 并监视所有写入。"""
import os, sys, struct
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError, MASK64

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

WATCH = 0x48000CC8
ALL_WRITES_TO_CC8 = []
LASTPC = [0]
LASTTXT = [""]
RING = deque(maxlen=50)

_orig_write = it.mem.write


def write_watch(addr, data):
    # Catch ANY write that covers 0x48000CC8
    end = addr + len(data)
    if addr <= WATCH < end:
        off = WATCH - addr
        val8 = int.from_bytes(data[off:off+8], "little") if off + 8 <= len(data) else None
        ALL_WRITES_TO_CC8.append((LASTPC[0], LASTTXT[0], addr, bytes(data),
                                  val8, list(it.regs[:20]), it.regs[30]))
    return _orig_write(addr, data)


it.mem.write = write_watch

_orig_exec = arm_interp.ARMInterp._exec


def exec2(self, ins, pc):
    LASTPC[0] = pc
    LASTTXT[0] = ins["txt"]
    RING.append((pc, ins["txt"], list(self.regs[:20]), self.regs[30], self.sp))
    # Dump memory at 0x48000CC8 right before BLR x8 @0x1840D4
    if pc == 0x1840CC:
        print("\n=== @0x1840CC ldr x8, [x8] (pre-BLR) ===")
        print("  x8=0x%X" % self.regs[8])
        try:
            val = struct.unpack("<Q", self.mem.read(self.regs[8] & MASK64, 8))[0]
            print("  *x8 = 0x%016X" % val)
            # Dump neighborhood
            for a in range(self.regs[8] - 16, self.regs[8] + 32, 8):
                v = struct.unpack("<Q", self.mem.read(a & MASK64, 8))[0]
                mark = " <== " if a == (self.regs[8] & ~7 & MASK64) else ""
                print("  [0x%X] = 0x%016X%s" % (a, v, mark))
        except Exception as e:
            print("  read err: %s" % e)
        print("  --- ALL writes covering 0x%X (%d entries) ---" % (WATCH, len(ALL_WRITES_TO_CC8)))
        for wpc, wtxt, waddr, wdata, wval, wr, wlr in ALL_WRITES_TO_CC8:
            print("  0x%X  %-40s -> [0x%X]=%s  val@CC8=0x%016X  x0=%X x4=%X x15=%X x16=%X" %
                  (wpc, wtxt, waddr, wdata.hex(), wval or 0,
                   wr[0], wr[4], wr[15], wr[16]))
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    runner.run_cf(0x2D1E18, "crashprobe")
    print("ret=%r" % "ok")
except (InterpError, arm_interp.UnknownFunction) as e:
    print("ERR: %r" % e)
    print("--- last 50 ---")
    for pc, txt, r, lr, sp in RING:
        try:
            print("  0x%X  %-44s x0=%X x4=%X x8=%X x15=%X x16=%X x17=%X lr=%X" %
                  (pc, txt, r[0], r[4], r[8], r[15], r[16], r[17], lr))
        except:
            print("  0x%X  %s" % (pc, txt))
except Exception as e:
    import traceback
    traceback.print_exc()
