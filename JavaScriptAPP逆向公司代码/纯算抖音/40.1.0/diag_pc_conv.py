# -*- coding: utf-8 -*-
"""诊断3: 确定 trace [358E14] pc= 的语义 (insn pc 还是 pre-bl pc)。

方法: 取 trace 中 (lr, pc) 对, 在主 bc 里查 pc 与 pc-(delta-1) 处的 opcode,
哪个等于 lr 对应的 handler 就说明 pc 是哪种语义。
"""
import os, sys, struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
manifest = vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
bc_base = int(manifest["bc_base"], 0)

# X25 表: op -> handler
X25 = 0x3E1E58
op2h = {}
for op in range(0x400):
    try:
        h = vm.frame.heap_read64(X25 + 8 * op)
    except Exception:
        continue
    if h and 0x2E0000 <= h < 0x400000:
        op2h.setdefault(h, op)

# trace 采样: (lr, pc) 对, lr -> bl 地址 = lr-4 -> opcode
samples = [
    (0x2E87C4, 64), (0x2F13B0, 77), (0x2F8790, 80), (0x2E87C4, 107),
    (0x2FA7E4, 209), (0x2F13B0, 220), (0x2FBCA0, 225), (0x2FC428, 233),
    (0x2FA7E4, 236), (0x2E87C4, 237), (0x2FA7E4, 242), (0x2FBCA0, 246),
    (0x2FA7E4, 249), (0x2FC428, 254), (0x2E87C4, 257), (0x2FBCA0, 262),
    (0x2F1838, 698), (0x2FE0E8, 703), (0x2FA7E4, 706), (0x2E87C4, 272),
    (0x2E87C4, 278), (0x2FA7E4, 281), (0x2F1838, 302), (0x2E87C4, 311),
    (0x2F5440, 285), (0x2F0E84, 302),
]

print("%-10s %-6s | pc 处 op/handler       | pc-(d-1) 处 op/handler" % ("lr", "pc"))
for lr, pc in samples:
    h_lr = lr - 4  # bl 指令地址
    row = ["0x%X" % lr, str(pc)]
    for label, pcv in (("pc", pc), ("pc-d+1", pc)):  # placeholder
        pass
    # 尝试 pc 本身
    try:
        blob = bytes(vm.frame.heap_read(bc_base + pc * 48, 8))
        op = struct.unpack_from("<H", blob, 0)[0]
        h = op2h.get(op)
        row.append("op=0x%03X h=0x%X %s" % (op, h or 0, "MATCH" if h == h_lr else ""))
    except Exception as e:
        row.append("ERR")
    # 尝试 pc 是 pre-bl: insn = pc - (delta-1), delta 未知 -> 扫 delta 1..5
    hit = ""
    for delta in range(1, 6):
        ins = pc - (delta - 1)
        try:
            blob = bytes(vm.frame.heap_read(bc_base + ins * 48, 8))
            op = struct.unpack_from("<H", blob, 0)[0]
            h = op2h.get(op)
            if h == h_lr:
                hit = "delta=%d insn=%d op=0x%03X" % (delta, ins, op)
                break
        except Exception:
            pass
    print("%-10s %-6s | %-28s | %s" % (row[0], row[1], row[2], hit or "-"))
