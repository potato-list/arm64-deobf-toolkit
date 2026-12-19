# -*- coding: utf-8 -*-
"""
vmp_detect.py —— VMP 派发器(dispatcher)静态定位与类型判定
================================================================================
这是"还原 VMP"的第一步: 只读分析, 不改写任何字节。

为什么需要单独一个工具:
    VMP 的代码在静态文件里不是 ARM64 指令, 而是"字节码表 + 解释器"。
    unsplit_patch / slice_rebuild 这类"搬运"工具对它无效, 必须先找到
    解释器的核心(dispatcher), 才能谈后面的字节码提取和语义翻译。

判定原理(纯静态特征打分, 不做语义猜测):
    dispatcher 的典型形态是一个循环块, 块尾是间接跳转 BR, 块内同时出现:
      1. 取字节码: LDRB / LDRH / LDR (从字节码指针读 opcode)
      2. 提 opcode: AND / UBFX / LSR (取位段)
      3. 分派比较: CMP / SUBS + 连续 B.cond 链, 或 CSEL
      4. 跳表:     LDR Xt, [Xn, Xm, LSL#3] (handler 地址表)
      5. 循环头:   块起点有来自后方的回边(handler 执行完跳回来)
    单条 BR 只能说明"间接跳转", 必须多项同时命中才算候选。

输出:
    候选地址、评分、块起点、命中的特征, 以及"该地址由哪些指令跳入"。

结构还原(--detail):
    自动定位 handler 表基址 -> 由掩码推出 opcode 位宽 -> 读取表项
    -> 枚举 handler 并给出近似画像(指令数/访存/调用/出口形态)。
    表基址靠块内寄存器数据流(def-use)推: ADRP+ADD / 一次间接(LDR 里的指针);
    推不出来(表在 VM 上下文里)会明确报"运行时表", 而不是猜一个地址。
    表项在文件里通常是 0, 真实地址来自 R_AARCH64_RELATIVE 重定位, 工具会
    自动解析并填入(含 PT_DYNAMIC 路径, 应付被抹掉 section header 的加固 so),
    不需要手工 --sub。

否定判定(避免"疑似 VMP 但分析失败"的假象):
    间接跳转不都是 VMP 派发, 工具会回溯 BR 目标的来历并明确分类:
      虚表调用    BR X16/X17(编译器间接调用约定寄存器), 块内无取字节码;
                  索引跳表的基址若是从对象头读出的指针, 同样归此类
      平坦化跳转  目标是"内存里的指针/状态量 + 常量偏移"(OLLVM 控制流平坦化)
      跳板        目标是固定常量地址(switch 展开)
    这三类的共同点是"没有 opcode 索引的 handler 表", 因此表定位必然失败,
    工具会把它们单独列出来说明"不是 VMP", 而不是含糊地报"表未识别"。

handler 语义(--semantics):
    每个 handler 归一化成"指令模板"(寄存器 -> v0/v1.., 立即数 -> #i, 目标 -> @t,
    连续重复折叠成 模板 ×n), 再按模板分族, 并给出角色标签
    (派发/条件/调运行时/读VM栈/写VM栈/算术)与不可解码率。
    不可解码率过半说明 handler 体被加密, 静态语义到此为止。

调用点与字节码流(--callers):
    找出所有 BL 进派发块的调用点, 再按寄存器 def-use 回溯每个调用点前
    X0~X3 的装配过程(ADRP+ADD / MOVZ / LDR / MOV), 把每个实参化简成
    "常量/内存/来自 VM 上下文"。常量会标出落在代码段还是数据段; 落在
    数据段的那个实参再读前 32 字节做形态判断(可打印/值域窄/高熵),
    并尝试配出"指针 + 长度"这一对, 这就是字节码流最可能的位置。

用法:
    python vmp_detect.py --so libsgmainso.so
    python vmp_detect.py --so libsgmainso.so --top 10 --json out.json
    python vmp_detect.py --so lib.so --detail
    python vmp_detect.py --so lib.so --at 0x15A3E8 --detail   # 分析指定派发点
    python vmp_detect.py --so lib.so --at 0x15A3E8 --callers  # 回溯字节码流
    python vmp_detect.py --so lib.so --unflat                 # 去平坦化: 算出间接跳转目标
    python vmp_detect.py --batch so目录                       # 批量: 每个 so 一行还原结论
"""
import os
import sys
import json
import bisect
import struct
import argparse
import hashlib
import math
import multiprocessing
import re
import tempfile
import time
from collections import defaultdict

PT_LOAD = 1
PF_X = 1
SCHEMA_VERSION = 1
STATIC_SCHEMA = "deobf.vmp.static/1"
BATCH_SCHEMA = "deobf.vmp.batch/1"


_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)
from arm64_common import Elf64                       # noqa: E402
from arm64_common import (is_b, is_bl, is_bcond, is_cbz, is_tbz, is_br,  # noqa: E402
                         is_blr, is_pac_br, is_pac_blr, is_ret, is_eret, is_trap)


class ElfLite(Elf64):
    """保留原工具名称；公共实现不引入 miasm/pyparsing。"""
    pass


# ---------------------------------------------------------------- 指令判定
def is_terminator(w):
    return (is_b(w) or is_bcond(w) or is_cbz(w) or is_tbz(w) or is_br(w)
            or is_pac_br(w) or is_blr(w) or is_pac_blr(w) or is_ret(w)
            or is_eret(w) or is_trap(w))


def is_ldrb(w):
    return (w & 0xFFC00000) in (0x39400000, 0x39C00000)


def is_ldrh(w):
    return (w & 0xFFC00000) == 0x79400000


def is_ldr_imm(w):
    return (w & 0xFFC00000) in (0xB9400000, 0xF9400000)


def is_ldr_reg64(w):
    """LDR Xt, [Xn, Xm, ...] —— 跳表最常见的形态
    必须锁死 bit21=1 且 bits11-10=10, 否则 LDUR(unscaled) 会被误判成跳表"""
    return (w & 0xFFE00C00) == 0xF8600800


def is_ldr_reg32(w):
    """LDR Wt, [Xn, Xm, ...] —— 4 字节表项(表里存的是偏移而不是地址)"""
    return (w & 0xFFE00C00) == 0xB8600800


def ubfx_mask(w):
    """UBFM/UBFX 取位段 -> 掩码, 用于 AND #imm 之外的取值方式"""
    if (w & 0x7F800000) != 0x53000000:
        return None
    width = 64 if (w >> 31) & 1 else 32
    immr = (w >> 16) & 0x3F
    imms = (w >> 10) & 0x3F
    if imms >= width - 1:
        return None
    n = imms - immr + 1
    if n <= 0 or n > 16:
        return None
    return ((1 << n) - 1) << immr


def is_and(w):
    return (w & 0x7F800000) == 0x12000000 or (w & 0x7F000000) == 0x0A000000


def is_ubfm(w):
    return (w & 0x7F800000) == 0x53000000


def is_cmp(w):
    if (w & 0x7F000000) == 0x6B000000 and (w & 0x1F) == 0x1F:
        return True
    return (w & 0x7F800000) == 0x71000000 and (w & 0x1F) == 0x1F


def is_csel(w):
    return (w & 0x7FE00000) == 0x1A800000


def is_adrp(w):
    return (w & 0x9F000000) == 0x90000000


def is_add_imm(w):
    return (w & 0x7F000000) == 0x11000000


def adrp_imm(w, pc):
    imm = ((w >> 5) & 0x7FFFF) << 2 | ((w >> 29) & 0x3)
    return (pc & ~0xFFF) + (sx(imm, 21) << 12)


def add_imm_value(w):
    imm = (w >> 10) & 0xFFF
    if (w >> 22) & 0x1:
        imm <<= 12
    return imm, (w & 0x1F)


def and_mask_value(w):
    """AND (immediate) 的位掩码, 按 ARM 逻辑立即数完整解码。

    原实现只认 `immr==0 且 imms 恰好是 2^k-1`, 于是抖音样本里的
    `AND X8, X8, #0x7F`(N=1, imms=6) 被判成"块内没有 opcode 掩码", 表长只能
    退回默认 64 项 —— 128 个 opcode 的派发表被拦腰截断, handler 数也跟着少一半。
    这里按 ARM 的 decode_bit_masks 实现: len 由 N:NOT(imms) 的最高位定,
    元素内 ROR 后按元素宽度复制; 只认"低 k 位全 1"这种能当 opcode 掩码的形式。
    """
    if (w & 0x1F800000) != 0x12000000:      # 只处理 AND(立即数), 寄存器形式无掩码
        return None
    sf = (w >> 31) & 1
    n = (w >> 22) & 1
    immr = (w >> 16) & 0x3F
    imms = (w >> 10) & 0x3F
    if not sf and n:
        return None
    x = (n << 6) | (~imms & 0x3F)
    if x == 0:
        return None
    length = x.bit_length() - 1
    if length < 1:
        return None
    esize = 1 << length
    levels = esize - 1
    s = imms & levels
    r = immr & levels
    if s == levels:                          # 元素全 1, 等于没有掩码
        return None
    welem = (1 << (s + 1)) - 1
    if r:
        welem = ((welem >> r) | (welem << (esize - r))) & ((1 << esize) - 1)
    mask = 0
    for i in range(0, 64 if sf else 32, esize):
        mask |= welem << i
    if mask & (mask + 1):                    # 不是"低 k 位全 1", 当不了 opcode 掩码
        return None
    return mask


def sx(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def branch_target(w, pc):
    if is_b(w) or is_bl(w):
        return pc + sx(w & 0x03FFFFFF, 26) * 4
    if is_bcond(w) or is_cbz(w):
        return pc + sx((w >> 5) & 0x7FFFF, 19) * 4
    if is_tbz(w):
        return pc + sx((w >> 5) & 0x3FFF, 14) * 4
    return None


# ---------------------------------------------------------------- 轻量反汇编
CONDS = ["EQ", "NE", "CS", "CC", "MI", "PL", "VS", "VC",
         "HI", "LS", "GE", "LT", "GT", "LE", "AL", "NV"]


def _r(i, sf, sp=False):
    if i == 31:
        return ("SP" if sp else "XZR") if sf else ("WSP" if sp else "WZR")
    return ("X%d" if sf else "W%d") % i


def _sx(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def decode_subset(w, pc):
    """解码派发器/handler 里最常见的指令, 返回 (文本, 类别, 目标地址)
    类别: b/bl/bcond/cbz/tbz/br/blr/ret/adr/load/store/alu/cmp/csel/
          movz/movk/branch_reg/raw
    不认识的指令返回 .word 原始值, 绝不猜。"""
    sf = (w >> 31) & 1
    # 分支
    if (w & 0xFC000000) == 0x14000000:
        t = pc + _sx(w & 0x3FFFFFF, 26) * 4
        return ("B 0x%X" % t, "b", t)
    if (w & 0xFC000000) == 0x94000000:
        t = pc + _sx(w & 0x3FFFFFF, 26) * 4
        return ("BL 0x%X" % t, "bl", t)
    if (w & 0xFF000010) == 0x54000000:
        t = pc + _sx((w >> 5) & 0x7FFFF, 19) * 4
        return ("B.%s 0x%X" % (CONDS[w & 0xF], t), "bcond", t)
    if (w & 0x7E000000) == 0x34000000:
        t = pc + _sx((w >> 5) & 0x7FFFF, 19) * 4
        return ("%s %s, 0x%X" % ("CBNZ" if (w >> 24) & 1 else "CBZ",
                                 _r(w & 0x1F, sf), t), "cbz", t)
    if (w & 0x7E000000) == 0x36000000:
        t = pc + _sx((w >> 5) & 0x3FFF, 14) * 4
        return ("%s %s, #%d, 0x%X" % ("TBNZ" if (w >> 24) & 1 else "TBZ",
                                      _r(w & 0x1F, sf), (w >> 19) & 0x1F, t),
                "tbz", t)
    if (w & 0xFFFFFC1F) == 0xD61F0000:
        return ("BR %s" % _r((w >> 5) & 0x1F, 1), "br", None)
    if (w & 0xFFFFFC1F) == 0xD63F0000:
        return ("BLR %s" % _r((w >> 5) & 0x1F, 1), "blr", None)
    if (w & 0xFFFFFC1F) == 0xD65F0000:
        return ("RET %s" % _r((w >> 5) & 0x1F, 1), "ret", None)
    # ADR / ADRP
    if (w & 0x9F000000) in (0x10000000, 0x90000000):
        imm = ((w >> 5) & 0x7FFFF) << 2 | ((w >> 29) & 0x3)
        imm = _sx(imm, 21)
        if (w >> 31) & 1:
            t = (pc & ~0xFFF) + (imm << 12)
            return ("ADRP %s, 0x%X" % (_r(w & 0x1F, 1), t), "adr", t)
        t = pc + imm
        return ("ADR %s, 0x%X" % (_r(w & 0x1F, 1), t), "adr", t)
    # 加减(立即数)
    if (w & 0x1F000000) == 0x11000000:
        op = "SUB" if (w >> 30) & 1 else "ADD"
        s = (w >> 29) & 1
        imm = (w >> 10) & 0xFFF
        if (w >> 22) & 1:
            imm <<= 12
        rd, rn = w & 0x1F, (w >> 5) & 0x1F
        if s and rd == 31:
            return ("CMP %s, #0x%X" % (_r(rn, sf, True), imm), "cmp", None)
        return ("%s %s, %s, #0x%X" % (op + ("S" if s else ""),
                                      _r(rd, sf, True), _r(rn, sf, True), imm),
                "alu", None)
    # 加减(寄存器)
    if (w & 0x1F200000) == 0x0B000000:
        op = "SUB" if (w >> 30) & 1 else "ADD"
        s = (w >> 29) & 1
        rd, rn, rm = w & 0x1F, (w >> 5) & 0x1F, (w >> 16) & 0x1F
        if s and rd == 31:
            return ("CMP %s, %s" % (_r(rn, sf), _r(rm, sf)), "cmp", None)
        return ("%s %s, %s, %s" % (op + ("S" if s else ""),
                                   _r(rd, sf), _r(rn, sf), _r(rm, sf)),
                "alu", None)
    # 逻辑(寄存器)
    if (w & 0x1F000000) == 0x0A000000:
        opc = (w >> 29) & 0x3
        op = {0: "AND", 1: "BIC", 2: "ORR", 3: "ORN"}[opc]
        rd, rn, rm = w & 0x1F, (w >> 5) & 0x1F, (w >> 16) & 0x1F
        if op == "ORR" and rn == 31:
            return ("MOV %s, %s" % (_r(rd, sf), _r(rm, sf)), "alu", None)
        return ("%s %s, %s, %s" % (op, _r(rd, sf), _r(rn, sf), _r(rm, sf)),
                "alu", None)
    # 逻辑(立即数)
    if (w & 0x1F800000) == 0x12000000:
        opc = (w >> 29) & 0x3
        op = {0: "AND", 1: "ORR", 2: "EOR", 3: "ANDS"}[opc]
        m = and_mask_value(w)
        mask_txt = ("#0x%X" % m) if m is not None else "#imm"
        return ("%s %s, %s, %s" % (op, _r(w & 0x1F, sf),
                                   _r((w >> 5) & 0x1F, sf), mask_txt),
                "alu", None)
    # MOVZ / MOVN / MOVK
    # 注意掩码: 0x1F800000 会抹掉 bits30-29 与 bit31, 永远不可能等于 0x52800000,
    # 必须用 0x7F800000(保留 sf) 才能匹配
    if (w & 0x7F800000) == 0x52800000:
        opc = (w >> 29) & 0x3
        op = {0: "MOVN", 2: "MOVZ", 3: "MOVK"}.get(opc, "MOV?")
        imm = (w >> 5) & 0xFFFF
        hw = (w >> 21) & 0x3
        return ("%s %s, #0x%X, LSL#%d" % (op, _r(w & 0x1F, sf), imm, hw * 16),
                "movz", None)
    # 访存(无符号偏移)
    if (w & 0x3B000000) == 0x39000000:
        size = (w >> 30) & 0x3
        opc = (w >> 22) & 0x3
        name = {0: "B", 1: "H", 2: "W", 3: "X"}[size]
        mnem = {0: "STR", 1: "LDR", 2: "LDRS", 3: "STR"}[opc]
        imm = ((w >> 10) & 0xFFF) << size
        txt = "%s %s, [%s,#0x%X]" % (mnem, _r(w & 0x1F, size == 3),
                                     _r((w >> 5) & 0x1F, 1, True), imm)
        return (txt, "load" if opc in (1, 2) else "store", None)
    # 访存(非 scaled): LDUR/STUR 及前/后变址。
    # handler 里栈帧操作几乎都是这种形式, 不识别会让大量真实指令变成 .word,
    # 把"不可解码率"这个判据污染成噪声。
    if (w & 0x3B200000) == 0x38000000:
        size = (w >> 30) & 0x3
        opc = (w >> 22) & 0x3
        imm = _sx((w >> 12) & 0x1FF, 9)
        idx = (w >> 10) & 0x3
        mnem = {0: "STUR", 1: "LDUR", 2: "LDURS", 3: "STUR"}[opc]
        rn = _r((w >> 5) & 0x1F, 1, True)
        rt = _r(w & 0x1F, size == 3)
        if idx == 1:
            txt = "%s %s, [%s],#%d" % (mnem, rt, rn, imm)
        elif idx == 3:
            txt = "%s %s, [%s,#%d]!" % (mnem, rt, rn, imm)
        else:
            txt = "%s %s, [%s,#%d]" % (mnem, rt, rn, imm)
        return (txt, "load" if opc in (1, 2) else "store", None)
    # LDRSW 寄存器偏移(相对偏移跳表: 表里存 int32, 目标 = 本条指令地址 + 偏移)
    if (w & 0xFFE00C00) == 0xB8A00800:
        return ("LDRSW %s, [%s,%s,LSL#2]" % (_r(w & 0x1F, 1),
                                            _r((w >> 5) & 0x1F, 1, True),
                                            _r((w >> 16) & 0x1F, 0)),
                "load", None)
    # LDRSW 立即数偏移
    if (w & 0xFFC00000) == 0xB9800000:
        return ("LDRSW %s, [%s,#0x%X]" % (_r(w & 0x1F, 1),
                                          _r((w >> 5) & 0x1F, 1, True),
                                          ((w >> 10) & 0xFFF) << 2),
                "load", None)
    # LDR 寄存器偏移(跳表)
    if (w & 0xFFE00C00) == 0xF8600800:
        return ("LDR %s, [%s,%s,LSL#3]" % (_r(w & 0x1F, 1),
                                           _r((w >> 5) & 0x1F, 1, True),
                                           _r((w >> 16) & 0x1F, 1)),
                "load", None)
    # LDR 寄存器偏移(32 位表项, 表里存相对偏移)
    if (w & 0xFFE00C00) == 0xB8600800:
        return ("LDR %s, [%s,%s,LSL#2]" % (_r(w & 0x1F, 0),
                                           _r((w >> 5) & 0x1F, 1, True),
                                           _r((w >> 16) & 0x1F, 0)),
                "load", None)
    # LDP / STP
    if (w & 0x3A000000) == 0x28000000:
        load = bool((w >> 22) & 1)
        sf2 = (w >> 31) & 1
        imm = _sx((w >> 15) & 0x7F, 7) * (8 if sf2 else 4)
        return ("%s %s, %s, [%s,#%d]" % ("LDP" if load else "STP",
                                         _r(w & 0x1F, sf2), _r((w >> 10) & 0x1F, sf2),
                                         _r((w >> 5) & 0x1F, 1, True), imm),
                "load" if load else "store", None)
    # CSEL
    if (w & 0x1FE00000) == 0x1A800000:
        return ("CSEL %s, %s, %s, %s" % (_r(w & 0x1F, sf), _r((w >> 5) & 0x1F, sf),
                                         _r((w >> 16) & 0x1F, sf),
                                         CONDS[(w >> 12) & 0xF]), "csel", None)
    # 条件比较 CCMP / CCMN (寄存器 / 立即数两种形式)
    # 掩码必须是 0x7FE00000 系(保留 bit30): 用 0x3FE00000 会把 bit30 抹掉,
    # 而常量里 bit30=1, 结果永远不相等 —— 这个写法原先一条都匹配不到。
    if (w & 0x7FE00800) in (0x7A400000, 0x7A400800):
        reg = (w & 0x7FE00800) == 0x7A400000
        mnem = "CCMN" if (w >> 4) & 1 else "CCMP"
        op2 = (_r((w >> 16) & 0x1F, sf) if reg
               else "#%d" % ((w >> 16) & 0x1F))
        return ("%s %s, %s, #%d, %s" % (mnem, _r((w >> 5) & 0x1F, sf), op2,
                                        w & 0xF, CONDS[(w >> 12) & 0xF]),
                "cmp", None)
    # 双源数据处理: UDIV / SDIV / LSLV / LSRV / ASRV / RORV (样本里 15 条)
    if (w & 0x5FE00000) == 0x1AC00000:
        name = {0x02: "UDIV", 0x03: "SDIV", 0x08: "LSLV", 0x09: "LSRV",
                0x0A: "ASRV", 0x0B: "RORV"}.get((w >> 10) & 0x3F)
        if name:
            return ("%s %s, %s, %s" % (name, _r(w & 0x1F, sf),
                                       _r((w >> 5) & 0x1F, sf),
                                       _r((w >> 16) & 0x1F, sf)), "alu", None)
    # 取/存-获取释放语义 LDAR / STLR (LSE 之外的旧式原子)
    if (w & 0x3FFFFC00) in (0x08DFFC00, 0x089FFC00):
        size = (w >> 30) & 0x3
        load = (w & 0x3FFFFC00) == 0x08DFFC00
        mnem = ("LDAR" if load else "STLR") + {0: "B", 1: "H", 2: "", 3: ""}[size]
        return ("%s %s, [%s]" % (mnem, _r(w & 0x1F, size == 3),
                                 _r((w >> 5) & 0x1F, 1)), "load" if load else "store",
                None)
    # 系统寄存器读写 MRS / MSR
    if (w & 0xFFD00000) == 0xD5100000:
        return ("%s %s, SYSREG" % ("MRS" if (w >> 21) & 1 else "MSR",
                                   _r(w & 0x1F, 1)), "alu", None)
    # NOP / HINT
    if (w & 0xFFFFF01F) == 0xD503201F:
        imm = (w >> 5) & 0x3F
        return ("NOP" if imm == 0 else "HINT #%d" % imm, "alu", None)
    # UBFM / SBFM (LSR / ASR / UBFX 等别名)
    if (w & 0x7F800000) in (0x53000000, 0x13000000):
        rd, rn = w & 0x1F, (w >> 5) & 0x1F
        immr, imms = (w >> 16) & 0x3F, (w >> 10) & 0x3F
        width = 64 if sf else 32
        if imms == width - 1 and immr:
            op = "LSR" if (w & 0x7F800000) == 0x53000000 else "ASR"
            return ("%s %s, %s, #%d" % (op, _r(rd, sf), _r(rn, sf), immr),
                    "alu", None)
        return ("UBFX/SBFX %s, %s, #%d, #%d" % (_r(rd, sf), _r(rn, sf),
                                                immr, imms - immr + 1),
                "alu", None)
    # MADD / MSUB
    if (w & 0x1F000000) == 0x1B000000:
        ra = (w >> 10) & 0x1F
        if ra == 31:
            return ("MUL %s, %s, %s" % (_r(w & 0x1F, sf), _r((w >> 5) & 0x1F, sf),
                                        _r((w >> 16) & 0x1F, sf)), "alu", None)
        return ("MADD %s, %s, %s, %s" % (_r(w & 0x1F, sf), _r((w >> 5) & 0x1F, sf),
                                         _r((w >> 16) & 0x1F, sf), _r(ra, sf)),
                "alu", None)
    return (".word 0x%08X" % w, "raw", None)


def _gpr_dests(w):
    """这条指令写了哪些通用寄存器(0~30)
    只用于实参回溯: 31 是 XZR/SP, 不做数据来源, 直接丢弃。
    CMP/CMN/TST 这类只写标志位的形态也返回空(它们 rd 写的是 XZR)。"""
    if (w & 0x9F000000) in (0x10000000, 0x90000000):          # ADR / ADRP
        return [w & 0x1F]
    if (w & 0x1F000000) == 0x11000000:                        # ADD/SUB (imm)
        if (w >> 29) & 1 and (w & 0x1F) == 31:
            return []
        return [w & 0x1F]
    if (w & 0x1F200000) == 0x0B000000:                        # ADD/SUB (reg)
        if (w >> 29) & 1 and (w & 0x1F) == 31:
            return []
        return [w & 0x1F]
    if (w & 0x1F000000) == 0x0A000000:                        # 逻辑 (reg)
        return [w & 0x1F]
    if (w & 0x1F800000) == 0x12000000:                        # 逻辑 (imm)
        return [w & 0x1F]
    if (w & 0x7F800000) == 0x52800000:                        # MOVZ/MOVN/MOVK
        return [w & 0x1F]
    if (w & 0x7F800000) in (0x53000000, 0x13000000):          # UBFM/SBFM
        return [w & 0x1F]
    if (w & 0x1F000000) == 0x1B000000:                        # MADD/MSUB/MUL
        return [w & 0x1F]
    if (w & 0x1FE00000) == 0x1A800000:                        # CSEL 族
        return [w & 0x1F]
    if (is_ldr_imm(w) or is_ldrb(w) or is_ldrh(w)
            or is_ldr_reg64(w) or is_ldr_reg32(w)):
        return [w & 0x1F]
    if (w & 0x3B200000) == 0x38000000:                        # LDUR 族
        return [w & 0x1F] if ((w >> 22) & 0x3) in (1, 2) else []
    if (w & 0x3F000000) == 0x39000000:                        # LDRB/H/LDRS/LDRSW(reg)
        return [w & 0x1F] if ((w >> 22) & 0x3) in (1, 2) else []
    if (w & 0xFF000000) == 0x98000000:                        # LDRSW (literal)
        return [w & 0x1F]
    if (w & 0x3A000000) == 0x28000000:                        # LDP
        if (w >> 22) & 1:
            return [w & 0x1F, (w >> 10) & 0x1F]
        return []
    if (w & 0xFFD00000) == 0xD5100000 and (w >> 21) & 1:      # MRS
        return [w & 0x1F]
    return []


def _is_mem_load(w):
    """这条指令是否"从内存读一个值到寄存器"(不是寄存器索引的跳表读)
    用于判断 BR 目标的来历: 目标是"内存里的指针"就是状态机/平坦化,
    目标是"寄存器索引的表项"才是 opcode -> handler 派发。"""
    if is_ldr_imm(w) or is_ldrb(w) or is_ldrh(w) or is_ldr_reg64(w) or is_ldr_reg32(w):
        return True
    if (w & 0x3B200000) == 0x38000000:                        # LDUR 族
        return ((w >> 22) & 0x3) in (1, 2)
    if (w & 0x3A000000) == 0x28000000:                        # LDP
        return bool((w >> 22) & 1)
    if (w & 0x3F000000) == 0x39000000:                        # LDRB/LDRH/LDRS/LDRSW
        return ((w >> 22) & 0x3) in (1, 2)
    if (w & 0xFF000000) == 0x98000000:                        # LDRSW (literal)
        return True
    return False


# ---------------------------------------------------------------- 扫描器
class VmpScanner(object):
    def __init__(self, elf):
        self.elf = elf
        self.segs = elf.exec_segments()
        self.targets = defaultdict(set)      # 目标地址 -> 跳入来源(含 BL)
        self.flow_preds = defaultdict(set)   # 目标地址 -> 跳转来源(不含 BL 调用)
        self.call_preds = defaultdict(set)   # 目标地址 -> BL 调用来源
        self.br_sites = []                   # 所有 BR/BRAA 站点
        self.bl_index = []                   # (BL 站点, 目标), 按目标排序后用于查调用者
        self.dropped = []                    # 被判成虚表调用、因而未进入候选的站点

    def _seg_of(self, addr):
        for va, off, filesz in self.segs:
            if va <= addr < va + filesz:
                return va, va + filesz
        return None, None

    def collect(self):
        self.bl_index = []
        for va, off, filesz in self.segs:
            cur = va
            end = va + filesz
            while cur < end:
                w = self.elf.u32(cur)
                if w is None:
                    break
                if is_br(w) or is_pac_br(w):
                    self.br_sites.append(cur)
                else:
                    t = branch_target(w, cur)
                    if t is not None and self._seg_of(t)[0] is not None:
                        self.targets[t].add(cur)
                        if is_bl(w):
                            self.bl_index.append((cur, t))
                            self.call_preds[t].add(cur)
                        else:
                            self.flow_preds[t].add(cur)
                cur += 4

    def block_start(self, pc, limit=64):
        """从 BR 往前回溯到基本块起点"""
        cur = pc
        for _ in range(limit):
            if cur in self.targets:
                return cur
            prev = cur - 4
            w = self.elf.u32(prev)
            if w is None or is_terminator(w):
                return cur
            cur = prev
        return cur

    def br_target_src(self, start, pc, max_insn=32):
        """回溯 BR 目标寄存器的来历(只在本块内), 判断这个间接跳转是什么性质。

        VMP 派发器必须"用 opcode 选 handler", 所以目标只能来自:
          跳表  LDR Xt,[Xn,Xm,LSL#3]   —— 寄存器索引的 handler 表(分派)
          比较链 CSEL/B.cond 选出来的地址 —— 目标来自 CONSTANT
        而 OLLVM 控制流平坦化的间接跳转长这样:
          ADR X12, next ; LDRSW X6,[X9] ; SUB/ADD X12,X12,X6 ; BR X12
          或 ADRP+ADD ; LDR X8,[X8,#0x58] ; ADD X8,X8,#0xA7 ; BR X8
        即"目标是内存里的状态量或常量加偏移", 没有表、也就永远定位不到 handler 表。
        分不清这两类时, 报表里"表未识别"会让人误以为 VMP 没分析成功。"""
        reg = ((self.elf.u32(pc) or 0) >> 5) & 0x1F
        want = set([reg])
        cur = pc - 4
        for _ in range(max_insn):
            if cur < start:
                break
            w = self.elf.u32(cur)
            if w is None:
                break
            cur -= 4          # 先退一条, 后面 continue 才不会在同一条指令上打转
            hit = [d for d in _gpr_dests(w) if d in want]
            if hit:
                d = hit[0]
                want.discard(d)
                if is_ldr_reg64(w) or is_ldr_reg32(w):
                    return "跳表"
                if _is_mem_load(w):
                    return "内存指针"
                if (w & 0x9F000000) in (0x10000000, 0x90000000):   # ADR / ADRP
                    return "常量"
                if (w & 0x1F000000) == 0x11000000:            # ADD/SUB (imm)
                    want.add((w >> 5) & 0x1F)
                    continue
                if (w & 0x1F000000) in (0x0B000000, 0x2B000000):   # ADD/SUB (reg)
                    want.add((w >> 5) & 0x1F)
                    want.add((w >> 16) & 0x1F)
                    continue
                if ((w & 0x1F000000) == 0x0A000000                # AND/ORR 等逻辑
                        or (w & 0x1F800000) == 0x12000000):
                    want.add((w >> 5) & 0x1F)
                    want.add((w >> 16) & 0x1F)
                    continue
                if (w & 0x1FE00000) == 0x1A800000:                # CSEL 族
                    want.add((w >> 5) & 0x1F)
                    want.add((w >> 16) & 0x1F)
                    continue
                return "未知"
        return "未知"

    def _table_base_from_mem(self, start, pc, max_insn=16):
        """索引跳表的"基址寄存器"是不是刚从内存读出来的指针。

        C++ 虚表调用: LDR X9,[X19] ; LDR X16,[X9,X8,LSL#3] ; BR X16
        基址是对象头里的 vtable 指针, 索引是槽位号。VMP 派发表的基址来自
        ADRP+ADD 或静态全局变量, 不会"从另一个对象里读出指针再当表基址"。"""
        cur = pc - 4
        for _ in range(max_insn):
            if cur < start:
                return False
            w = self.elf.u32(cur)
            if w is None:
                return False
            if is_ldr_reg64(w) or is_ldr_reg32(w):
                base = (w >> 5) & 0x1F
                p = cur - 4
                for _ in range(max_insn):
                    if p < start:
                        return False
                    w2 = self.elf.u32(p)
                    if w2 is None:
                        return False
                    if base in _gpr_dests(w2):
                        return _is_mem_load(w2)
                    p -= 4
                return False
            cur -= 4
        return False

    def resolve_at(self, addr):
        """--at 给的位置既可能是 BR 站点, 也可能是"派发块起点"。
        给块起点时向后找到本块末尾的 BR, 返回 (BR 地址, 块起点)。"""
        w = self.elf.u32(addr)
        if w is not None and (is_br(w) or is_pac_br(w)):
            return addr, self.block_start(addr)
        cur = addr
        for _ in range(256):
            w = self.elf.u32(cur)
            if w is None:
                break
            if is_br(w) or is_pac_br(w):
                return cur, addr
            if is_terminator(w):
                break
            cur += 4
        return addr, addr

    def evaluate(self, pc, start=None):
        start = self.block_start(pc) if start is None else start
        lo, hi = self._seg_of(start)
        if lo is None:
            return None
        feats = []
        n_insn = 0
        cur = start
        while cur <= pc:
            w = self.elf.u32(cur)
            if w is None:
                break
            n_insn += 1
            if is_ldrb(w):
                feats.append((cur, "取字节码(LDRB)"))
            elif is_ldrh(w):
                feats.append((cur, "取字节码(LDRH)"))
            elif is_ldr_imm(w):
                feats.append((cur, "读表(LDR imm)"))
            elif is_ldr_reg64(w):
                feats.append((cur, "跳表(LDR reg,LSL#3)"))
            elif is_ldr_reg32(w):
                feats.append((cur, "跳表(LDR reg,LSL#2)"))
            elif is_and(w):
                # 只有"小掩码"才算取 opcode; AND #0xFFFFFFFFFFFFFFF0 之类是
                # 栈对齐, 把它算成 opcode 提取会虚抬评分
                m = and_mask_value(w)
                if m is not None and m <= 0xFFFF:
                    feats.append((cur, "提取opcode(AND 0x%X)" % m))
                elif m is not None:
                    feats.append((cur, "对齐(AND 0x%X)" % m))
            elif is_ubfm(w):
                feats.append((cur, "位段(UBFM/LSR)"))
            elif is_cmp(w):
                feats.append((cur, "分派比较(CMP)"))
            elif is_csel(w):
                feats.append((cur, "选择(CSEL)"))
            cur += 4

        adrp_add = 0
        cur = start
        while cur <= pc - 4:
            w = self.elf.u32(cur)
            if w is not None and is_adrp(w):
                nxt = self.elf.u32(cur + 4)
                if nxt is not None and is_add_imm(nxt):
                    adrp_add += 1
            cur += 4

        back_edges = [s for s in self.flow_preds.get(start, ()) if s > start]
        br_preds = self.flow_preds.get(start, set())
        call_preds = self.call_preds.get(start, set())

        score = 0
        if any("取字节码" in f[1] for f in feats):
            score += 1
        if any("opcode" in f[1] for f in feats):
            score += 1
        if any("分派比较" in f[1] for f in feats):
            score += 1
        if any("跳表" in f[1] for f in feats):
            score += 2
        if adrp_add:
            score += 1
        if back_edges:
            score += 2
        if len(call_preds) >= 4:
            score += 1          # 线程化派发: 大量 handler 用 BL 尾调用回派发块
        if n_insn >= 12:
            score += 1

        # 入度 = 跳转入度 + BL 调用入度。
        # 只看跳转会漏掉"线程化派发"(handler 末尾 BL 回派发块, 本文样本即如此);
        # 只看 BL 又会把被大量调用的普通函数误判成派发器。两者都算, 并分开输出。
        indeg_br = len(br_preds)
        indeg_call = len(call_preds)
        indeg = indeg_br + indeg_call
        has_fetch = any("取字节码" in f[1] for f in feats)
        has_table = any("跳表" in f[1] for f in feats)
        has_dispatch = any("分派比较" in f[1] for f in feats)
        has_bit = any("位段" in f[1] for f in feats)
        # BR X16/X17 是 AAPCS 的间接跳转约定寄存器(IP0/IP1), 编译器生成的
        # 虚表调用/函数指针调用固定用它。VMP 派发器用的是自己分配的通用寄存器
        # (本样本是 BR X8), 且必然伴随"取字节码"或"寄存器索引跳表"。
        # 所以"用 IP0/IP1 跳 + 两者都没有"的, 判成虚表调用并降分,
        # 免得把 sscronet 这类 C++ 虚调用混进 VMP 候选里误导使用者。
        bw = self.elf.u32(pc)
        rt = ((bw or 0) >> 5) & 0x1F
        # C++ 虚表调用也可能是"索引跳表"形态: LDR X9,[X19] ; LDR X16,[X9,X8,LSL#3]
        # ; BR X16 —— 表基址是对象头里的 vtable 指针(从内存读出来的), 索引是槽位号,
        # 不是 opcode。所以"BR X16/X17 + 表基址来自内存"同样判虚表调用。
        vtbl = (rt in (16, 17) and not has_fetch
                and (not has_table or self._table_base_from_mem(start, pc)))
        if vtbl:
            feats.append((pc, "疑虚表调用(BR X%d)" % rt))
            score -= 1
        # 跳转目标的来历: 只有"跳表"才是 opcode -> handler 分派;
        # "内存指针/常量"分别是 OLLVM 平坦化和跳板, 都没有表可定位。
        jsrc = self.br_target_src(start, pc)
        # 跳转目标的来历决定了这个间接跳转是什么性质, 它比"块内有 LDRB"这种
        # 单条证据强得多: 块内 LDRB 可能只是读一个全局字节(OLLVM 的垃圾指令也常见),
        # 而没有"opcode 索引跳表"就根本不存在 handler 分派。
        if vtbl:
            kind = "虚表调用"
        elif has_table:
            kind = "取指+跳表" if has_fetch else "跳表派发"
        elif jsrc == "内存指针":
            kind = "平坦化跳转"
        elif has_fetch and has_dispatch:
            kind = "取指+比较链"
        elif has_fetch and has_bit:
            kind = "取指+位段"
        elif has_dispatch:
            kind = "计算跳转"
        elif not (has_fetch or has_table or has_dispatch or has_bit):
            # 只剩"块够长 + 有回边 + 被 BL 调用很多"这类结构证据, 没有任何
            # 取指/比较/跳表 —— 那只是个带循环和间接尾调用的普通大函数。
            # 这种块评分能凑到 4 分挤进候选, 后续 --detail 必然"表未识别",
            # 把报表搞成"疑似 VMP 但分析失败", 所以单列一类。
            kind = "无派发特征"
        else:
            kind = "未分类"

        return {
            "br": pc,
            "block": start,
            "insns": n_insn,
            "score": score,
            "kind": kind,
            "indeg": indeg,
            "indeg_br": indeg_br,
            "indeg_call": indeg_call,
            "features": feats,
            "adrp_add": adrp_add,
            "back_edges": back_edges,
            "jump_src": jsrc,
        }

    def _in_exec(self, addr):
        ranges = self.elf.code_ranges
        if ranges:
            for lo, hi in ranges:
                if lo <= addr < hi:
                    return True
            return False
        return self._seg_of(addr)[0] is not None

    def _is_data(self, addr):
        """真数据地址: 落在某个"非可执行" PT_LOAD 里
        不能用"不在代码段"来判断 —— 文件头所在的第一个 LOAD 通常也是 R-X,
        vaddr 从 0 开始, 于是 MOVZ 出来的 0x100/0x2B 这类小立即数会被当成
        数据地址, 后面还会去读它的"前 32 字节", 结论全错。"""
        if self._in_exec(addr):
            return False
        for va, _off, fsz, _msz, fl in self.elf.loads:
            if fl & PF_X:
                continue
            if va <= addr < va + fsz:
                return True
        return False

    def _read_ptr(self, va, size=8):
        """按虚拟地址读一个值, 优先用重定位(文件里是 0, 加载后才是真地址)"""
        if va in self.elf.relocs:
            return self.elf.relocs[va]
        off = self.elf.v2o(va)
        if off is None:
            return None
        if size == 8:
            if off + 8 > len(self.elf.data):
                return None
            return struct.unpack_from("<Q", self.elf.data, off)[0]
        if off + 4 > len(self.elf.data):
            return None
        return struct.unpack_from("<I", self.elf.data, off)[0]

    def find_table(self, start, pc):
        """在派发块里定位 handler 表基址、opcode 掩码、表项宽度以及"基址是怎么来的"
        原来是"取块内最近的 ADRP+ADD", 一个块里有两个 ADRP 就会取错。
        改成块内寄存器数据流(def-use)追踪:
            ADRP Xd, page             -> Xd = 常量页
            ADD  Xd, Xn, #imm         -> Xd = Xn + imm
            LDR  Xd, [Xn, #imm]       -> Xd = 内存里的指针(.data 里存表地址, 一次间接)
            LDR  Xt, [Xn, Xm, LSL#3]  -> 派发读表: 基址=X_n 的值, 索引=X_m
        另外还认两种"先算地址再读表"的等价写法(淘宝 sgmain 就是这个形态,
        它不会写成 LDR Xt,[Xn,Xm,LSL#3], 以前因此被判成"平坦化"):
            MOVZ Xs,#8 ; MADD Xd, Xidx, Xs, Xbase ; LDR Xt,[Xd]
            ADD  Xd, Xbase, Xidx, LSL#3 ; LDR Xt,[Xd]
        表项读出后紧跟 `ADD Xt, Xt, #imm` 表示"表里存的是 目标-imm", 记为 delta。
        基址推不出来(来自参数/VM 上下文)时如实返回 "运行时表", 不再瞎猜一个地址。
        返回 (表基址, opcode 掩码, 表项宽度, 基址来历, 表项修正量)"""
        regs = {}
        ands = []                 # (rd, rn, mask) 供后面按索引寄存器筛选
        base_reg = idx_reg = None
        entry_size = 8
        scaled = {}               # 寄存器 -> (基址寄存器, 索引寄存器, 缩放字节)
        idx_base = idx_index = None
        pending = None            # 刚读完表项的寄存器, 用于吸收随后的常量修正
        pending_at = -4
        delta = 0
        for cur in range(start, pc + 4, 4):
            w = self.elf.u32(cur)
            if w is None:
                continue
            rd, rn = w & 0x1F, (w >> 5) & 0x1F
            # 表项修正: 紧跟在读表之后的 ADD/SUB Xt, Xt, #imm
            if (pending is not None and cur == pending_at + 4
                    and (w & 0x1F000000) == 0x11000000 and rn == pending):
                imm = (w >> 10) & 0xFFF
                if (w >> 22) & 1:
                    imm <<= 12
                delta += -imm if (w >> 30) & 1 else imm
                pending, pending_at = rd, cur
                continue
            if is_adrp(w):
                regs[rd] = ("const", adrp_imm(w, cur))
                continue
            if (w & 0x1F800000) == 0x12800000 and ((w >> 29) & 0x3) in (0, 2):
                # MOVZ/MOVN: 运算里当"缩放/表项宽度"这类立即数用, 记成常量
                imm = ((w >> 5) & 0xFFFF) << (((w >> 21) & 0x3) * 16)
                if not (w >> 31) & 1:
                    imm &= 0xFFFFFFFF
                regs[rd] = ("const", (~imm) & 0xFFFFFFFFFFFFFFFF
                            if (w >> 29) & 0x1 else imm)
                continue
            if is_add_imm(w) and not (w >> 30) & 1:
                imm = (w >> 10) & 0xFFF
                if (w >> 22) & 1:
                    imm <<= 12
                v = regs.get(rn)
                if v and v[0] == "const":
                    regs[rd] = ("const", v[1] + imm)
                elif v and v[0] == "mem":
                    regs[rd] = ("mem", v[1] + imm, v[2])
                else:
                    regs[rd] = ("param",)
                continue
            if (w & 0x1F000000) == 0x1B000000 and not (w >> 15) & 1:
                # MADD Xd, Xidx, Xsize, Xbase —— 索引 * 表项宽度 + 基址
                ra = (w >> 10) & 0x1F
                if ra != 31:
                    sz = regs.get((w >> 16) & 0x1F)
                    scaled[rd] = (ra, rn, sz[1] if sz and sz[0] == "const" else 8)
                continue
            if ((w & 0x1F200000) == 0x0B000000 and not (w >> 30) & 1
                    and (w >> 22) & 1):
                # ADD Xd, Xbase, Xidx, LSL#n
                scaled[rd] = (rn, (w >> 16) & 0x1F,
                              1 << ((w >> 10) & 0x3F))
                continue
            if is_ldr_imm(w):
                size = 8 if (w >> 31) & 1 else 4
                imm = ((w >> 10) & 0xFFF) * size
                if rn in scaled and imm == 0:
                    # 先算地址再读表: 基址/索引/宽度都来自 MADD 或 ADD(移位)
                    idx_base, idx_index, entry_size = scaled[rn]
                    base_reg, idx_reg = idx_base, idx_index
                    pending, pending_at = rd, cur
                    continue
                v = regs.get(rn)
                if v and v[0] == "const":
                    regs[rd] = ("mem", v[1] + imm, size)
                else:
                    regs[rd] = ("param",)
                continue
            if is_ldr_reg64(w) or is_ldr_reg32(w):
                base_reg = rn
                idx_reg = (w >> 16) & 0x1F
                entry_size = 8 if is_ldr_reg64(w) else 4
                pending, pending_at = rd, cur
                continue
            m = and_mask_value(w) if is_and(w) else None
            if m is None:
                m = ubfx_mask(w)
            if m is not None and m <= 0xFFFF:        # opcode 掩码不会是大对齐掩码
                ands.append((rd, rn, m))

        mask = None
        for rd, rn, m in ands:
            if idx_reg is not None and idx_reg in (rd, rn):
                mask = m
                break
        if mask is None and ands:
            mask = ands[-1][2]

        if idx_base is not None:
            base_reg = idx_base
        v = regs.get(base_reg) if base_reg is not None else None
        table = None
        how = "未识别"
        if v is None:
            how = "基址未知(来自参数/VM 上下文)"
        elif v[0] == "const":
            table, how = v[1], "ADRP+ADD"
        elif v[0] == "mem":
            ptr = self._read_ptr(v[1], v[2])
            if ptr:
                table = ptr
                how = "一次间接(0x%X 处存表址)" % v[1]
        elif v[0] == "param":
            how = "运行时表(来自参数/VM 上下文)"
        if table is not None and idx_index is not None:
            how += " + MADD 索引(W%d)" % (idx_index % 32)
        return table, mask, entry_size, how, delta

    def read_table(self, base, count, sub=0, size=8, delta=0):
        """读表项。sub 是"表项 - 真实地址"的人为修正(加密表用),
        delta 是代码里紧跟读表之后的 ADD 常量(表里存 目标-imm 时自动带来的)。"""
        out = []
        for i in range(count):
            va = base + i * size
            off = self.elf.v2o(va)
            v = 0
            if off is not None and off + size <= len(self.elf.data):
                fmt = "<Q" if size == 8 else "<I"
                v = struct.unpack_from(fmt, self.elf.data, off)[0]
            if va in self.elf.relocs:          # R_AARCH64_RELATIVE 填入真实地址
                v = self.elf.relocs[va]
            if delta:
                v = (v + delta) & 0xFFFFFFFFFFFFFFFF
            if sub:
                v = (v - sub) & 0xFFFFFFFFFFFFFFFF
            out.append(v)
        return out

    def handler_info(self, addr, limit=400):
        """handler 的近似画像(线性扫描, 不做 CFG)"""
        if not self._in_exec(addr):
            return None
        n = mem = calls = 0
        end_kind = "超长"
        cur = addr
        while n < limit:
            w = self.elf.u32(cur)
            if w is None:
                end_kind = "断流"
                break
            n += 1
            if (is_ldr_imm(w) or is_ldrb(w) or is_ldrh(w)
                    or is_ldr_reg64(w) or is_ldr_reg32(w)):
                mem += 1
            if is_bl(w) or is_blr(w) or is_pac_blr(w):
                calls += 1
            if is_br(w) or is_pac_br(w):
                end_kind = "BR"
                break
            if is_b(w):
                end_kind = "B"
                break
            if is_ret(w):
                end_kind = "RET"
                break
            cur += 4
        return {"addr": addr, "insns": n, "mem": mem, "calls": calls,
                "end": end_kind}

    def probe_rel32(self, r):
        """识别并回填相对偏移派发；全量扫描和 --at 必须共用这一判定。"""
        rl = self.find_rel32_table(r["block"], r["br"])
        if not rl or r.get("indeg", 0) < 4:
            return None
        # 相对偏移跳表是"表驱动派发"的第三种形态(表项是 int32 偏移,
        # 不需要重定位), 优先级高于平坦化判定: 它确实有 opcode/状态索引的表。
        # 必须卡入度: 编译器给普通 switch 生成的也是这一套指令, 区别在于
        # switch 只有一个入口(入度 0~3), 状态机是几十上百个块回跳过来。
        r["rel32"] = rl
        r["kind"] = "相对偏移跳表派发"
        r["table_hint"] = rl["base"]
        r["table_how"] = rl["how"]
        r["table_delta"] = 0
        return rl

    def scan(self, min_score=4, min_indeg=1):
        self.collect()
        cands = []
        self.dropped = []
        for pc in self.br_sites:
            r = self.evaluate(pc)
            if not r:
                continue
            if self.probe_rel32(r):
                cands.append(r)
                continue
            if r["kind"] in ("虚表调用", "无派发特征"):
                # 这两种是"已判定不是派发器"的否定结论, 分数再高也不进候选;
                # 但保留下来让 main 打出结论, 否则报表只看到"无候选/表未识别",
                # 分不清"这个 so 里没有 VMP"和"工具没找着"。
                self.dropped.append(r)
                continue
            if r["score"] < min_score or r["indeg"] < min_indeg:
                continue
            # 顺手探一下表基址: 同一个 so 里可能有多个跳表派发块(本样本就有
            # 入度 336 的 #1 和入度 33 的 #2), 只有能定位到表的那个才值得
            # 深挖。不探的话 --top 1 会选中"入度高但表读不出来"的候选,
            # 后面 --detail/--semantics/--bytecode 全部失效。
            t = self.find_table(r["block"], r["br"])
            r["table_hint"] = t[0]
            r["table_how"] = t[3]
            r["table_delta"] = t[4]
            if t[0] is not None and r["kind"] == "平坦化跳转":
                # 目标是"索引跳表 + 常量修正"的, 本质就是派发器, 只是编译器把
                # LDR Xt,[Xn,Xm,LSL#3] 拆成了 MADD + LDR 两步, 不能当成平坦化
                r["kind"] = "索引读表派发"
            cands.append(r)
        # 入度是最强判据(派发块被大量 handler/跳转反复进入), 但"表可定位"优先级更高:
        # 表读不出来的候选再高入度也无法继续分析
        cands.sort(key=lambda x: (x["table_hint"] is None, -x["indeg"],
                                  -x["score"], x["block"]))
        return cands

    def table_span(self, table, sub=0, size=8, delta=0, cap=256):
        """掩码未知时, 表长度取"从第 0 项起连续有效的代码指针个数"。

        MADD 形态的派发表没有 AND 掩码, 用默认的 64 项会把表后面紧邻的其它
        数据当成 handler 读进来, _table_check 立刻判 insane —— 明明定位对了,
        却报"这不是 handler 地址表"。按连续有效项截断才对。
        返回 0 表示第 0 项就不是代码地址(那就是真定位错了, 交给上层报 insane)。"""
        n = 0
        for i in range(cap):
            v = self.read_table(table + i * size, 1, sub, size, delta)[0]
            if v % 4 or not self._in_exec(v):
                break
            n += 1
        return n

    def find_rel32_table(self, start, pc):
        """识别"相对偏移跳表"派发(与指针表并列的第三种派发表形态):

            ADRP Xb, page ; ADD Xb, Xb, #off     ; Xb = 表基址
            SUBS Wd, Ws, #k ; B.HI 默认分支     ; k+1 = 项数(范围检查)
            ADR  Xd, .                          ; Xd = 本条指令地址
            LDRSW Xr, [Xb, Xidx, LSL#2]         ; Xr = 表项(int32)
            ADD  Xd, Xd, Xr                     ; 目标 = 本条地址 + 偏移
            BR   Xd
        为什么单独认: 表项是 int32 相对偏移, 不需要重定位, 所以加固 so 里
        指针表全被抹成 0 时它还能用; 反过来, 保护代码也最爱加密这种表。
        返回 {"base","pc","index","adjust","count","how"} 或 None。"""
        w_add = self.elf.u32(pc - 4) or 0
        w_ldr = self.elf.u32(pc - 8) or 0
        if (w_add & 0xFF200000) != 0x8B000000:          # ADD Xd, Xn, Xm
            return None
        if (w_ldr & 0xFFE00C00) != 0xB8A00800:          # LDRSW Xt,[Xn,Xm,LSL#2]
            return None
        rd = w_add & 0x1F
        if ((w_add >> 5) & 0x1F) != rd or ((w_add >> 16) & 0x1F) != (w_ldr & 0x1F):
            return None
        idx_reg = (w_ldr >> 16) & 0x1F
        base_reg = (w_ldr >> 5) & 0x1F
        consts = {}
        adjust = {}
        adr_val = None
        count = None
        lo = max(start, pc - 0x200)
        for a in range(lo, pc - 8, 4):
            w = self.elf.u32(a)
            if w is None:
                continue
            if (w & 0x9F000000) in (0x10000000, 0x90000000):     # ADR / ADRP
                imm = _sx((((w >> 5) & 0x7FFFF) << 2) | ((w >> 29) & 3), 21)
                d = w & 0x1F
                if (w >> 31) & 1:
                    consts[d] = (a & ~0xFFF) + (imm << 12)
                else:
                    consts[d] = a + imm
                    if d == rd:
                        adr_val = a + imm
                continue
            if (w & 0x1F000000) == 0x11000000:                   # ADD/SUB 立即数
                rn, rdd = (w >> 5) & 0x1F, w & 0x1F
                imm = (w >> 10) & 0xFFF
                if (w >> 22) & 1:
                    imm <<= 12
                neg = bool((w >> 30) & 1)
                if rn in consts:
                    consts[rdd] = (consts[rn] - imm if neg
                                   else consts[rn] + imm) & 0xFFFFFFFFFFFFFFFF
                if rdd == idx_reg and rdd in adjust:
                    adjust[rdd] += (-imm if neg else imm)
                # 范围检查: SUBS Wd, Ws, #k 紧跟 B.cond -> 项数 k+1
                if (w >> 29) & 1 and neg and not (w >> 31) & 1:
                    nx = self.elf.u32(a + 4) or 0
                    if (nx & 0xFF000010) == 0x54000000 and (nx & 0xF) != 0:
                        count = imm + 1
                continue
            if is_ldr_imm(w) or is_ldrb(w) or is_ldrh(w) or is_ldr_reg64(w) \
                    or is_ldr_reg32(w) or (w & 0x3B200000) == 0x38000000:
                d = w & 0x1F
                if d == idx_reg:
                    adjust[d] = 0
        base = consts.get(base_reg)
        if base is None or adr_val is None:
            return None
        return {"base": base, "pc": adr_val, "index": idx_reg,
                "adjust": adjust.get(idx_reg), "count": count,
                "how": "ADRP+ADD + LDRSW 相对偏移"}

    def rel32_targets(self, info, cap=512):
        """解 relative-offset 表: 目标 = LDRSW 地址 + int32 表项。返回 (项数, 目标列表)"""
        n = info["count"] or cap
        out = []
        for i in range(min(n, cap)):
            off = self.elf.v2o(info["base"] + i * 4)
            if off is None or off + 4 > len(self.elf.data):
                break
            v = struct.unpack_from("<i", self.elf.data, off)[0]
            out.append((info["pc"] + v) & 0xFFFFFFFFFFFFFFFF)
        return len(out), out

    def flat_resolve(self, start, pc):
        """把"平坦化/跳板"间接跳转的目标化简成表达式, 能定值就给出真实目标。

        为什么需要它: OLLVM 平坦化和"用重定位指针做的长距离 goto"在
        指派发表这一步必然失败(没有 opcode 索引的表), 但后者的目标其实是
        编译期常量 —— `ADRP+ADD; LDR Xt,[Xt,#imm]; ADD Xt,Xt,#delta; BR Xt`,
        其中 [Xt,#imm] 是 .data 里的 R_AARCH64_RELATIVE 槽, 加载后就是代码地址。
        静态能把这种跳转还原成一条直接边, 这一步就是"去平坦化"的最小可用形态:
        能定值的直接给目标, 定不了值的把表达式和未知来源列出来, 不猜。
        返回 {"reg", "expr", "target", "unknowns"}"""
        sym = BlockSym(self, start, pc)
        v = sym.eval()
        k, terms = _sv_terms(v)
        d = {"reg": ((self.elf.u32(pc) or 0) >> 5) & 0x1F,
             "expr": _sv_text(v),
             "target": k if not terms else None,
             "unknowns": _sv_unknowns(v), "candidates": None}
        if terms:
            # 定不了值, 就看能不能压成一个"候选集合"(状态量被掩码限死的情形)
            lo = hi = k
            for sign, x in terms:
                xl, xh = _sv_range(x)
                if sign > 0:
                    lo += xl
                    hi += xh
                else:
                    lo -= xh
                    hi -= xl
            d["range"] = (lo, hi)
            if 0 <= hi - lo <= 256:
                d["candidates"] = [(x & _LIM64) for x in range(lo, hi + 1)]
        return d


    def handler_semantics(self, addr, limit=80, end=None):
        """解码一个 handler, 返回 [(addr, 文本, 类别, 目标)]

        控制流规则(比纯线性across的版本多看一半的语义):
          - 条件分支(bcond/cbz/tbz): 记录目标, 但继续沿 fall-through 走
            (编译器 if/early-exit 的正常形态), 目标标注"未跟进"
          - 无条件 B: 只有"前向且距离 <= 0x400"才跟过去(tail thunk), 否则停
            —— 反向/远距离的 B 基本都是跳回派发块, 跟过去会把整个派发器拖进来
          - BR / BLR / RET: 停
          - cur >= end(下一个 handler 起点) 或越出代码段: 停
        调用(BL)只记录不停止: 提前截断会让所有 handler 退化成 "bl1" 一类。"""
        out = []
        cur = addr
        stop = end if end else addr + 0x800
        seen = set()
        raw_run = 0
        while len(out) < limit and cur < stop:
            if cur in seen:
                break
            seen.add(cur)
            w = self.elf.u32(cur)
            if w is None or not self._in_exec(cur):
                break
            text, kind, tgt = decode_subset(w, cur)
            # 连续 3 条不可解码基本可以判定已经走进内联数据/填充, 就地收尾,
            # 免得把 padding 当成"加密 handler 指令"污染统计
            if kind == "raw":
                raw_run += 1
                if raw_run >= 3:
                    break
            else:
                raw_run = 0
            if kind in ("bcond", "cbz", "tbz"):
                if tgt is not None:
                    text += "   # 目标 0x%X 未跟进" % tgt
                out.append((cur, text, kind, tgt))
                cur += 4
                continue
            if kind == "b":
                out.append((cur, text, kind, tgt))
                if tgt is not None and cur < tgt <= cur + 0x400 and tgt < stop:
                    cur = tgt
                    continue
                break
            out.append((cur, text, kind, tgt))
            if kind in ("br", "blr", "ret"):
                break
            cur += 4
        return out

    def find_callers(self, block, window=0x4000):
        """找调用 VM 函数的 BL 站点(用于定位 opcode 流的来源)
        用预建的 BL 索引 + 二分, 避免每个候选都全量扫一遍"""
        if not self.bl_index:
            return []
        arr = sorted(self.bl_index, key=lambda x: x[1])
        keys = [t for _, t in arr]
        lo = bisect.bisect_left(keys, block - window)
        res = []
        for site, tgt in arr[lo:]:
            if tgt > block:
                break
            res.append((site, tgt))
        return res

    def trace_args(self, site, window=0xC0, depth=4):
        """第 4 步: 回溯 BL 站点前 X0~X3 的装配, 判断字节码流/参数从哪来

        做法: 从 site-4 往回逆序扫, 每个寄存器按"离调用从近到远"记录所有写,
        解析时按序号取(而不是只留最近一次)——因为 `ADRP X0,page` 后紧跟
        `ADD X0,X0,#imm` 时, 最近一次写引用的正是自己的上一次写, 只留一条
        会导致自引用死循环。
        遇到 B/BR/RET/BLR 就停: 那是基本块边界, 再往回的值走的是另一条路径,
        静态无法确定(不做跨块 phi)。条件分支不算边界 —— 它的 fall-through
        仍然直通 BL, 和 handler_semantics 的取舍一致。
        推不出来的实参如实标 "param", 不猜。"""
        defs = defaultdict(list)
        lo = max(site - window, 0)
        a = site - 4
        while a >= lo:
            w = self.elf.u32(a)
            if w is not None:
                for reg in _gpr_dests(w):
                    if reg <= 30:
                        defs[reg].append((a, w))
                if (is_b(w) or is_br(w) or is_pac_br(w) or is_ret(w)
                        or is_blr(w) or is_pac_blr(w) or is_trap(w)):
                    break
                if sum(len(v) for v in defs.values()) >= 64:
                    break
            a -= 4
        return dict((reg, self._resolve_arg(reg, defs, 0, depth))
                    for reg in (0, 1, 2, 3))

    def _resolve_arg(self, reg, defs, idx=0, depth=4, seen=None):
        """把一个寄存器在当前 defs 上下文里化简成 常量/内存/参数
        返回 {"kind": const|mem|param|unknown, "value", "at", "text", "base"}"""
        seen = seen if seen is not None else set()
        arr = defs.get(reg) or []
        if idx >= len(arr):
            return {"kind": "param", "value": None, "at": None, "text": None}
        at, w = arr[idx]
        text, kind, tgt = decode_subset(w, at)
        if depth <= 0 or (reg, idx) in seen:
            return {"kind": "unknown", "value": None, "at": at, "text": text}
        seen.add((reg, idx))
        rn, rm = (w >> 5) & 0x1F, (w >> 16) & 0x1F

        def rec(r, i=0):
            return self._resolve_arg(r, defs, i, depth - 1, seen)

        if kind == "adr":                     # ADR / ADRP
            return {"kind": "const", "value": tgt, "at": at, "text": text}
        if (w & 0x1F000000) == 0x11000000 and not (w >> 29) & 1:
            imm = (w >> 10) & 0xFFF          # ADD/SUB (imm): 基址 + 偏移
            if (w >> 22) & 1:
                imm <<= 12
            base = rec(reg, idx + 1) if rn == reg else rec(rn)
            if base["kind"] == "const" and base["value"] is not None:
                v = base["value"] + (-imm if (w >> 30) & 1 else imm)
                return {"kind": "const", "value": v & 0xFFFFFFFFFFFFFFFF,
                        "at": at, "text": text, "base": base.get("at")}
            if base["kind"] in ("mem", "param", "unknown"):
                return {"kind": base["kind"], "value": base.get("value"),
                        "at": at, "text": text, "base": base.get("at"),
                        "offset": imm}
            return {"kind": "unknown", "value": None, "at": at, "text": text}
        if (w & 0x7F800000) == 0x52800000:   # MOVZ / MOVN (MOVK 需累加, 不猜)
            opc = (w >> 29) & 0x3
            imm = ((w >> 5) & 0xFFFF) << (((w >> 21) & 0x3) * 16)
            if opc == 2:
                return {"kind": "const", "value": imm, "at": at, "text": text}
            if opc == 0:
                return {"kind": "const", "value": (~imm) & 0xFFFFFFFFFFFFFFFF,
                        "at": at, "text": text}
            return {"kind": "unknown", "value": None, "at": at, "text": text}
        if ((w & 0x1F000000) == 0x0A000000 and ((w >> 29) & 0x3) == 2
                and rn == 31):               # MOV Xd, Xm
            inner = rec(reg, idx + 1) if rm == reg else rec(rm)
            if inner["kind"] == "param":
                inner = dict(inner)
                inner.update({"alias": rm, "at": at, "text": text})
            return inner
        if (w & 0x3B000000) == 0x39000000:   # LDR/LDRB/LDRH (无符号偏移)
            opc = (w >> 22) & 3
            if opc not in (1, 2):            # 存操作, 不写数据
                return {"kind": "unknown", "value": None, "at": at, "text": text}
            imm = ((w >> 10) & 0xFFF) << ((w >> 30) & 3)
            base = rec(reg, idx + 1) if rn == reg else rec(rn)
            v = None
            if base["kind"] == "const" and base["value"] is not None:
                v = base["value"] + imm
            return {"kind": "mem", "value": v, "at": at, "text": text,
                    "base": base.get("at"), "offset": imm}
        if (w & 0x3B200000) == 0x38000000:   # LDUR 族
            if ((w >> 22) & 3) not in (1, 2):
                return {"kind": "unknown", "value": None, "at": at, "text": text}
            return self._mem_arg(defs, reg, idx, depth, seen, at, text, rn)
        if (w & 0x3A000000) == 0x28000000:   # LDP
            if not (w >> 22) & 1:
                return {"kind": "unknown", "value": None, "at": at, "text": text}
            return self._mem_arg(defs, reg, idx, depth, seen, at, text, rn)
        return {"kind": "unknown", "value": None, "at": at, "text": text}

    def _mem_arg(self, defs, reg, idx, depth, seen, at, text, rn):
        """LDUR/LDP 的基址化简(偏移不参与运算, 只记录位置)"""
        base = (self._resolve_arg(reg, defs, idx + 1, depth - 1, seen)
                if rn == reg else
                self._resolve_arg(rn, defs, 0, depth - 1, seen))
        v = None
        if base["kind"] == "const" and base["value"] is not None:
            v = base["value"]
        return {"kind": "mem", "value": v, "at": at, "text": text,
                "base": base.get("at")}


# ---------------------------------------------------------------- 去平坦化: 块内符号求值
# 值代数(只做常量折叠, 不猜任何未知量):
#   ("c", 常量)  已知常量(64 位)
#   ("u", 文本)  未知量, 文本就是它的来源, 原样打印给人看
#   (操作, a, b) 没折叠掉的子表达式
_LIM64 = (1 << 64) - 1


def _sv_c(v):
    return ("c", v & _LIM64)


def _sv_u(t):
    return ("u", t)


def _sv_trunc(v, bits):
    """32 位指令的结果只留低 32 位; 未知量原样透传(不去发明掩码)"""
    if v[0] == "c":
        return _sv_c(v[1] & ((1 << bits) - 1))
    return v


def _sv_not(v):
    if v[0] == "c":
        return _sv_c(~v[1])
    if v[0] == "not":
        return v[1]
    return ("not", v)


def _sv_op(op, a, b):
    """带常量折叠的二元运算"""
    if a[0] == "c" and b[0] == "c":
        x, y = a[1], b[1]
        if op == "add":
            return _sv_c(x + y)
        if op == "sub":
            return _sv_c(x - y)
        if op == "mul":
            return _sv_c(x * y)
        if op == "and":
            return _sv_c(x & y)
        if op == "orr":
            return _sv_c(x | y)
        if op == "xor":
            return _sv_c(x ^ y)
        if op == "shl":
            return _sv_c(x << (y & 63))
        if op == "shr":
            return _sv_c(x >> (y & 63))
    if op == "add":
        if b[0] == "c" and not b[1]:
            return a
        if a[0] == "c" and not a[1]:
            return b
        if a[0] == "c" and b[0] != "c":
            a, b = b, a
    elif op == "sub":
        if b[0] == "c" and not b[1]:
            return a
        if a == b:
            return _sv_c(0)
    elif op == "mul":
        if (a[0] == "c" and not a[1]) or (b[0] == "c" and not b[1]):
            return _sv_c(0)
        if b[0] == "c" and b[1] == 1:
            return a
        if a[0] == "c" and a[1] == 1:
            return b
        if a[0] == "c" and b[0] != "c":
            a, b = b, a
    elif op == "and":
        if a[0] == "c" and b[0] != "c":
            a, b = b, a
        if b[0] == "c":
            if b[1] == 0:
                return _sv_c(0)
            if b[1] == _LIM64:
                return a
    elif op == "orr":
        if b[0] == "c" and not b[1]:
            return a
        if a[0] == "c" and not a[1]:
            return b
        if a[0] == "c" and b[0] != "c":
            a, b = b, a
    elif op == "xor":
        if b[0] == "c" and not b[1]:
            return a
        if a[0] == "c" and not a[1]:
            return b
        if a == b:
            return _sv_c(0)
    elif op in ("shl", "shr"):
        if b[0] == "c" and not b[1]:
            return a
    return (op, a, b)


def _sv_terms(v):
    """把 add/sub 链拆成 (常量总和, [(符号, 子表达式)]), 便于打印成
    "0xC8B78 + 0x263 - [X29-0x18]" 这种一眼能对上的式子"""
    acc = [0]
    out = []

    def walk(x, sign):
        if x[0] == "c":
            acc[0] += sign * x[1]
        elif x[0] == "add":
            walk(x[1], sign)
            walk(x[2], sign)
        elif x[0] == "sub":
            walk(x[1], sign)
            walk(x[2], -sign)
        else:
            out.append((sign, x))

    walk(v, 1)
    return acc[0] & _LIM64, out


def _sv_text1(v):
    """单个子表达式(不展开加减链)"""
    if v[0] == "c":
        return "0x%X" % v[1]
    if v[0] == "u":
        return v[1]
    if v[0] == "not":
        return "~%s" % _sv_text1(v[1])
    op = {"add": "+", "sub": "-", "mul": "*", "and": "&", "orr": "|",
          "xor": "^", "shl": "<<", "shr": ">>"}.get(v[0], v[0])
    return "(%s %s %s)" % (_sv_text1(v[1]), op, _sv_text1(v[2]))


def _sv_text(v):
    k, terms = _sv_terms(v)
    if not terms:
        return "0x%X" % k
    parts = ["0x%X" % k] if k else []
    for sign, x in terms:
        t = _sv_text1(x)
        if not parts:
            parts.append(("-" if sign < 0 else "") + t)
        else:
            parts.append((" - " if sign < 0 else " + ") + t)
    return "".join(parts)


def _sv_unknowns(v, out=None):
    out = [] if out is None else out
    if v[0] == "u":
        if v[1] not in out:
            out.append(v[1])
    elif v[0] == "not":
        _sv_unknowns(v[1], out)
    elif len(v) == 3:
        _sv_unknowns(v[1], out)
        _sv_unknowns(v[2], out)
    return out


def _sv_range(v):
    """粗略区间: 只用来判断"这个式子能不能枚举候选目标"。

    关键点: 位运算按常量掩码收紧 —— 样本里正是 `... & 0x7 | 0xB0` 这种写法
    把状态量压进 8 个 case, 区间算术如果不认掩码, 就永远只能报"未定值"。
    其它运算按区间算术, 允许过近似(宁可多给候选, 不假装精确)。"""
    if v[0] == "c":
        return v[1], v[1]
    if v[0] == "u":
        return 0, 0xFFFFFFFF
    if v[0] == "not":
        lo, hi = _sv_range(v[1])
        return (~hi) & _LIM64, (~lo) & _LIM64
    op, a, b = v[0], v[1], v[2]
    la, ha = _sv_range(a)
    lb, hb = _sv_range(b)
    if op == "add":
        return la + lb, ha + hb
    if op == "sub":
        return la - hb, ha - lb
    if op == "mul":
        cands = (la * lb, la * hb, ha * lb, ha * hb)
        return min(cands), max(cands)
    if op == "and":
        if b[0] == "c":
            return la & b[1], ha & b[1]
        if a[0] == "c":
            return lb & a[1], hb & a[1]
        return 0, min(ha, hb)
    if op == "orr":
        if b[0] == "c":
            return la | b[1], ha | b[1]
        if a[0] == "c":
            return lb | a[1], hb | a[1]
        return min(la, lb), ha | hb
    if op == "xor":
        if b[0] == "c":
            x, y = la ^ b[1], ha ^ b[1]
            return min(x, y), max(x, y)
        if a[0] == "c":
            x, y = lb ^ a[1], hb ^ a[1]
            return min(x, y), max(x, y)
        return 0, ha | hb
    if op == "shl" and b[0] == "c":
        return la << b[1], ha << b[1]
    if op == "shr" and b[0] == "c":
        return la >> b[1], ha >> b[1]
    return 0, _LIM64


def _off_txt(v):
    if not v:
        return ""
    return ("+0x%X" % v) if v > 0 else ("-0x%X" % -v)


class BlockSym(object):
    """基本块内的前向符号求值, 专门回答"这条 BR 到底跳去哪"。

    和 handler_semantics 那种逐条打印不同, 这里要把值算出来:
      ADRP/ADR、MOVZ/MOVN/MOVK、ADD/SUB、MADD、AND/ORR、UBFX/LSR 做常量折叠;
      .data 里的指针槽按 R_AARCH64_RELATIVE 取"加载后"的值 —— 这是能把
      `ADRP+ADD ; LDR Xt,[全局,#imm] ; ADD Xt,#delta ; BR Xt` 还原成常量目标的关键;
      栈槽按 (基址, 偏移) 记账, SP 与 X29 混杂寻址靠函数序言的帧大小折算,
      同块内先 STR 后 LDR 能接上(状态变量就是这种形态)。
      真未知(入参寄存器、调用返回、条件选择)记 "u" 并保留来源文本, 让人看到
      "缺哪个值", 而不是被一个假目标骗过去。
    """

    def __init__(self, sc, start, pc):
        self.elf = sc.elf
        self.start = start
        self.pc = pc
        self.regs = {}
        self.mem = {}
        self.frame = self._frame()

    def _frame(self):
        """函数序言里的 `ADD X29, SP, #imm`; 找不到就返回 None。
        先往回找(块在函数中间), 块本身就以序言开头时再在块内找 ——
        sgmain 的派发块经常就是一个函数的入口块。"""
        cur = self.start - 4
        for _ in range(0x800 // 4):
            w = self.elf.u32(cur)
            if w is None:
                break
            if (w & 0xFFC003FF) == 0x910003FD:
                imm = (w >> 10) & 0xFFF
                if (w >> 22) & 1:
                    imm <<= 12
                return imm
            cur -= 4
        cur = self.start
        while cur <= self.pc:
            w = self.elf.u32(cur)
            if w is None:
                break
            if (w & 0xFFC003FF) == 0x910003FD:
                imm = (w >> 10) & 0xFFF
                if (w >> 22) & 1:
                    imm <<= 12
                return imm
            cur += 4
        return None

    def _mk_slot(self, base_name, off):
        """SP 与 X29 混用的槽统一折算到 X29 上记账; 偏移按有符号解释"""
        off = _sx(off & 0xFFFFFFFFFFFFFFFF, 64)
        if base_name == "SP" and self.frame is not None:
            off -= self.frame
            base_name = "X29"
        return (base_name, off), "%s%s" % (base_name, _off_txt(off))

    def _slot(self, rn, imm):
        if rn == 29:
            return self._mk_slot("X29", imm)
        if rn == 31:
            return self._mk_slot("SP", imm)
        base = self.regs.get(rn)
        if base is None:
            return None, None
        if base[0] == "u" and base[1] in ("SP", "X29"):
            return self._mk_slot(base[1], imm)
        k, terms = _sv_terms(base)
        if len(terms) == 1 and terms[0][1][0] == "u" \
                and terms[0][1][1] in ("SP", "X29"):
            return self._mk_slot(terms[0][1][1], k + imm)
        return None, None

    def reg(self, i):
        if i == 31:
            return _sv_c(0)               # XZR; SP 只在寻址里, 见 _slot
        v = self.regs.get(i)
        return v if v is not None else _sv_u("X%d" % i)

    def _read(self, va, n, signed=False):
        if n == 8 and va in self.elf.relocs:
            return _sv_c(self.elf.relocs[va])
        off = self.elf.v2o(va)
        if off is None or off + n > len(self.elf.data):
            return _sv_u("mem[0x%X]" % va)
        return _sv_c(int.from_bytes(self.elf.data[off:off + n], "little",
                                    signed=signed))

    def _load(self, rd, rn, imm, nbytes, signed=False):
        key, txt = self._slot(rn, imm)
        if key is not None:
            v = self.mem.get(key)
            if v is None:
                v = _sv_u("[%s]" % txt)
            elif nbytes < 8:
                v = _sv_trunc(v, nbytes * 8)
            self.regs[rd] = v
            return
        base = self.regs.get(rn)
        if base is not None and base[0] == "c":
            v = self._read((base[1] + imm) & _LIM64, nbytes, signed)
            if nbytes < 8:
                v = _sv_trunc(v, nbytes * 8)
            self.regs[rd] = v
            return
        if base is None or rn in (29, 31):
            self.regs[rd] = _sv_u("[X%d%s]" % (rn, _off_txt(imm)))
        else:
            self.regs[rd] = _sv_u("[%s%s]" % (_sv_text1(base), _off_txt(imm)))

    def _store(self, rn, rt, imm, nbytes):
        key, _txt = self._slot(rn, imm)
        if key is None:
            return
        v = self.reg(rt)
        self.mem[key] = _sv_trunc(v, nbytes * 8) if nbytes < 8 else v

    def eval(self, limit=400):
        cur = self.start
        while cur <= self.pc and limit > 0:
            w = self.elf.u32(cur)
            if w is None:
                break
            try:
                self.step(cur, w)
            except (IndexError, KeyError, TypeError):
                pass
            cur += 4
            limit -= 1
        return self.reg(((self.elf.u32(self.pc) or 0) >> 5) & 0x1F)

    def step(self, cur, w):
        rd, rn = w & 0x1F, (w >> 5) & 0x1F
        # ADR / ADRP
        if (w & 0x9F000000) in (0x10000000, 0x90000000):
            self.regs[rd] = _sv_c(decode_subset(w, cur)[2])
            return
        # 分支: 调用会毁掉 X0~X18; 其它分支不影响本块内的值
        if is_bl(w) or is_blr(w) or is_pac_blr(w):
            for i in range(19):
                self.regs[i] = _sv_u("X%d(调用返回)" % i)
            return
        if is_terminator(w):
            return
        # LDR 字面量(LDRSW 是淘宝样本藏常量的手法: 常量就写在字面量池里)
        if (w & 0xFF000000) in (0x18000000, 0x58000000, 0x98000000):
            kindw = w & 0xFF000000
            nbytes = 8 if kindw == 0x58000000 else 4      # LDRSW 只读 4 字节
            va = cur + _sx((w >> 5) & 0x7FFFF, 19) * 4
            v = self._read(va, nbytes, signed=(kindw == 0x98000000))
            self.regs[rd] = v if nbytes == 8 else _sv_trunc(v, 32)
            return
        # LDR/STR (无符号偏移)
        if (w & 0x3B000000) == 0x39000000:
            size = (w >> 30) & 0x3
            opc = (w >> 22) & 0x3
            imm = ((w >> 10) & 0xFFF) << size
            if opc in (1, 2):
                self._load(rd, rn, imm, 1 << size, signed=(opc == 2))
            elif opc == 0:
                self._store(rn, rd, imm, 1 << size)
            return
        # LDUR/STUR 族(非 scaled, 栈上状态槽最常见的形态)
        if (w & 0x3B200000) == 0x38000000:
            size = (w >> 30) & 0x3
            opc = (w >> 22) & 0x3
            imm = _sx((w >> 12) & 0x1FF, 9)
            if (w >> 10) & 0x3:                 # 前/后变址写回, 只用偏移
                pass
            if opc in (1, 2):
                self._load(rd, rn, imm, 1 << size, signed=(opc == 2))
            elif opc == 0:
                self._store(rn, rd, imm, 1 << size)
            return
        # 索引跳表读: LDR Xt,[Xn,Xm,LSL#3] / LDR Wt,[Xn,Xm,LSL#2]
        if (w & 0xFFE00C00) in (0xF8600800, 0xB8600800):
            nbytes = 8 if (w & 0xFFE00C00) == 0xF8600800 else 4
            base = self.reg(rn)
            idx = self.reg((w >> 16) & 0x1F)
            if base[0] == "c" and idx[0] == "c":
                self.regs[rd] = self._read((base[1] + (idx[1] * nbytes)) & _LIM64,
                                           nbytes)
            else:
                self.regs[rd] = _sv_u("表[%s + %s*%d]" % (_sv_text1(base),
                                                         _sv_text1(idx), nbytes))
            return
        # LDP / STP
        if (w & 0x3A000000) == 0x28000000:
            sf2 = (w >> 31) & 1
            nbytes = 8 if sf2 else 4
            imm = _sx((w >> 15) & 0x7F, 7) * nbytes
            if (w >> 22) & 1:
                self._load(rd, rn, imm, nbytes)
                self._load((w >> 10) & 0x1F, rn, imm + nbytes, nbytes)
            else:
                self._store(rn, rd, imm, nbytes)
                self._store(rn, (w >> 10) & 0x1F, imm + nbytes, nbytes)
            return
        # MOVZ / MOVN / MOVK(掩码要保留 bit31, 用 0x1F800000)
        if (w & 0x1F800000) == 0x12800000:
            opc = (w >> 29) & 0x3
            sh = ((w >> 21) & 0x3) * 16
            imm = ((w >> 5) & 0xFFFF) << sh
            if not (w >> 31) & 1:
                imm &= 0xFFFFFFFF
            if opc == 2:
                self.regs[rd] = _sv_c(imm)
            elif opc == 0:
                # MOVN: 32 位指令只能取反低 32 位, 否则 -1 会变成 0xFFFFFFFFFFFFFFFF
                self.regs[rd] = _sv_c((~imm) & (0xFFFFFFFF if not (w >> 31) & 1
                                                else _LIM64))
            else:                                # MOVK: 需要上次的值才拼得出来
                old = self.regs.get(rd)
                if old is not None and old[0] == "c":
                    keep = ~(0xFFFF << sh) & _LIM64
                    self.regs[rd] = _sv_c((old[1] & keep) | imm)
                else:
                    self.regs[rd] = _sv_u("MOVK")
            return
        # ADD/SUB (立即数)
        if (w & 0x1F000000) == 0x11000000:
            if (w >> 29) & 1:
                return                           # CMP/CMN/TST: 只写标志位
            imm = (w >> 10) & 0xFFF
            if (w >> 22) & 1:
                imm <<= 12
            a = _sv_u("SP") if rn == 31 else self.reg(rn)
            v = _sv_op("sub" if (w >> 30) & 1 else "add", a, _sv_c(imm))
            self.regs[rd] = v if (w >> 31) & 1 else _sv_trunc(v, 32)
            return
        # ADD/SUB (寄存器, 可带移位)
        if (w & 0x1F200000) == 0x0B000000:
            if (w >> 29) & 1:
                return
            b = self.reg((w >> 16) & 0x1F)
            sh = (w >> 10) & 0x3F
            if sh:
                b = _sv_op("shl", b, _sv_c(sh))
            a = _sv_u("SP") if rn == 31 else self.reg(rn)
            v = _sv_op("sub" if (w >> 30) & 1 else "add", a, b)
            self.regs[rd] = v if (w >> 31) & 1 else _sv_trunc(v, 32)
            return
        # 逻辑(寄存器)
        if (w & 0x1F000000) == 0x0A000000:
            opc = (w >> 29) & 0x3
            b = self.reg((w >> 16) & 0x1F)
            a = self.reg(rn)
            if opc == 0:
                v = _sv_op("and", a, b)
            elif opc == 1:
                v = _sv_op("and", a, _sv_not(b))
            elif opc == 2:
                v = _sv_op("orr", a, b)
            else:
                v = _sv_op("orr", a, _sv_not(b))
            self.regs[rd] = v if (w >> 31) & 1 else _sv_trunc(v, 32)
            return
        # 逻辑(立即数)
        if (w & 0x1F800000) == 0x12000000:
            opc = (w >> 29) & 0x3
            m = and_mask_value(w)
            if m is None:
                self.regs[rd] = _sv_u("位掩码指令")
                return
            a = self.reg(rn)
            if opc == 0:
                v = _sv_op("and", a, _sv_c(m))
            elif opc == 1:
                v = _sv_op("orr", a, _sv_c(m))
            elif opc == 2:
                v = _sv_op("xor", a, _sv_c(m))
            else:
                v = _sv_op("and", a, _sv_c(m))
            self.regs[rd] = v if (w >> 31) & 1 else _sv_trunc(v, 32)
            return
        # UBFM / SBFM: 统一按 UBFM 语义 ROR(src, immr) & (2^(imms+1)-1)
        # 这样 UBFX / LSR / LSL / UBFIZ 都能算, 不会漏掉 LSL(淘宝样本用它做 <<1)
        if (w & 0x7F800000) in (0x53000000, 0x13000000):
            immr, imms = (w >> 16) & 0x3F, (w >> 10) & 0x3F
            width = 64 if (w >> 31) & 1 else 32
            a = self.reg(rn)
            mask = (1 << (imms + 1)) - 1
            if immr == 0 and imms + 1 == width:
                v = a
            elif immr == 0:
                v = _sv_op("and", a, _sv_c(mask))
            elif imms + 1 == width:
                v = _sv_op("shr", a, _sv_c(immr))
            else:
                v = _sv_op("shr", a, _sv_c(immr))
                if imms >= immr:
                    v = _sv_op("and", v, _sv_c(mask))
                else:
                    shift = width - immr
                    v = _sv_op("shl", a, _sv_c(shift))
                    v = _sv_op("and", v, _sv_c(mask << shift))
            self.regs[rd] = v
            return
        # MADD / MSUB / MUL(索引 * 表项宽度 + 基址就是这个形态)
        if (w & 0x1F000000) == 0x1B000000:
            p = _sv_op("mul", self.reg(rn), self.reg((w >> 16) & 0x1F))
            ra = (w >> 10) & 0x1F
            c = _sv_c(0) if ra == 31 else self.reg(ra)
            v = _sv_op("sub" if (w >> 15) & 1 else "add", c, p)
            self.regs[rd] = v if (w >> 31) & 1 else _sv_trunc(v, 32)
            return
        # CSEL 族: 两支相同才算得出来, 否则不知道选了哪支
        if (w & 0x1FE00000) == 0x1A800000:
            a, b = self.reg(rn), self.reg((w >> 16) & 0x1F)
            self.regs[rd] = a if a == b else _sv_u("条件选择(CSEL)")
            return
        # MRS: 系统寄存器
        if (w & 0xFFD00000) == 0xD5100000:
            self.regs[rd] = _sv_u("系统寄存器")
            return
        # 其余: 写到的寄存器一律记未知, 不猜
        for d in _gpr_dests(w):
            if d <= 30:
                self.regs[d] = _sv_u("指令 0x%X" % w)


REG_TOK = re.compile(r"\b(?:[XW](\d+)|(SP|WSP)|(XZR|WZR))\b")
IMM_TOK = re.compile(r"#-?(?:0x[0-9A-Fa-f]+|\d+)")
ADDR_TOK = re.compile(r"0x[0-9A-Fa-f]+")


def _template(insns):
    """把 handler 归一成"指令模板"
    寄存器按出现顺序重命名 v0/v1..., 立即数变 #i, 跳转目标变 @t。
    原来按"kind+计数"做签名, 46 个族对 48 个 handler, 等于没分族;
    归一化之后, 只差常量和寄存器编号的 handler 会落到同一模板, 分族才有意义。"""
    vmap = {}

    def reg_sub(m):
        if m.group(2):
            return "sp"
        if m.group(3):
            return "zr"
        idx = m.group(1)
        if idx not in vmap:
            vmap[idx] = "v%d" % len(vmap)
        return vmap[idx]

    parts = []
    for _, text, _kind, _tgt in insns:
        t = text.split("   #")[0].strip()
        if t.startswith(".word"):
            parts.append(".word")
            continue
        t = REG_TOK.sub(reg_sub, t)
        t = IMM_TOK.sub("#i", t)
        t = ADDR_TOK.sub("@t", t)
        parts.append(t)
    # 再把"连续重复的同一条"压成 模板 ×n: 同一个 handler 里连环 BL/连环 LDR
    # 的次数差异不该让它分裂成两个族
    res = []
    for p in parts:
        if res and res[-1][0] == p:
            res[-1][1] += 1
        else:
            res.append([p, 1])
    return " ; ".join(("%s ×%d" % (p, n)) if n > 1 else p for p, n in res)


def _roles(insns):
    """handler 的"角色"标签, 比指令模板粗一档, 用于一眼判断它干什么"""
    kinds = set(k for _, _, k, _ in insns)
    out = []
    if kinds & {"br", "b"}:
        out.append("派发")
    if kinds & {"bcond", "cbz", "tbz"}:
        out.append("条件")
    if kinds & {"bl", "blr"}:
        out.append("调运行时")
    if "store" in kinds:
        out.append("写VM栈")
    if "load" in kinds:
        out.append("读VM栈")
    if kinds & {"alu", "movz", "csel", "cmp"}:
        out.append("算术")
    return out or ["未分类"]


def _table_check(sc, vals):
    """校验读出来的表项是不是"handler 地址表":
    真表的每一项都是 4 字节对齐的代码地址。定位错表时读到的会是偏移/加密数据,
    对齐率极低, 这种情况必须当场否掉, 否则会输出一堆假 handler。"""
    nz = [v for v in vals if v]
    if not nz:
        return "empty", []
    ok = [v for v in nz if v % 4 == 0 and sc._in_exec(v)]
    if len(ok) * 4 < len(nz) * 3:
        return "insane", ok
    return "ok", ok


def _table_count(sc, table, mask, sub, size, delta):
    """表项数: 有 opcode 掩码就按掩码; 没有(MADD 索引形态)就按连续有效项截断"""
    if mask:
        return min(mask + 1, 4096)
    return min(sc.table_span(table, sub, size, delta) or 64, 4096)


def _table_handlers(sc, c, sub=0):
    table, mask, size, _how, delta = sc.find_table(c["block"], c["br"])
    if table is None:
        return None, None, None
    count = _table_count(sc, table, mask, sub, size, delta)
    vals = sc.read_table(table, count, sub, size, delta)
    state, ok = _table_check(sc, vals)
    if state != "ok":
        return table, count, None
    return table, count, sorted(set(ok))


def _print_semantics(sc, c, sub=0, limit=18, show_body=8):
    """第 3 步: handler 指令模板分族 + 角色统计 + 不可解码率
    不可解码率高说明 handler 体被加密/压扁成数据, 静态语义翻译到此为止,
    不能再往下猜语义。"""
    table, count, uniq = _table_handlers(sc, c, sub)
    if not uniq:
        print("      [语义] 无表或表项无效, 跳过")
        return
    fam = {}
    role_cnt = defaultdict(int)
    total_insn = total_raw = 0
    for i, h in enumerate(uniq):
        nxt = uniq[i + 1] if i + 1 < len(uniq) else None
        insns = sc.handler_semantics(h, end=nxt)
        raw = sum(1 for _, _, k, _ in insns if k == "raw")
        total_insn += len(insns)
        total_raw += raw
        roles = _roles(insns)
        for r in roles:
            role_cnt[r] += 1
        fam.setdefault(_template(insns), []).append((h, insns, raw, roles))
    print("      [语义] %d 个 handler -> %d 个指令模板族, 解码 %d 条, 不可解码 %d 条 (%.1f%%)"
          % (len(uniq), len(fam), total_insn, total_raw,
             100.0 * total_raw / total_insn if total_insn else 0.0))
    print("      [角色] %s"
          % "  ".join("%s=%d" % (k, v)
                      for k, v in sorted(role_cnt.items(), key=lambda kv: -kv[1])))
    order = sorted(fam.items(), key=lambda kv: (-len(kv[1]), kv[1][0][0]))
    for i, (tpl, members) in enumerate(order):
        h, insns, raw, roles = members[0]
        ratio = 100.0 * raw / len(insns) if insns else 0.0
        flag = "  [!]疑似加密handler" if ratio >= 50.0 else ""
        print("        模板族 成员=%-2d 代表=0x%X 角色=%s 不可解码=%.0f%%%s"
              % (len(members), h, "+".join(roles), ratio, flag))
        show = tpl if len(tpl) <= 150 else tpl[:147] + "..."
        print("          模板: %s" % show)
        if i < show_body:
            for a, text, kind, tgt in insns[:limit]:
                print("          0x%-8X  %s" % (a, text))
            if len(insns) > limit:
                print("          ... %d 条省略" % (len(insns) - limit))
        if len(members) > 1:
            print("          同模板其它: %s"
                  % ", ".join("0x%X" % m[0] for m in members[1:8]))
    if total_insn and total_raw * 2 >= total_insn:
        print("      [!] 整体不可解码率 >=50%%, 该 VM 的 handler 体不可静态翻译, "
              "请改用动态 trace + 指令级执行记录")


def _addr_class(sc, v):
    """常量地址的归属: code / data / bss / embedded / None
    embedded = 落在可执行段里、但不在任何代码区间内 —— VMP 常把字节码流
    塞进 .text 的填充区/对齐空洞, 这类地址既不是"代码"也不是"数据段"。
    v < 0x1000 一律不算地址: MOVZ 出来的 0x4/0x10/0x2B 是长度或标志,
    加固 so 没有 section header 时, _in_exec 会退化成"任意 X 段",
    不排除小立即数就会把它们标成"代码段"。"""
    if v < 0x1000:
        return None
    if v % 4 == 0 and sc._in_exec(v):
        return "code"
    if sc._is_data(v):
        return "data"
    for va, _off, fsz, msz, fl in sc.elf.loads:
        if fl & PF_X:
            continue
        if va + fsz <= v < va + msz:      # 超出行文件范围 = .bss
            return "bss"
    if sc._seg_of(v)[0] is not None:
        return "embedded"
    return None


ADDR_CLASS_TXT = {"data": "  -> 数据段",
                  "bss": "  -> 数据段(.bss, 运行时才填入)",
                  "code": "  -> 代码段",
                  "embedded": "  -> 可执行段内非代码区(疑似内嵌字节码/数据)"}

# BR 目标寄存器的来历 -> 人话。只有"跳表"才具备 opcode -> handler 分派能力
JUMP_SRC_TXT = {"跳表": "寄存器索引的跳表 LDR Xt,[Xn,Xm,LSL#3] (opcode -> handler)",
                "内存指针": "内存里的指针/状态量 + 常量偏移 (OLLVM 平坦化形态)",
                "常量": "固定常量地址 (跳板/switch 展开)",
                "未知": "回溯不到定义(来自调用者或更上层)"}


def _arg_line(sc, reg, a):
    """把一个实参渲染成一行说明(常量会标出归属: 代码/数据/可执行段内非代码区)"""
    kind = a["kind"]
    if kind == "const" and a.get("value") is not None:
        v = a["value"]
        where = ADDR_CLASS_TXT.get(_addr_class(sc, v), "")
        if not where and sc.elf.v2o(v) is None:
            where = "  -> 不在文件映射内"
        src = ("  (基址 @0x%X)" % a["base"]) if a.get("base") else ""
        return "X%-2d = 0x%-10X %s%s%s" % (reg, v, a.get("text") or "", where, src)
    if kind == "mem":
        if a.get("value") is not None:
            return "X%-2d = [0x%X]  %s" % (reg, a["value"], a.get("text") or "")
        return "X%-2d = %s  (基址来自 VM 上下文)" % (reg, a.get("text") or "")
    if kind == "param" and a.get("alias") is not None:
        return "X%-2d = X%d  (%s, 来自调用者)" % (reg, a["alias"],
                                                 a.get("text") or "")
    return None


def _stream_stride(data):
    """找"定长指令流"的周期: 若按 N 字节分组后有多列是常量/近常量,
    说明这是结构化的指令流(VM 字节码常是 4 字节一条: 1 opcode + 3 字节操作数),
    而不是随机数或字符串。返回 (N, 常数列数, 总列数) 或 None。"""
    for n in (2, 3, 4, 5, 6, 8):
        cols = [set(data[i::n]) for i in range(n)]
        cols = [c for c in cols if c]
        if not cols:
            continue
        fixed = sum(1 for c in cols if len(c) <= 2)
        if fixed >= 2 and fixed * 2 >= len(cols):
            return (n, fixed, len(cols))
    return None


def _stream_kind(data, length=None):
    """粗判一段数据的形态。只做"全零/可打印/周期性/值域/熵", 不下语义结论。"""
    if not data:
        return "不可读"
    if not any(data):
        return "全 0(运行时才填充)"
    if all(32 <= b < 127 or b in (9, 10, 13) for b in data):
        return "可打印(字符串/参数)"
    st = _stream_stride(data)
    if st:
        return "疑似定长指令流(周期 %d 字节, %d/%d 列为常量)" % st
    if max(data) <= 0x40:
        return "值域窄(<=0x40, 像 opcode 流)"
    ent = 0.0
    for c in set(data):
        p = float(data.count(c)) / len(data)
        ent -= p * math.log(p, 2)
    if ent >= 6.5:
        return "高熵(%.2f bit/B, 像加密或压缩)" % ent
    return "混合数据(字节 %d 种)" % len(set(data))


def _bytecode_candidate(sc, args):
    """从 X0~X3 里挑出"指向数据段/可执行段内嵌区 的常量 + 小整数长度"
    静态能确定的只有: 某个实参是常量且落在数据区, 另一个实参是小整数。
    谁是字节码、谁是长度仍是假设, 所以同时给出数据形态让使用者自己判。
    可执行段内的内嵌区优先 —— 本样本的字节码流就在那里(0x53020)。"""
    ptrs, lens = [], []
    for reg in sorted(args):
        a = args[reg]
        if a["kind"] != "const" or a.get("value") is None:
            continue
        v = a["value"]
        cls = _addr_class(sc, v)
        if cls in ("data", "embedded", "bss") and v >= 0x1000:
            ptrs.append((reg, v, cls))
        elif 0 < v <= 0x10000:
            lens.append((reg, v))
    if not ptrs:
        return None
    ptrs.sort(key=lambda x: 0 if x[2] == "embedded" else 1)
    reg, va, cls = ptrs[0]
    off = sc.elf.v2o(va)
    data = sc.elf.data[off:off + 32] if off is not None else b""
    length = lens[0][1] if lens else None
    return {"reg": reg, "addr": va, "cls": cls, "preview": data.hex(),
            "len_reg": lens[0][0] if lens else None, "length": length,
            "kind": _stream_kind(data, length)}



def _arg_bucket(sc, a):
    """把一个实参归到一个统计桶里(用于全量调用点的来源分布)"""
    if a["kind"] == "const" and a.get("value") is not None:
        cls = _addr_class(sc, a["value"])
        return {"data": "常量(数据段)", "bss": "常量(.bss)",
                "embedded": "常量(可执行段内嵌)",
                "code": "常量(代码地址)"}.get(cls, "常量(其它)")
    if a["kind"] == "mem":
        return "内存(静态地址)" if a.get("value") is not None else "内存(基址来自上下文)"
    if a["kind"] == "param":
        return "来自调用者(寄存器传递)" if a.get("alias") is not None else "来自调用者"
    return "未解析"


def _print_callers(sc, c, limit=6):
    """第 4 步: 找调用点, 回溯实参装配, 定位字节码流/参数表
    原版只在前 0x40 字节里抓 ADRP 标"疑似", 说明不了"哪个参数是字节码、多长",
    而且 ADRL 出来的 pthread rwlock 也会被误标成 opcode 流。
    现在按 def-use 回溯 X0~X3, 并对全部调用点做来源统计:
    如果没有任何调用点把"常量数据段地址"传给入口, 就说明字节码流是运行时
    构造的(存在 VM 上下文/堆里), 静态只能到此为止 —— 这个结论比猜一个地址有用。"""
    callers = sc.find_callers(c["block"])
    print("      [调用点] 按 BL 目标覆盖派发块, 找到 %d 处" % len(callers))
    out, stats, hits = [], defaultdict(lambda: defaultdict(int)), []
    for site, tgt in callers:
        args = sc.trace_args(site)
        item = {"site": site, "target": tgt,
                "args": dict((str(k), v) for k, v in args.items())}
        for reg in sorted(args):
            stats[reg][_arg_bucket(sc, args[reg])] += 1
        bc = _bytecode_candidate(sc, args)
        if bc:
            item["bytecode"] = bc
            hits.append((site, tgt, args, bc, item))
        out.append(item)

    # 明细优先打"带常量数据段实参"的站点: 那才是字节码流的静态候选,
    # 前几个按地址序的站点往往只是"参数转发", 信息量低。
    detail = [h[4] for h in hits[:limit]]
    chosen = set(id(i) for i in detail)
    for item in out:
        if len(detail) >= limit:
            break
        if id(item) not in chosen:
            detail.append(item)
    for item in detail:
        site, tgt = item["site"], item["target"]
        args = dict((int(k), v) for k, v in item["args"].items())
        print("        BL@0x%-8X -> VM入口 0x%X" % (site, tgt))
        lines = [r for r in sorted(args) if _arg_line(sc, r, args[r])]
        for reg in lines:
            print("          " + _arg_line(sc, reg, args[reg]))
        rest = len(args) - len(lines)
        if rest:
            print("          其余 %d 个实参未化简(见下方来源统计)" % rest)
        if "bytecode" in item:
            bc = item["bytecode"]
            where = {"data": "数据段", "bss": "数据段(.bss)",
                     "embedded": "可执行段内嵌区"}.get(bc["cls"], "区域")
            print("          -> X%d 指向%s 0x%X, 前 %d 字节: %s"
                  % (bc["reg"], where, bc["addr"], len(bc["preview"]) // 2,
                     bc["preview"]))
            tail = ""
            if bc["len_reg"] is not None:
                tail = "  长度候选 X%d=0x%X(%d)" % (bc["len_reg"], bc["length"],
                                                   bc["length"])
            print("             形态: %s%s" % (bc["kind"], tail))
    if len(callers) > limit:
        print("        ... 其余 %d 处省略" % (len(callers) - limit))

    if stats:
        print("      [实参来源] %d 个调用点的 X0~X3 分布:" % len(callers))
        for reg in sorted(stats):
            parts = ["%s=%d" % (k, v) for k, v in sorted(stats[reg].items(),
                                                         key=lambda x: -x[1])]
            print("        X%-2d %s" % (reg, "  ".join(parts)))
        if not hits:
            print("      [!] 没有调用点把常量数据地址传给入口: 字节码流不是静态常量,"
                  " 而是运行时构造(VM 上下文/堆)。要拿到它只能动态 dump。")
        else:
            print("      [+] %d 个调用点带 数据段/内嵌区 常量实参, "
                  "是字节码流的静态候选" % len(hits))
    return out


def _opcode_map(sc, c, sub=0):
    """读出 opcode -> handler 映射(与 --detail 同一套判定), 供字节码解码用"""
    table, mask, size, _how, delta = sc.find_table(c["block"], c["br"])
    if table is None:
        return None, None
    count = _table_count(sc, table, mask, sub, size, delta)
    vals = sc.read_table(table, count, sub, size, delta)
    state, _ok = _table_check(sc, vals)
    if state != "ok":
        return None, None
    mp = {}
    for i, v in enumerate(vals):
        if v and v % 4 == 0 and sc._in_exec(v):
            mp[i] = v
    return table, mp


def _stream_addrs(sc, c, limit=64):
    """收集所有"被当实参传进 VM 入口、且落在可执行段内非代码区"的地址
    这些就是字节码流的静态候选(数据段那些是全 0 的上下文, 解不出东西)。"""
    seen, out = set(), []
    for site, _tgt in sc.find_callers(c["block"]):
        args = sc.trace_args(site)
        for reg in sorted(args):
            a = args[reg]
            if a["kind"] != "const" or a.get("value") is None:
                continue
            v = a["value"]
            if v >= 0x1000 and v not in seen and _addr_class(sc, v) == "embedded":
                seen.add(v)
                out.append((site, reg, v))
        if len(out) >= limit:
            break
    return out


STRIDE = 4          # 已由 0x53020 前 44 字节的 0F/2D 交替证实为定长 4 字节


def _grid_ratio(data, opcodes, maxlen=1024):
    """4 字节网格上的命中率 = 该段数据的"干净度"
    高(>=75%) 才是可统计的指令流; 低说明这一段混了非指令数据或加密区,
    它的 opcode 频率不能拿去和别的段混在一起算。"""
    n = min(len(data) - (len(data) % STRIDE), maxlen)
    if n <= 0:
        return 0.0
    hit = sum(1 for i in range(0, n, STRIDE) if data[i] in opcodes)
    return float(hit) / (n // STRIDE)


def _stream_decode(data, opcodes, stride=STRIDE):
    """在给定周期上解码: 统计 opcode 频率, 以及"下一个落点是否也是 opcode"
    接续率高说明这条 opcode 是纯定长; 偏低说明它带变长操作数(或该处边界可疑),
    这比硬猜一个长度可信 —— 静态能确定的只有"边界连续性"。"""
    pos = n = bad = span = 0
    hist, cont = defaultdict(int), defaultdict(int)
    while pos < len(data) and n < 4096:
        if data[pos] not in opcodes:
            bad += 1
            span += 1
            pos += 1
            if span >= 8:
                break
            continue
        span = 0
        hist[data[pos]] += 1
        nxt = pos + stride
        if nxt < len(data) and data[nxt] in opcodes:
            cont[data[pos]] += 1
        n += 1
        pos += stride
    return {"n": n, "bad": bad, "end": pos, "hist": dict(hist),
            "cont": dict(cont)}


def _print_bytecode(sc, c, sub=0, limit=8):
    """第 4 步下半: 解码已定位的字节码流
    产出三样东西: 每段流的规模、opcode 使用频率、每条 opcode 的指令长度。
    这能把静态还原从"结构分析"推到"指令格式", 也是验证 64 项表里
    那些共用同一 handler 的 opcode 到底是兜底还是真用的唯一静态手段。"""
    table, mp = _opcode_map(sc, c, sub)
    if not mp:
        print("      [字节码] 拿不到有效 opcode 表, 跳过")
        return None
    adds = _stream_addrs(sc, c)
    if not adds:
        print("      [字节码] 没有静态可定位的流地址(先看 --callers), 跳过")
        return None
    opcodes = set(mp)
    print("      [字节码] 表 %d 项(@0x%X), 定位到 %d 段流" % (len(mp), table, len(adds)))
    agg, agg_cont = defaultdict(int), defaultdict(int)
    streams, total, total_bad, clean = [], 0, 0, 0
    for site, reg, va in adds[:limit]:
        off = sc.elf.v2o(va)
        if off is None:
            continue
        data = sc.elf.data[off:off + 0x4000]
        ratio = _grid_ratio(data, opcodes)
        ok = ratio >= 0.75                     # 干净到可以参与频率统计
        r = _stream_decode(data, opcodes, STRIDE)
        total += r["n"]
        total_bad += r["bad"]
        if ok:
            clean += 1
            for k, v in r["hist"].items():
                agg[k] += v
            for k, v in r["cont"].items():
                agg_cont[k] += v
        top = sorted(r["hist"].items(), key=lambda x: -x[1])[:5]
        streams.append({"addr": va, "site": site, "reg": reg, "stride": STRIDE,
                        "ratio": round(ratio, 3), "insns": r["n"],
                        "bytes": r["end"], "bad": r["bad"], "clean": ok,
                        "top": [{"op": k, "n": v} for k, v in top]})
        print("        0x%-8X 网格命中%3.0f%% 解 %4d 条/%5d 字节(可疑 %d)%s"
              % (va, ratio * 100, r["n"], r["end"], r["bad"],
                 "" if ok else "  [干净度低, 不计入频率]"))
        print("                 主 opcode: %s"
              % " ".join("%02X×%d" % kv for kv in top))
    if len(adds) > limit:
        print("        ... 其余 %d 段省略" % (len(adds) - limit))
    print("      [统计] %d 段中 %d 段网格命中>=75%%, 只用这些段做频率统计"
          % (min(len(adds), limit), clean))

    used = sorted(agg)
    unused = sorted(set(mp) - set(used))
    print("      [opcode 使用] 共解 %d 条, 表内 %d 个 opcode 出现 %d 个, 未出现 %d 个"
          % (total, len(mp), len(used), len(unused)))
    if unused:
        print("        未出现: %s" % " ".join("%02X" % x for x in unused[:40]))
    print("      [指令频率/边界接续]")
    for k in sorted(used, key=lambda x: -agg[x])[:limit]:
        r_ = float(agg_cont.get(k, 0)) / agg[k] * 100 if agg[k] else 0.0
        print("        %02X  ×%-5d 接续率 %5.1f%%  -> handler 0x%X"
              % (k, agg[k], r_, mp[k]))

    share = defaultdict(list)
    for k, v in mp.items():
        share[v].append(k)
    big = max(share.items(), key=lambda kv: len(kv[1]))
    if len(big[1]) > 1:
        hit = [k for k in big[1] if k in agg]
        print("      [共用 handler] 0x%X 被 %d 个 opcode 指向, 其中 %d 个在流里出现%s"
              % (big[0], len(big[1]), len(hit),
                 (": " + " ".join("%02X" % x for x in hit[:16])) if hit else ""))
    return {"table": table, "streams": streams, "total": total,
            "suspect": total_bad, "used": used, "unused": unused,
            "freq": dict((("%02X" % k), agg[k]) for k in used)}


def _print_trace(sc, c, path, sub=0):
    """第 5 步: 导入动态 trace(每行一个 handler 地址), 与静态结果比对"""
    _, _, uniq = _table_handlers(sc, c, sub)
    if not uniq:
        print("      [trace] 无有效 handler 表, 无法比对")
        return
    known = set(uniq)
    seq = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip().split()[0] if line.strip() else ""
            if not line:
                continue
            try:
                seq.append(int(line, 16) if line.lower().startswith("0x")
                           else int(line, 0))
            except ValueError:
                continue
    if not seq:
        print("      [trace] 文件里没有可解析的地址")
        return
    hit = [v for v in seq if v in known]
    unknown = [v for v in seq if v not in known]
    print("      [trace] 记录 %d 条, 命中静态 handler %d 条 (%.1f%%)"
          % (len(seq), len(hit), 100.0 * len(hit) / len(seq)))
    if unknown:
        print("        [!] %d 条不在静态表内, 示例: %s"
              % (len(unknown), ", ".join("0x%X" % v for v in unknown[:5])))
    seen = set(hit)
    missing = [h for h in uniq if h not in seen]
    print("        handler 覆盖 %d/%d, 未执行 %d 个"
          % (len(seen), len(uniq), len(missing)))
    if missing:
        print("        未执行: %s" % ", ".join("0x%X" % h for h in missing[:10]))


def _print_unflat(sc, c, depth=2):
    """去平坦化: 把"平坦化/跳板"的间接跳转算出目标。

    这一段的定位: 表定位失败(没有 opcode 索引的 handler 表)不等于"没法还原"。
    OLLVM 平坦化和"用 .data 里的重定位指针做长距离 goto"这两种形态, 目标
    其实是编译期常量, 块内符号求值就能落地:
        目标定值 -> 打印真实目标, 并说明它相对 BR 的位置(直通/回边/跨块)
        目标不定 -> 打印表达式和未知量来源, 明确"缺哪个运行时值", 不猜
    定值目标若又是同类间接跳转, 顺着穿透到 depth 层(跳板链)。
    返回结构同时写进 --json, 便于批量统计"还原了多少个"。"""
    pc = c["br"]
    d = sc.flat_resolve(c["block"], pc)
    print("      [去平坦化] BR X%d <= %s" % (d["reg"], d["expr"]))
    if d["target"] is None:
        print("      [未定值] 目标依赖运行时的 %d 个值: %s"
              % (len(d["unknowns"]), ", ".join(d["unknowns"][:6])))
        cand = d.get("candidates")
        rng = d.get("range")
        if cand:
            ok = [x for x in cand if x % 4 == 0 and sc._in_exec(x)]
            print("      [候选] 状态量被掩码压窄: 目标上界区间 0x%X..0x%X, "
                  "其中对齐的代码地址 %d 个" % (rng[0], rng[1], len(ok)))
            for x in ok[:8]:
                k = decode_subset(sc.elf.u32(x), x)[1]
                print("             0x%X  (该处首条: %s)" % (x, k))
            if len(ok) > 8:
                print("             ... 其余 %d 个略" % (len(ok) - 8))
        elif rng and rng[1] - rng[0] <= 0x10000 and rng[0] >= 0:
            print("           => 目标上界区间 0x%X..0x%X (过近似, 不作为定论)"
                  % (rng[0], rng[1]))
        else:
            print("           => 状态量不在本块内定值, 静态到此为止(不猜目标)")
        return d
    chain = []
    cur, seen = d["target"], set()
    for _ in range(depth):
        if cur in seen or cur not in sc.br_sites:
            break
        seen.add(cur)
        nx = sc.flat_resolve(sc.block_start(cur), cur)
        chain.append((cur, nx))
        if nx["target"] is None:
            break
        cur = nx["target"]
    d["chain"] = [(a, b["target"]) for a, b in chain]
    t = d["target"]
    kind = decode_subset(sc.elf.u32(t), t)[1] if sc._in_exec(t) else None
    where = ("代码段, 首条可解码(%s)" % kind if kind and kind != "raw"
             else "代码段, 但该处不可解码" if kind
             else "不在代码段(数据/未映射)")
    if t == pc + 4:
        rel = "正好是 BR 的下一条 -> 等价于直通"
    elif t == c["block"]:
        rel = "回到本块起点 -> 自环"
    elif t < c["block"]:
        rel = "落在本块之前 -> 回边"
    else:
        rel = "落在本块之后 -> 跨块跳转"
    preds = len(sc.flow_preds.get(t, ())) + len(sc.call_preds.get(t, ()))
    print("      [还原] 目标 = 0x%X  (%s; %s; 该地址已有前驱 %d 处)"
          % (t, rel, where, preds))
    if t % 4:
        print("      [!] 目标未按 4 字节对齐, 说明表达式还差一个常量项, "
              "不要直接采信")
    for a, nx in chain:
        if nx["target"] is not None:
            print("          穿透 0x%X -> 0x%X" % (a, nx["target"]))
            d["target"] = nx["target"]
        else:
            print("          穿透 0x%X -> 未定值 (%s)" % (a, nx["expr"]))
            break
    return d


def _print_rel32(sc, c):
    """相对偏移跳表: 表项是 int32 偏移, 目标 = LDRSW 那条指令的地址 + 表项。

    这种表不需要 R_AARCH64_RELATIVE, 所以加固 so 里"指针表全被抹成 0"时它照样能用;
    代价是保护代码可以整表加密, 于是静态只能给出派发方程 + 表位置 + 项数,
    解不出目标时如实说明是"文件里存的是密文", 不猜。"""
    info = c["rel32"]
    n, tgts = sc.rel32_targets(info)
    ok = [t for t in tgts if t % 4 == 0 and sc._in_exec(t)]
    uniq = sorted(set(ok))
    adj = info.get("adjust")
    print("      [相对偏移跳表] 表=0x%X (int32 偏移; 目标 = 0x%X + 表项)"
          % (info["base"], info["pc"]))
    print("      索引 = W%d%s%s"
          % (info["index"],
             ("  = 状态量%+d" % adj) if adj is not None else "",
             ("  项数 = %d (来自块内范围检查)" % info["count"]) if info["count"] else ""))
    print("      表项 %d 项%s, 其中可作代码地址 %d 项(去重后 %d 个落点)"
          % (n, "" if info["count"] else "(上界, 块内没找到范围检查)",
             len(ok), len(uniq)))
    if uniq:
        print("      可还原目标: %s%s"
              % (", ".join("0x%X" % t for t in uniq[:10]),
                 "" if len(uniq) <= 10 else " ... 共 %d 个" % len(uniq)))
    else:
        print("      [!] 表项取不出任何合法代码地址: 该表在加载后由保护代码解密,"
              " 文件里存的是密文 -> 静态到此为止(派发方程已还原)")
    c["rel32_ok"] = len(uniq)
    return {"base": info["base"], "pc": info["pc"], "count": info["count"],
            "index": info["index"], "adjust": adj,
            "targets": [hex(t) for t in uniq]}


def _print_table(sc, c, sub=0):
    """结构还原: 表基址 -> opcode 位宽 -> handler 枚举
    返回值同时用于 --json(opcode 映射是逆向时最直接可用的一列)"""
    table, mask, size, how, delta = sc.find_table(c["block"], c["br"])
    if table is None:
        print("      表: 未识别 (%s)" % how)
        jsrc = c.get("jump_src")
        ug = c.get("unflat") or {}
        if jsrc == "内存指针":
            if ug.get("target") is not None:
                print("      [=] 结论: 该跳转是编译期可定的跨块跳板(目标见上方"
                      " [去平坦化]), 不是 opcode 派发, 本 so 在该点没有 VMP 派发表")
            else:
                print("      [=] 结论: BR 目标来自内存里的指针/状态量, 不是 opcode 索引的"
                      " handler 表")
                print("          => 这是 OLLVM 控制流平坦化(或状态机)的间接跳转, "
                      "本 so 在该点没有 VMP 派发表")
        elif jsrc == "常量":
            print("      [=] 结论: BR 目标是固定常量地址(跳板/switch 展开), "
                  "不是 opcode 派发")
        return {"addr": None, "how": how, "opcodes": {},
                "handlers": [], "bad_handlers": []}
    count = _table_count(sc, table, mask, sub, size, delta)
    vals = sc.read_table(table, count, sub, size, delta)
    state, ok = _table_check(sc, vals)
    print("      表: 0x%X  项数=%d%s  表项=%d字节%s  来源=%s  有效handler=%d"
          % (table, count,
             (" (掩码 0x%X)" % mask) if mask
             else "(默认值, 块内未检测到 opcode 掩码)",
             size, (" 表项修正=%+d" % delta) if delta else "", how, len(ok)))
    opcodes = {("%02X" % i): v for i, v in enumerate(vals)
               if v and v % 4 == 0 and sc._in_exec(v)}
    res = {"addr": table, "count": count, "mask": mask, "entry_size": size,
           "how": how, "opcodes": opcodes, "handlers": [], "bad_handlers": []}
    if state == "empty":
        print("      [!] 表项全为 0: 未解析到 R_AARCH64_RELATIVE 重定位, "
              "或该表由代码在运行时填充")
        return res
    if state == "insane":
        # 表项读出来不像代码地址时, 先看本 so 的重定位本身干不干净:
        # 干净 -> 是基址/掩码算错了; 脏 -> 表项被保护代码加密/污染, 枚举没意义
        htot, hbad = sc.elf.code_ptr_health()
        rate = (100.0 * hbad / htot) if htot else 0.0
        if htot and rate >= 20.0:
            print("      [!] 表项多数不是 4 字节对齐的代码地址; 本 so 的 "
                  "R_AARCH64_RELATIVE 里 %d/%d 条 addend 落在指令边界之外"
                  " (%.1f%%), 即重定位被污染/加密" % (hbad, htot, rate))
            print("          => 这张表是诱饵跳转表: 表项取不出 handler, "
                  "本 so 在该点不是表驱动派发, 改看 [去平坦化] 的结论")
            res["verdict"] = "污染表"
        else:
            print("      [!] 表项多数不是 4 字节对齐的代码地址, 这不是 handler 地址表"
                  "(定位错了, 或表被加密), 已跳过枚举")
            res["verdict"] = "定位存疑"
        res["opcodes"] = {}
        return res
    uniq = sorted(set(ok))
    print("      handler 去重 %d 个, 范围 0x%X ~ 0x%X"
          % (len(uniq), uniq[0], uniq[-1]))
    # 表项地址落在 .text 不代表真的是代码: 有些项指向内联数据/未标记字节。
    # 只判"第一条指令能不能解码"——handler 必须从一条合法指令开始,
    # 用"前 N 条比例"判会把它后面的 padding 也算进来, 产生误报。
    bad = [h for h in uniq
           if decode_subset(sc.elf.u32(h), h)[1] == "raw"]
    if bad:
        print("        可解码 %d 个, 疑似非代码/加密 %d 个: %s"
              % (len(uniq) - len(bad), len(bad),
                 ", ".join("0x%X" % h for h in bad[:8])))
    # opcode -> handler 映射: 逆向时拿它跟字节码对, 比"去重 handler 列表"直接可用
    print("      opcode -> handler:")
    pairs = ["0x%s:0x%X" % (k, v) for k, v in sorted(opcodes.items())]
    for k in range(0, len(pairs), 4):
        print("        " + "  ".join(pairs[k:k + 4]))
    if len(pairs) < count:
        print("        (其余 %d 项为空/非代码地址)" % (count - len(pairs)))
    res["handlers"] = uniq
    res["bad_handlers"] = bad
    for h in uniq[:12]:
        info = sc.handler_info(h)
        if not info:
            continue
        print("        handler 0x%-8X 指令=%-3d 访存=%-2d 调用=%-2d 出口=%s"
              % (info["addr"], info["insns"], info["mem"],
                 info["calls"], info["end"]))
    if len(uniq) > 12:
        print("        ... 其余 %d 个省略" % (len(uniq) - 12))
    return res


def _print_vtbl_verdict(sc, limit=4):
    """把"已判定不是派发器"的站点汇总成明确结论。

    没有这一段时, 一个 so 里根本没有 VMP 和"工具没找到派发器"在输出上长得一样
    (都是"无候选"/"表未识别"), 使用者无法据此判断要不要换动态分析。"""
    d = list(getattr(sc, "dropped", None) or [])
    if not d:
        return False
    NOTE = {
        "虚表调用": "BR 目标是 X16/X17(AAPCS IP0/IP1, 编译器间接调用约定寄存器),"
                    " 块内无取字节码; 即使有索引跳表, 表基址也是从对象头读出的指针"
                    " —— 即 C++ 虚函数/函数指针调用",
        "无派发特征": "只剩块长/回边/被调用次数这类结构证据, 没有取指、比较链或跳表",
    }
    groups = defaultdict(list)
    for r in d:
        groups[r["kind"]].append(r)
    for kind, items in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        items.sort(key=lambda x: -x["indeg"])
        print("[=] 另有 %d 处间接跳转判为 %s(非 VMP):" % (len(items), kind))
        for r in items[:limit]:
            print("      BR@0x%-8X 块起=0x%-8X 入度=%d(跳转%d/调用%d) 评分=%d"
                  % (r["br"], r["block"], r["indeg"], r.get("indeg_br", 0),
                     r.get("indeg_call", 0), r["score"]))
        if len(items) > limit:
            print("      ... 还有 %d 处" % (len(items) - limit))
        if kind in NOTE:
            print("      判据: " + NOTE[kind])
    return True


def _hint_addr(value, field):
    """解析 JSON 里的地址; 外部输入必须显式合法, 不对齐地址绝不进入 CFG/Patch。"""
    if value is None or isinstance(value, bool):
        raise ValueError("%s 不是地址" % field)
    if isinstance(value, int):
        addr = value
    elif isinstance(value, str):
        try:
            addr = int(value, 0)
        except ValueError:
            raise ValueError("%s 不是整数地址: %r" % (field, value))
    else:
        raise ValueError("%s 不是整数地址: %r" % (field, value))
    if addr < 0 or addr % 4:
        raise ValueError("%s 必须是非负且 4 字节对齐的地址: 0x%X" % (field, addr))
    return addr


def load_br_hints(path):
    """读取本工具 --json 的结果, 供切片重建与 OLLVM Patch 使用。

    返回:
        single    BR 地址 -> 唯一已证明目标, 才允许改写成 B/NOP
        multi     BR 地址 -> 目标列表, 用于 CFG 可达性重建
        conflicts 同一 BR 出现互相矛盾的常量目标, 下游必须拒绝 Patch
    相对偏移表和 handler 表只进入 multi; 候选集也只是可能边, 不能提升为 single。"""
    with open(path, "r", encoding="utf-8") as f:
        doc = json.load(f)
    if isinstance(doc, dict):
        if "schema_version" in doc and doc["schema_version"] != SCHEMA_VERSION:
            raise ValueError("不支持的 VMP JSON schema_version: %r" % doc["schema_version"])
        items = doc.get("candidates")
        if items is None and "br" in doc:
            items = [doc]
    else:
        items = doc
    if not isinstance(items, list):
        raise ValueError("VMP JSON 必须是候选数组, 或含 candidates 数组的对象")

    exact = defaultdict(set)
    possible = defaultdict(set)
    for c in items:
        if not isinstance(c, dict) or "br" not in c:
            continue
        br = _hint_addr(c["br"], "br")
        unflat = c.get("unflat") or {}
        if unflat.get("target") is not None:
            exact[br].add(_hint_addr(unflat["target"], "unflat.target"))
        else:
            for value in unflat.get("candidates") or []:
                possible[br].add(_hint_addr(value, "unflat.candidates"))
        rel32 = c.get("rel32") or {}
        for value in rel32.get("targets") or []:
            possible[br].add(_hint_addr(value, "rel32.targets"))
        table = c.get("table") or {}
        for value in table.get("handlers") or []:
            possible[br].add(_hint_addr(value, "table.handlers"))

    single = {}
    multi = {}
    conflicts = []
    for br in sorted(set(exact) | set(possible)):
        targets = exact.get(br, set())
        if len(targets) > 1:
            conflicts.append({"br": br, "targets": sorted(targets)})
            continue
        if len(targets) == 1:
            target = next(iter(targets))
            single[br] = target
            multi[br] = [target]
        elif possible.get(br):
            multi[br] = sorted(possible[br])
    return {"single": single, "multi": multi, "conflicts": conflicts,
            "candidates": len(items)}


def _batch_verdict(path, min_score=4, min_indeg=2, sub=0):
    """批量模式: 对一份 so 只给"还原到哪一步"的结论, 不打印分析过程。

    返回 (等级, 说明)。等级按还原程度从高到低:
        表成立   派发表 + 表项都可用, handler 可直接枚举(结构真还原)
        表污染   派发表定位成立, 但表项是诱饵/加密值, handler 取不出来
        去平坦化 非表驱动: 间接跳转目标算成常量(等价于一条直边)
        候选集   目标被掩码压成有限集合, 已缩小到几个块
        平坦化   只还原出表达式, 缺运行时状态量
        非VMP    明确否定: 虚表调用 / 无派发特征
        无候选   整份 so 没有间接跳转候选
    """
    elf = ElfLite(path)
    sc = VmpScanner(elf)
    cands = sc.scan(min_score, min_indeg)
    if not cands:
        if getattr(sc, "dropped", None):
            kinds = sorted(set(r["kind"] for r in sc.dropped))
            return "非VMP", "否定判定: " + "/".join(kinds)
        return "无候选", "全 so 无间接跳转候选"
    # 结论按证据强度取最好的那个: 能用指针表还原就报指针表, 否则用相对偏移表;
    # "表污染/表加密"只是兜底结论, 不能挡住同一份 so 里真正能还原的那一类。
    weak = None
    for c in cands:
        table, mask, size, how, delta = sc.find_table(c["block"], c["br"])
        if table is None:
            continue
        count = _table_count(sc, table, mask, sub, size, delta)
        vals = sc.read_table(table, count, sub, size, delta)
        state, ok = _table_check(sc, vals)
        if state == "ok":
            return "表成立", ("表=0x%X 项数=%d 掩码=%s 有效handler=%d 来源=%s"
                            % (table, count,
                               ("0x%X" % mask) if mask else "无",
                               len(set(ok)), how))
        if state == "insane" and weak is None:
            htot, hbad = elf.code_ptr_health()
            weak = ("表污染", ("表=0x%X 项数=%d 修正=%+d 但 %d/%d 条 addend "
                               "不在指令边界上" % (table, count, delta, hbad, htot)))
    # 相对偏移跳表(状态机派发): 有派发方程 + 可枚举的 case 目标
    for c in cands:
        rl = c.get("rel32")
        if not rl:
            continue
        n, tgts = sc.rel32_targets(rl)
        ok = sorted(set(t for t in tgts if t % 4 == 0 and sc._in_exec(t)))
        if ok:
            return "表成立", ("相对偏移表=0x%X 项数=%d%s 可还原落点 %d(状态索引 W%d%+d)"
                            % (rl["base"], n, "" if rl["count"] else "(上界)",
                               len(ok), rl["index"], rl["adjust"] or 0))
        if weak is None:
            weak = ("表加密", ("相对偏移表=0x%X 索引=W%d 状态量%+d; 表项是密文, "
                               "派发方程已还原" % (rl["base"], rl["index"],
                                                  rl["adjust"] or 0)))
    for c in cands:
        if c["kind"] == "平坦化跳转":
            d = sc.flat_resolve(c["block"], c["br"])
            if d["target"] is not None:
                return "去平坦化", ("BR@0x%X 目标=0x%X" % (c["br"], d["target"]))
    if weak:
        return weak
    # 没有能定值/定表的, 退到"候选集"
    for c in cands:
        if c["kind"] != "平坦化跳转":
            continue
        d = sc.flat_resolve(c["block"], c["br"])
        ok = [x for x in (d.get("candidates") or [])
              if x % 4 == 0 and sc._in_exec(x)]
        if ok:
            return "候选集", ("BR@0x%X 目标只可能落在 %s"
                            % (c["br"], ", ".join("0x%X" % x for x in ok[:5])))
    c = cands[0]
    d = sc.flat_resolve(c["block"], c["br"]) if c["kind"] == "平坦化跳转" else None
    return "平坦化", ("BR@0x%X 表达式: %s"
                    % (c["br"], (d["expr"][:70] if d else c["kind"])))


_BATCH_ANALYSIS_VERSION = 1
_BATCH_CACHE_VERSION = 1


def _file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _batch_record(path, sha256):
    return {"path": path, "tag": None, "note": "", "status": "error",
            "error": None, "elapsed": 0.0, "sha256": sha256,
            "cached": False}


def _batch_exception_record(path, sha256, exc, elapsed=0.0):
    message = str(exc)
    record = _batch_record(path, sha256)
    record.update({"tag": "出错", "note": (message or type(exc).__name__)[:60],
                   "status": "error", "elapsed": elapsed,
                   "error": {"type": type(exc).__name__, "message": message}})
    return record


def _batch_timeout_record(path, sha256, timeout, elapsed):
    message = "单文件分析超过 %.3f 秒, 已终止对应进程" % timeout
    record = _batch_record(path, sha256)
    record.update({"tag": "超时", "note": message, "status": "timeout",
                   "elapsed": elapsed,
                   "error": {"type": "TimeoutError", "message": message}})
    return record


def _batch_analyze(path, min_score, min_indeg, sub, sha256):
    started = time.monotonic()
    try:
        tag, note = _batch_verdict(path, min_score, min_indeg, sub)
    except Exception as exc:
        return _batch_exception_record(path, sha256, exc,
                                       time.monotonic() - started)
    record = _batch_record(path, sha256)
    record.update({"tag": tag, "note": note, "status": "ok",
                   "elapsed": time.monotonic() - started})
    return record


def _batch_worker(path, min_score, min_indeg, sub, sha256, conn):
    """spawn 子进程入口; 管道只传一条小记录, 不依赖 Queue 后台线程刷盘。"""
    try:
        conn.send(_batch_analyze(path, min_score, min_indeg, sub, sha256))
    finally:
        conn.close()


def _batch_cache_key(sha256, min_score, min_indeg, sub):
    """分析参数或文件内容任一变化, 都必须得到另一份缓存。"""
    return json.dumps({"sha256": sha256, "min_score": min_score,
                       "min_indeg": min_indeg, "sub": sub,
                       "analysis_version": _BATCH_ANALYSIS_VERSION},
                      ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _atomic_write_json(path, doc):
    """同目录临时文件 + replace, 避免中断留下半个 JSON。"""
    path = os.path.abspath(path)
    directory = os.path.dirname(path)
    prefix = "." + os.path.basename(path) + "."
    fd, tmp = tempfile.mkstemp(prefix=prefix, suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _write_batch_cache(path, entries):
    _atomic_write_json(path, {"schema_version": SCHEMA_VERSION,
                              "version": _BATCH_CACHE_VERSION,
                              "entries": entries})


def _load_batch_cache(path):
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        doc = json.load(f)
    if (not isinstance(doc, dict) or doc.get("version") != _BATCH_CACHE_VERSION
            or not isinstance(doc.get("entries"), dict)):
        raise ValueError("不是受支持的 VMP 批量缓存: %s" % path)
    return doc["entries"]


def _run_batch_processes(tasks, min_score, min_indeg, sub, jobs, timeout,
                         on_result, context=None, clock=None, sleeper=None):
    """有界调度; 每个活动项只持有自己的 Process 和 Pipe。"""
    ctx = context or multiprocessing.get_context("spawn")
    clock = clock or time.monotonic
    sleeper = sleeper or time.sleep
    active = []
    next_index = 0

    def close_conn(conn):
        try:
            conn.close()
        except OSError:
            pass

    def finish(state, record):
        close_conn(state["recv"])
        active.remove(state)
        record["elapsed"] = max(0.0, clock() - state["started"])
        on_result(state["task"], record)

    def fail(state, exc):
        proc = state["proc"]
        if proc.is_alive():
            proc.terminate()
        proc.join()
        task = state["task"]
        finish(state, _batch_exception_record(task["path"], task["sha256"], exc))

    try:
        while next_index < len(tasks) or active:
            while next_index < len(tasks) and len(active) < jobs:
                task = tasks[next_index]
                next_index += 1
                recv, send = ctx.Pipe(False)
                proc = ctx.Process(target=_batch_worker,
                                   args=(task["path"], min_score, min_indeg, sub,
                                         task["sha256"], send))
                started = clock()
                try:
                    proc.start()
                except Exception as exc:
                    close_conn(send)
                    close_conn(recv)
                    on_result(task, _batch_exception_record(
                        task["path"], task["sha256"], exc, clock() - started))
                    continue
                close_conn(send)
                active.append({"task": task, "proc": proc, "recv": recv,
                               "started": started})

            progressed = False
            for state in active[:]:
                proc = state["proc"]
                recv = state["recv"]
                task = state["task"]
                try:
                    ready = recv.poll(0)
                except Exception as exc:
                    fail(state, exc)
                    progressed = True
                    continue
                if ready:
                    try:
                        record = recv.recv()
                        if not isinstance(record, dict):
                            raise TypeError("分析进程返回了无效记录")
                    except Exception as exc:
                        fail(state, exc)
                    else:
                        proc.join()
                        finish(state, record)
                    progressed = True
                    continue
                if not proc.is_alive():
                    proc.join()
                    exc = RuntimeError("分析进程异常退出, exitcode=%s" % proc.exitcode)
                    finish(state, _batch_exception_record(
                        task["path"], task["sha256"], exc))
                    progressed = True
                    continue
                elapsed = clock() - state["started"]
                if timeout is not None and elapsed >= timeout:
                    # 终止前再看一次管道, 避免把已经送回结果的进程误判为超时。
                    try:
                        if recv.poll(0):
                            continue
                    except Exception as exc:
                        fail(state, exc)
                        progressed = True
                        continue
                    proc.terminate()
                    proc.join()
                    finish(state, _batch_timeout_record(
                        task["path"], task["sha256"], timeout,
                        max(0.0, clock() - state["started"])))
                    progressed = True
            if active and not progressed:
                sleeper(0.01)
    except BaseException:
        # 缓存/报告写入或键盘中断时, 不留下本批次仍在运行的子进程。
        for state in active:
            try:
                if state["proc"].is_alive():
                    state["proc"].terminate()
                state["proc"].join()
            except Exception:
                pass
            close_conn(state["recv"])
        raise


def _batch(dirpath, min_score=4, min_indeg=2, sub=0, jobs=1, timeout=None,
           cache=None, resume=False, json_path=None):
    """遍历 .so; 支持有界并行、单文件超时、成功结果缓存和断点续跑。"""
    if jobs < 1:
        raise ValueError("jobs 必须大于等于 1")
    if timeout is not None and timeout <= 0:
        raise ValueError("timeout 必须大于 0")
    if resume and not cache:
        raise ValueError("resume 必须搭配 cache")

    files = []
    for root, _dirs, fs in os.walk(dirpath):
        for f in fs:
            if f.endswith(".so"):
                files.append(os.path.join(root, f))
    files.sort()

    entries = _load_batch_cache(cache) if cache and resume else {}
    pending = []
    by_index = {}

    def emit(task, record):
        by_index[task["index"]] = record
        key = task.get("cache_key")
        if cache and key and record.get("status") == "ok":
            saved = dict(record)
            saved["cached"] = False
            entries[key] = saved
            # 每完成一个新文件立即落盘, 中断后才能真正断点续跑。
            _write_batch_cache(cache, entries)
        rel = os.path.relpath(record["path"], dirpath)
        print("%-54s %-8s %s" % (rel[-54:], record["tag"], record["note"]))

    for index, path in enumerate(files):
        task = {"index": index, "path": path, "sha256": None,
                "cache_key": None}
        started = time.monotonic()
        try:
            task["sha256"] = _file_sha256(path)
        except Exception as exc:
            emit(task, _batch_exception_record(path, None, exc,
                                               time.monotonic() - started))
            continue
        key = _batch_cache_key(task["sha256"], min_score, min_indeg, sub)
        cached = entries.get(key) if resume else None
        if isinstance(cached, dict) and cached.get("status") == "ok":
            record = dict(cached)
            record.update({"path": path, "sha256": task["sha256"],
                           "cached": True})
            emit(task, record)
            continue
        task["cache_key"] = key
        pending.append(task)

    if jobs == 1 and timeout is None:
        for task in pending:
            emit(task, _batch_analyze(task["path"], min_score, min_indeg, sub,
                                      task["sha256"]))
    else:
        _run_batch_processes(pending, min_score, min_indeg, sub, jobs, timeout,
                             emit)

    records = [by_index[i] for i in range(len(files))]
    if cache:
        _write_batch_cache(cache, entries)

    order = ["表成立", "表加密", "表污染", "去平坦化", "候选集", "平坦化", "非VMP", "无候选"]
    stat = defaultdict(int)
    for record in records:
        stat[record["tag"]] += 1
    print("\n=== 共 %d 个 so" % len(files))
    for key in order + ["出错", "超时"]:
        if stat.get(key):
            print("    %-8s %3d" % (key, stat[key]))
    done = stat.get("表成立", 0) + stat.get("去平坦化", 0)
    print("    结构已还原(表成立 + 去平坦化) = %d / %d"
          % (done, len(files)))

    report = {
        "schema_version": SCHEMA_VERSION,
        "schema": BATCH_SCHEMA,
        "analysis_version": _BATCH_ANALYSIS_VERSION,
        "sample_set": {"root": os.path.abspath(dirpath), "count": len(records)},
        "parameters": {"min_score": min_score, "min_indeg": min_indeg,
                       "sub": sub, "jobs": jobs, "timeout": timeout},
        "evidence": {"source": "static", "partial": True,
                     "dynamic_execution": "not_performed",
                     "scope": "仅表示结构级判定，不代表完整语义或原码已还原"},
        "results": records,
        "summary": {"total": len(records), "tags": dict(stat),
                    "errors": sum(r["status"] == "error" for r in records),
                    "timeouts": sum(r["status"] == "timeout" for r in records),
                    "cached": sum(r.get("cached", False) for r in records),
                    "restored": done}}
    if json_path:
        _atomic_write_json(json_path, report)
        print("\n[+] JSON 已写入: %s" % json_path)
    return report


def _write_static_json(args, candidates):
    """统一新旧下游的读取入口；旧版 candidates 数组仍由 load_br_hints 兼容。"""
    report = {
        "schema_version": SCHEMA_VERSION,
        "schema": STATIC_SCHEMA,
        "analysis_version": _BATCH_ANALYSIS_VERSION,
        "sample": {"path": os.path.abspath(args.so),
                   "sha256": _file_sha256(args.so)},
        "parameters": {
            "min_score": args.min_score, "min_indeg": args.min_indeg,
            "sub": args.sub, "top": args.top, "at": args.at,
            "detail": args.detail, "unflat": args.unflat,
            "semantics": args.semantics, "callers": args.callers,
            "bytecode": args.bytecode},
        "evidence": {
            "source": "static", "partial": True,
            "dynamic_execution": "not_performed",
            "trace_input": args.trace,
            "trace_scope": "仅用于控制台覆盖率比对；未把未执行路径视为已验证",
            "scope": "候选、特征和已提取表项；不是完整语义还原"},
        "candidates": candidates,
    }
    _atomic_write_json(args.json, report)
    print("\n[+] JSON 已写入: %s" % args.json)


def main():
    ap = argparse.ArgumentParser(description="VMP 派发器静态定位")
    ap.add_argument("--so", help="目标 ELF64/AArch64 .so")
    ap.add_argument("--batch", metavar="DIR",
                    help="批量模式: 遍历目录下所有 .so, 逐行给出还原结论")
    ap.add_argument("--jobs", type=int, default=1,
                    help="批量并行进程数, 默认 1(保持顺序分析)")
    ap.add_argument("--timeout", type=float, default=None,
                    help="批量单文件超时秒数; 超时只终止该文件的进程")
    ap.add_argument("--cache", metavar="PATH",
                    help="批量成功结果的原子 JSON 缓存, 每完成一个文件即落盘")
    ap.add_argument("--resume", action="store_true",
                    help="搭配 --cache 复用匹配的成功结果, 并重试出错/超时项")
    ap.add_argument("--top", type=int, default=15, help="输出前 N 个候选")
    ap.add_argument("--min-score", type=int, default=4, help="最低评分")
    ap.add_argument("--min-indeg", type=int, default=2,
                    help="派发块最低入度(跳转来源 + BL 调用来源), 默认 2; 设 1 可看全部间接跳转")
    ap.add_argument("--json", help="结果写入 JSON")
    ap.add_argument("--detail", action="store_true",
                    help="对每个候选自动提取 handler 表并枚举 handler")
    ap.add_argument("--unflat", action="store_true",
                    help="去平坦化: 把平坦化/跳板的间接跳转符号求值成真实目标")
    ap.add_argument("--at", help="只分析指定的 BR 地址, 如 0x15A3E8")
    ap.add_argument("--semantics", action="store_true",
                    help="第3步: 反汇编 handler 并按语义签名分族")
    ap.add_argument("--callers", action="store_true",
                    help="第4步: 定位调用点并回溯 opcode 流")
    ap.add_argument("--bytecode", action="store_true",
                    help="第4步下半: 解码已定位的字节码流(opcode 频率/指令长度)")
    ap.add_argument("--trace", help="第5步: 导入动态 trace(每行一个 handler 地址)做比对")
    ap.add_argument("--sub", type=lambda s: int(s, 0), default=0,
                    help="表项修正值(表项被加密时手动指定, 如 0x4000E8C)")
    args = ap.parse_args()

    if args.batch:
        if args.jobs < 1:
            ap.error("--jobs 必须大于等于 1")
        if args.timeout is not None and args.timeout <= 0:
            ap.error("--timeout 必须大于 0")
        if args.resume and not args.cache:
            ap.error("--resume 必须搭配 --cache")
        _batch(args.batch, args.min_score, args.min_indeg, args.sub,
               jobs=args.jobs, timeout=args.timeout, cache=args.cache,
               resume=args.resume, json_path=args.json)
        return
    if not args.so:
        ap.error("需要 --so 指定单个文件, 或用 --batch 批量跑一个目录")

    elf = ElfLite(args.so)
    sc = VmpScanner(elf)
    if args.at:
        sc.collect()
        pc, st = sc.resolve_at(int(args.at, 0))
        r = sc.evaluate(pc, st)
        if r:
            sc.probe_rel32(r)
        cands = [r] if r else []
    else:
        cands = sc.scan(args.min_score, args.min_indeg)

    total_code = sum(f for _, _, f in sc.segs)
    print("[*] 执行段 %d 个, 代码 %d 字节, 约 %d 条指令"
          % (len(sc.segs), total_code, total_code // 4))
    print("[*] R_AARCH64_RELATIVE 重定位 %d 条" % len(elf.relocs))
    if not elf.relocs:
        print("[!] 重定位表被移除/自处理: 依赖 R_AARCH64_RELATIVE 的跳表(handler 表、"
              "vtbl)在文件里全是 0, 表定位必然失败 —— 这本身就是加固/VMP 产物的特征")
    htot, hbad = elf.code_ptr_health()
    if htot:
        print("[*] 重定位质量: 代码段内 addend %d 条, 其中 %d 条不在指令边界上 (%.1f%%)%s"
              % (htot, hbad, 100.0 * hbad / htot,
                 "  -> 本 so 的 .rela.dyn 被污染/加密, 表项枚举结果不可信"
                 if hbad * 5 >= htot else ""))
    if not elf.code_ranges:
        print("[!] section header 不可用(被加固/抹除), 代码与数据边界只能按 PT_LOAD "
              "判断, 表定位可能失败")
    print("[*] 间接跳转(BR/BRAA) 站点 %d 个" % len(sc.br_sites))
    print("[*] 命中派发特征(score>=%d) %d 个" % (args.min_score, len(cands)))
    print()

    if not cands:
        print("[-] 未发现符合特征的派发器。可能不是 VMP, 或派发逻辑被拆成了多段。")
        _print_vtbl_verdict(sc)
        if args.json:
            _write_static_json(args, [])
        return

    # 按块起点合并相邻候选(必须同一判定类型, 且只向前合并)
    merged = []
    for c in sorted(cands, key=lambda x: x["block"]):
        if (merged and merged[-1]["kind"] == c["kind"]
                and 0 <= c["block"] - merged[-1]["block"] <= 0x40):
            merged[-1]["dup"].append(c["br"])
            continue
        c = dict(c)
        c["dup"] = []
        merged.append(c)

    merged.sort(key=lambda x: (x.get("table_hint") is None, -x["indeg"],
                               -x["score"], x["block"]))

    cnt = defaultdict(int)
    for c in merged:
        cnt[c["kind"]] += 1

    print("[+] 去重后候选 %d 处: %s"
          % (len(merged), ", ".join("%s=%d" % (k, v) for k, v in cnt.items())))
    for i, c in enumerate(merged[:args.top], 1):
        print("  #%-2d [%s] BR@0x%-8X 块起=0x%-8X 长度=%-3d 评分=%d 入度=%d(跳转%d/调用%d)"
              % (i, c["kind"], c["br"], c["block"], c["insns"],
                 c["score"], c["indeg"],
                 c.get("indeg_br", 0), c.get("indeg_call", 0)))
        names = []
        for _, name in c["features"]:
            if name not in names:
                names.append(name)
        print("      特征: %s" % " / ".join(names))
        hint = c.get("table_hint")
        if hint:
            print("      表: 0x%X (%s)" % (hint, c.get("table_how") or "?"))
        else:
            print("      表: 未定位 (%s)" % (c.get("table_how") or "?"))
        if c.get("jump_src"):
            print("      跳转目标: %s" % JUMP_SRC_TXT.get(c["jump_src"], c["jump_src"]))
        if c["back_edges"]:
            print("      回边: %s" % ", ".join("0x%X" % s for s in c["back_edges"][:5]))
        if c["dup"]:
            print("      同块其它 BR: %s" % ", ".join("0x%X" % s for s in c["dup"][:8]))
        if c["kind"] == "平坦化跳转" and (args.detail or args.unflat):
            # 先还原目标, 再打印表结论: _print_table 会用 unflat 的结果来决定
            # 说"这是可还原的跨块跳板"还是"这是运行时状态派发"
            c["unflat"] = _print_unflat(sc, c)
        if args.detail and c.get("rel32"):
            info = _print_rel32(sc, c)
            if info:
                c["rel32"] = info
        if args.detail and not c.get("rel32"):
            info = _print_table(sc, c, args.sub)
            if info:
                c["table"] = info
        if args.semantics:
            _print_semantics(sc, c, args.sub)
        if args.callers:
            info = _print_callers(sc, c)
            if info:
                c["callers"] = info
        if args.bytecode:
            info = _print_bytecode(sc, c, args.sub)
            if info:
                c["bytecode"] = info
        if args.trace:
            _print_trace(sc, c, args.trace, args.sub)

    if args.json:
        _write_static_json(args, merged)


if __name__ == "__main__":
    main()
