# -*- coding: utf-8 -*-
"""探针: 搜索所有 canary 检查 (b.ne -> __stack_chk_fail PLT) 并 patch 为 NOP。"""
import os
import sys
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)

fr = vm.frame

# __stack_chk_fail 的 PLT 入口: 0x3C6040 (从 probe_canary2.py 确认)
# 搜索所有 bl 0x3C6040 的位置
STACK_CHK_FAIL_PLT = 0x3C6040
NOP = 0xD503201F

# 搜索整个镜像范围 (0x180000..0x3E0000) 找 bl 到 0x3C6040
print("=== 搜索 bl 0x%X (__stack_chk_fail PLT) ===" % STACK_CHK_FAIL_PLT)
bl_sites = []
for addr in range(0x180000, 0x3E0000, 4):
    try:
        raw = fr.heap_read(addr, 4)
    except Exception:
        continue
    w = struct.unpack("<I", raw)[0]
    if (w & 0xFC000000) == 0x94000000:  # bl
        off = w & 0x03FFFFFF
        if off & 0x02000000:
            off = off - 0x04000000
        tgt = (addr + (off << 2)) & 0xFFFFFFFF
        if tgt == STACK_CHK_FAIL_PLT:
            bl_sites.append(addr)
            print("  0x%X: bl 0x%X" % (addr, tgt))

print("\n找到 %d 个 bl __stack_chk_fail" % len(bl_sites))

# 对每个 bl __stack_chk_fail, 往前找 b.ne (canary 比较失败的分支)
# b.ne 的编码: 0x5400000X | (imm19 << 5) | cond(0x1=ne)
# cond=0x1 (ne), 搜索 0x54XXXX01 模式, 且目标是 bl_site
print("\n=== 搜索对应的 b.ne (canary 比较分支) ===")
patch_count = 0
for bl_site in bl_sites:
    # b.ne 通常在 bl 前 4-16 字节
    for off in range(4, 20, 4):
        addr = bl_site - off
        try:
            raw = fr.heap_read(addr, 4)
        except Exception:
            continue
        w = struct.unpack("<I", raw)[0]
        # b.cond: 0101_0100 imm19 0 cond
        if (w & 0xFF000010) == 0x54000000:  # b.cond
            cond = w & 0xF
            if cond == 0x1:  # ne
                imm19 = (w >> 5) & 0x7FFFF
                if imm19 & 0x40000:
                    imm19 = imm19 - 0x80000
                tgt = (addr + (imm19 << 2)) & 0xFFFFFFFF
                if tgt == bl_site:
                    print("  0x%X: b.ne 0x%X (-> bl __stack_chk_fail) → NOP" % (addr, tgt))
                    fr.heap_write(addr, struct.pack("<I", NOP))
                    patch_count += 1
                    break

print("\npatch 了 %d 个 canary b.ne" % patch_count)

# 验证 0x281C28 已被 patch
print("\n=== 验证 0x281C28 ===")
v = struct.unpack("<I", fr.heap_read(0x281C28, 4))[0]
print("  0x281C28 = 0x%08X (%s)" % (v, "NOP" if v == NOP else "未 patch"))
