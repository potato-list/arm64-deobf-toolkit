# -*- coding: utf-8 -*-
"""探针: 抓 sub_181848 虚派发现场 (x15=table_val, x16=rebase, target)。
sub_181848 是经 BR 跳入的派发蹦床 (无 xref), 计算 target = table[idx] - rebase。
错误现象: target = 0x97F71 - 0x33DC5 = 0x641AC (数据段, 落入 udf)。
"""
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

SEEN = [0]
RING = collections.deque(maxlen=20)
_orig_exec = arm_interp.ARMInterp._exec


def hexdump(addr, n):
    out = []
    for i in range(0, n, 16):
        try:
            b = it.mem.read(addr + i, 16)
        except Exception as e:
            out.append("  0x%X: <err %s>" % (addr + i, e))
            continue
        words = " ".join("%08x" % w for w in
                         (int.from_bytes(b[j:j + 4], "little") for j in range(0, 16, 4)))
        out.append("  0x%X: %s" % (addr + i, words))
    return "\n".join(out)


def exec2(self, ins, pc):
    m = ins["m"]
    # 进入 sub_181848 时打印寄存器
    if pc == 0x181848 and SEEN[0] < 3:
        SEEN[0] += 1
        print("\n=== ENTER sub_181848 #%d ===" % SEEN[0])
        print("  x28=0x%016X x29=0x%016X x30=0x%016X sp=0x%016X" %
              (self.regs[28], self.regs[29], self.regs[30], self.sp))
        # [FP-16] (用于 EOR 的种子)
        try:
            fp = self.regs[29]
            seed = struct.unpack("<Q", self.mem.read((fp - 16) & MASK64, 8))[0]
            rebase = struct.unpack("<Q", self.mem.read((fp - 8) & MASK64, 8))[0]
            print("  [FP-16] seed=0x%016X [FP-8] rebase=0x%016X" % (seed, rebase))
        except Exception as e:
            print("  read fp err: %s" % e)
        # *X28 (用于 idx 计算)
        try:
            x28 = self.regs[28]
            p = struct.unpack("<Q", self.mem.read(x28 & MASK64, 8))[0]
            w = struct.unpack("<I", self.mem.read(p & MASK64, 4))[0]
            print("  *X28=0x%016X **X28(W)=0x%08X (idx=(*X28 >> 6) & 0x3F=%d)" %
                  (p, w, (w >> 6) & 0x3F))
        except Exception as e:
            print("  read x28 err: %s" % e)
        # FP 回溯 (调用者栈帧)
        try:
            parent_fp = struct.unpack("<Q", self.mem.read((self.regs[29]) & MASK64, 8))[0]
            parent_lr = struct.unpack("<Q", self.mem.read((self.regs[29] + 8) & MASK64, 8))[0]
            print("  [FP+0] parent_fp=0x%016X [FP+8] parent_lr=0x%016X" %
                  (parent_fp, parent_lr))
        except Exception as e:
            print("  read parent err: %s" % e)
    # 0x181890: sub x15, x15, x16 - 最终派发计算
    if pc == 0x181890 and SEEN[0] <= 3:
        x15 = self.regs[15]
        x16 = self.regs[16]
        target = (x15 - x16) & MASK64
        print("=== DISPATCH @0x181890 ===")
        print("  x15(table_val)=0x%X x16(rebase)=0x%X" % (x15, x16))
        print("  target = 0x%X - 0x%X = 0x%X" % (x15, x16, target))
    # 0x18186C: ldr x15, [x15, #0x968] - 加载 table_base
    if pc == 0x18186C and SEEN[0] <= 3:
        print("  [0x18186C] X15(pre-LDR)=0x%016X (=page 0x3F2000)" % self.regs[15])
    # 0x181870: after LDR X15, [X15,#0x968] - table_base loaded
    if pc == 0x181870 and SEEN[0] <= 3:
        print("  [0x181870] X15(table_base)=0x%016X (from *0x3F2968)" % self.regs[15])
    # 0x181880: add x15, x15, x16 (pre-ADD: table_base + offset)
    if pc == 0x181880 and SEEN[0] <= 3:
        print("  [0x181880 pre-ADD] X15=0x%016X X16=0x%016X" %
              (self.regs[15], self.regs[16]))
    # 0x181884: after ADD X15, X15, X16; before LDUR X16, [X29,#-8]
    if pc == 0x181884 and SEEN[0] <= 3:
        print("  [0x181884 post-ADD] X15=0x%016X (table_base + offset)" % self.regs[15])
    # 0x181888: add x15, x15, x17, lsl #3 (pre-ADD: + idx*8)
    if pc == 0x181888 and SEEN[0] <= 3:
        print("  [0x181888 pre-ADD] X15=0x%016X X17(idx)=0x%016X (idx<<3=0x%X)" %
              (self.regs[15], self.regs[17], (self.regs[17] & 0xFFFFFFFF) << 3))
    # 0x181878: eor x16, x16, x17 - offset 计算后
    if pc == 0x181878 and SEEN[0] <= 3:
        print("  [0x181878 pre-EOR] X16=0x%016X X17(magic)=0x%016X" %
              (self.regs[16], self.regs[17]))
    if pc == 0x18187C and SEEN[0] <= 3:
        print("  [0x18187C post-EOR] X16(offset)=0x%016X" % self.regs[16])
    # 0x18188C: ldr x15, [x15] - 表读取前
    if pc == 0x18188C and SEEN[0] <= 3:
        x15_pre = self.regs[15]
        try:
            val = struct.unpack("<Q", self.mem.read(x15_pre & MASK64, 8))[0]
            print("  [pre LDR @0x18188C] x15=0x%016X *x15=0x%016X" % (x15_pre, val))
            # Dump table neighborhood
            print("  --- table neighborhood ---")
            print(hexdump((x15_pre - 16) & MASK64, 48))
        except Exception as e:
            print("  read x15 err: %s" % e)
    RING.append((pc, ins["txt"]))
    return _orig_exec(self, ins, pc)


arm_interp.ARMInterp._exec = exec2
it.max_insns = 3_000_000

try:
    ret = runner.run_cf(0x2D1E18, "dispprobe")
    print("ret=0x%X" % (ret or 0))
except (InterpError, UnknownFunction) as e:
    print("ERR: %r" % e)
    print("--- last 20 ---")
    for ev in RING:
        print("  0x%X: %s" % ev)
