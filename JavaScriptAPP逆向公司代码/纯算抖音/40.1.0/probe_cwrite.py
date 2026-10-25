# -*- coding: utf-8 -*-
"""探针: 在 sub_3A2950 的 canary 保存后追踪对 [sp+8] 的写操作。"""
import os, sys, struct, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live
import arm_interp
from arm_interp import InterpError, UnknownFunction, MASK64

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
runner = cf_live.install(vm)
it = runner.interp

# Track canary address for each call to 0x3A2950
CANARY_ADDR = [0]
CALL_COUNT = [0]
RING = collections.deque(maxlen=40)
_orig_exec = arm_interp.ARMInterp._exec


def exec2(self, ins, pc):
    m = ins["m"]
    # Track canary save at 0x3A2974
    if pc == 0x3A2974:
        CALL_COUNT[0] += 1
        CANARY_ADDR[0] = self.sp + 8
        print("=== CALL #%d: canary save at 0x%X (sp=0x%X) val=0x%X ===" %
              (CALL_COUNT[0], CANARY_ADDR[0], self.sp, self.regs[8]))
    # Track canary check at 0x3A2984
    if pc == 0x3A2984:
        try:
            val = struct.unpack("<Q", self.mem.read(CANARY_ADDR[0], 8))[0]
            print("=== CHECK: canary at 0x%X = 0x%016X (x9 will read this) ===" %
                  (CANARY_ADDR[0], val))
        except Exception as e:
            print("canary read err: %s" % e)
    # Track all stores to the canary address
    if m in ("str", "stp", "stur", "strb", "strh") and CALL_COUNT[0] >= 3:
        # Check if any store touches the canary address
        try:
            for op in ins["ops"][1:]:
                if op[0] == "mem":
                    addr, _ = self._resolve_addr(op, pc)
                    if CANARY_ADDR[0] - 8 <= addr <= CANARY_ADDR[0] + 8:
                        print("  STORE @0x%X: %s -> addr=0x%X (canary=0x%X)" %
                              (pc, ins["txt"], addr, CANARY_ADDR[0]))
                        break
        except Exception:
            pass
    RING.append((pc, ins["txt"]))
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    ret = runner.run_cf(0x2D1E18, "cwrite")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)
