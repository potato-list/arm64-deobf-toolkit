# -*- coding: utf-8 -*-
"""插桩 _try_full_replay/_check_before/live dispatch, 追 s8 在 pc=75..80 的流变。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM
import cf_live

vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
vm.load_mem_image(img_dir, live_dispatch=True)
cf_live.install(vm)
vm.populate_method_tables()
vm.stop_on_mismatch = True
vm.max_insns = 2000000

fr = vm.frame
SLOT_LO = fr.SEC64_A_OFF

_orig_replay = XPerseusVM._try_full_replay
_orig_check = XPerseusVM._check_before
_orig_mo = XPerseusVM._dispatch_by_mo

state = {"pc": 0}

def _snap_s8(snap):
    if snap is None:
        return None
    return int.from_bytes(snap[8 * 8:8 * 8 + 8], "little")

def check_before(self, key, before_map, tag, snap=None):
    s8 = _snap_s8(snap)
    if key.endswith(":77") or key.endswith(":80") or key.endswith(":80") or "77" in key.split(":")[-1]:
        print("[check] key=%s tag=%s snap_s8=%s live_s8=0x%X want=%s"
              % (key, tag, ("0x%X" % s8) if s8 is not None else "None",
                 self.frame.r_sec64(8),
                 before_map.get(key, {}).get(8)))
    return _orig_check(self, key, before_map, tag, snap=snap)

def try_replay(self, tag="", slot_snap=None, slot_lo=0, slot_hi=0, check_snap=None):
    pc = self.frame.pc
    if 75 <= pc <= 82:
        print("[replay-in] pc=%d tag=%s live_s8=0x%X slot_snap_s8=%s"
              % (pc, tag, self.frame.r_sec64(8),
                 ("0x%X" % _snap_s8(slot_snap)) if slot_snap else "None"))
        r = _orig_replay(self, tag, slot_snap, slot_lo, slot_hi, check_snap)
        print("[replay-out] pc=%d hit=%s s8=0x%X" % (pc, r, self.frame.r_sec64(8)))
        return r
    return _orig_replay(self, tag, slot_snap, slot_lo, slot_hi, check_snap)

def by_mo(self, mo, tag):
    pc = self.frame.pc
    if 75 <= pc <= 82:
        print("[dispatch] pc=%d mo=0x%X tag=%s s8_before=0x%X"
              % (pc, mo, tag, self.frame.r_sec64(8)))
        _orig_mo(self, mo, tag)
        print("[dispatch-out] pc=%d s8_after=0x%X" % (pc, self.frame.r_sec64(8)))
        return
    _orig_mo(self, mo, tag)

XPerseusVM._check_before = check_before
XPerseusVM._try_full_replay = try_replay
XPerseusVM._dispatch_by_mo = by_mo

try:
    vm.run()
except Exception as e:
    print("!!! %r" % e)
print("halted=%s pc=%d insns=%d mismatch=%d"
      % (vm.halted, vm.frame.pc, vm.insn_count, vm.mismatch_count))
for e in vm.native_call_log[-6:]:
    print("  ", e)
