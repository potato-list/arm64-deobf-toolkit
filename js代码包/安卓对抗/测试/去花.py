# -*- coding: utf-8 -*-
"""
去花：把 libsgmainso 里跳转花块的 "BR Xn"（间接跳转）patch 成直接 "B <落点>"；
若落点正好是 BR 的下一条（直落花）则写成 NOP。

原则：只改 BR 这一条指令，花块其余指令（含 STR/STUR 等副作用）保持原样，语义不变。

落点求解：单块符号执行；对 IRDst 里出现的具体内存读 @size[0xADDR] 逐个"就地解析"
（先查 .rela.dyn 的 addend，查不到再读文件原始字节），灌回符号内存后重算，直到落点为整数。
"""
import os
import sys
import struct

# ---- pyparsing 兼容补丁（miasm 依赖）----
import pyparsing
if not hasattr(pyparsing, "operatorPrecedence"):
    pyparsing.operatorPrecedence = getattr(
        pyparsing, "infix_notation", getattr(pyparsing, "infixNotation", None)
    )

from miasm.analysis.binary import Container
from miasm.analysis.machine import Machine
from miasm.core.locationdb import LocationDB
from miasm.expression.expression import (ExprId, ExprInt, ExprMem, ExprOp,
                                         ExprSlice, ExprCond)
from miasm.expression.simplifications import expr_simp
from miasm.ir.ir import AssignBlock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from funcEngine import FuncExecutionEngine

# ==================== 配置项 ====================
SO = r"F:\so文件库合计\libsgmainso-6.8.260901.so"
OUT = SO.replace(".so", "_patch.so")

# 要处理的花块范围：sub_67214(X8 系) + sub_6CE7C(X22 系)
RANGES = [(0x66A7C, 0x677F8), (0x6CE7C, 0x6D8BC),
          (0x163E28, 0x165924)]
X29_CONST = 0x7000000000          # 帧指针定值，让 [X29+off] 形式的栈访问可寻址

# ---- 枚举模式（状态机花：BR 落点含运行时状态变量 W25，静态无唯一解）----
ENUM_STATE = True                 # True: 对含 W25 的 BR 枚举状态值，列出全部可能落点
W25_RANGE = range(0, 256)         # 状态编号枚举区间；落点不在函数范围内的自动过滤
STATE_KEY = "X25"                 # 状态变量的 64 位宿主寄存器（IR 中为 X25[0:32]，即 W25）
W25_CONST = 0x4D                  # 状态机 W25 真实值：由 状态机求解.py 求出后填入（如 0x4D）。
                                  # 填入后所有状态机 BR 退化为常量花，直接 patch 成 B/NOP
PT_LOAD, PT_DYNAMIC = 1, 2
NOP = 0xD503201F                  # ARM64 NOP
M64 = 0xFFFFFFFFFFFFFFFF
# ===============================================


def parse_phdrs(data):
    """该 SO 的 section header 已损坏，只能手工解析 program header。"""
    e_phoff = struct.unpack_from("<Q", data, 0x20)[0]
    e_phentsize = struct.unpack_from("<H", data, 0x36)[0]
    e_phnum = struct.unpack_from("<H", data, 0x38)[0]
    loads, dyn = [], None
    for i in range(e_phnum):
        b = e_phoff + i * e_phentsize
        p_type = struct.unpack_from("<I", data, b)[0]
        p_offset = struct.unpack_from("<Q", data, b + 8)[0]
        p_vaddr = struct.unpack_from("<Q", data, b + 16)[0]
        p_filesz = struct.unpack_from("<Q", data, b + 32)[0]
        p_memsz = struct.unpack_from("<Q", data, b + 40)[0]
        if p_type == PT_LOAD:
            loads.append((p_offset, p_vaddr, p_filesz, p_memsz))
        elif p_type == PT_DYNAMIC:
            dyn = (p_offset, p_vaddr, p_filesz, p_memsz)
    return loads, dyn


def vaddr_to_fileoff(loads, va):
    for off, va0, _fsz, msz in loads:
        if va0 <= va < va0 + msz:
            return off + (va - va0)
    return None


def build_reloc_map(data, loads, dyn):
    """返回 {r_offset: addend}，收录所有 addend!=0 的重定位（本 so 主要是 R_AARCH64_RELATIVE）。"""
    d_off, _va, d_fsz, _msz = dyn
    tags = {}
    for i in range(d_fsz // 16):
        tag, val = struct.unpack_from("<QQ", data, d_off + i * 16)
        if tag == 0:
            break
        tags.setdefault(tag, val)
    rela_va, rela_sz = tags[7], tags[8]           # DT_RELA / DT_RELASZ
    rela_ent = tags.get(9, 24)                    # DT_RELAENT
    fbase = vaddr_to_fileoff(loads, rela_va)
    out = {}
    for i in range(rela_sz // rela_ent):
        r_off, _info, r_add = struct.unpack_from("<QQq", data, fbase + i * rela_ent)
        if r_add:
            out[r_off] = r_add & 0xFFFFFFFFFFFFFFFF
    return out


def read_value(reloc, data, loads, addr, size_bits):
    """读虚拟地址 addr 的值：优先重定位 addend，其次文件原始字节。"""
    mask = (1 << size_bits) - 1
    if addr in reloc:
        return reloc[addr] & mask
    foff = vaddr_to_fileoff(loads, addr)
    if foff is None:
        return None
    return int.from_bytes(data[foff:foff + size_bits // 8], "little") & mask


def collect_const_mems(e, out):
    """递归收集表达式里出现的具体内存读，产出 (地址, 位宽)。"""
    if isinstance(e, ExprInt):
        return
    if isinstance(e, ExprMem):
        if isinstance(e.ptr, ExprInt):
            out.append((int(e.ptr), e.size))
        collect_const_mems(e.ptr, out)
        return
    args = getattr(e, "args", None)
    if args:
        for a in args:
            collect_const_mems(a, out)
        return
    # ExprCond 可能是 cond/src1/src2，ExprSlice 是 arg
    for name in ("cond", "src1", "src2", "arg", "ptr"):
        sub = getattr(e, name, None)
        if sub is not None:
            collect_const_mems(sub, out)


# ---------- 块外定义回溯（upward-exposed 寄存器消解） ----------
# 背景：花块扫描起点可能切在状态块的中间（如 MOV W8,#imm 在块外、中间夹着 miasm
# 解不了的 MOVI），导致槽值/寻址寄存器带未知初值。这里从块起点反向线性扫描，
# 收集这些寄存器在入口路径上的定义指令，逐条归一化执行后再跑花块。
# 依据：精确的 reaching-definition 语义——无条件转移终止直线（B 与 B.cond 以编
# 码位区分：高字节 0x54 为条件分支）；条件分支 fall-through 连续、定义跨两条边
# 到达；BL/BLR 按 AAPCS 仅破坏 caller-saved。无任何猜测成分。

EXCLUDE_REGS = {"X19", "X25", "X29", "SP", "PC", "LR", "X30", "XZR", "WZR"}
# 无条件控制转移：其上方的直线跌落在此终止，更早地址的定义不再到达 blk_start
UNCOND_STOPS = {"BR", "RET", "RETAA", "RETAB", "BRAA", "BRAB", "BLRAA",
                "BLRAB", "ERET", "ERETAA", "ERETAB", "DRPS"}
# AAPCS 调用约定：BL/BLR/SVC 只破坏 caller-saved（X0~X18），callee-saved
# （X19~X28）由被调方保存恢复，可跨调用继续回溯
CALLER_SAVED = {"X%d" % i for i in range(19)}


def is_call(name):
    return name in ("BL", "BLRAA", "BLRAB", "SVC")


def wx(e):
    """把 32 位 Wn 寄存器统一改写为 Xn[0:32]，与块级 IR 的表示一致
    （实测 get_ir 产物用 W 独立寄存器，而 new_ircfg_from_asmcfg 用 X 切片）。"""
    if isinstance(e, ExprId):
        if e.size == 32 and e.name.startswith("W") and e.name[1:].isdigit():
            return ExprSlice(ExprId("X" + e.name[1:], 64), 0, 32)
        return e
    if isinstance(e, ExprInt) or e.is_loc():
        return e
    if isinstance(e, ExprMem):
        return ExprMem(wx(e.ptr), e.size)
    if isinstance(e, ExprSlice):
        return ExprSlice(wx(e.arg), e.start, e.stop)
    if isinstance(e, ExprCond):
        return ExprCond(wx(e.cond), wx(e.src1), wx(e.src2))
    args = getattr(e, "args", None)
    if isinstance(e, ExprOp) and args is not None:
        return ExprOp(e.op, *[wx(a) for a in args])
    if args is not None:
        return e.__class__(*[wx(a) for a in args])
    raise ValueError("wx 不支持的表达式: %s" % e)


def fold_ext(e):
    """折叠 zeroExt_64 / signExt_64 作用在整数上的情形。"""
    if isinstance(e, ExprOp) and e.op in ("zeroExt_64", "signExt_64") \
            and isinstance(e.args[0], ExprInt):
        v = int(e.args[0])
        if e.op == "zeroExt_64":
            return ExprInt(v, 64)
        v &= 0xFFFFFFFF
        return ExprInt((v - (1 << 32) if v & 0x80000000 else v) & M64, 64)
    return e


def norm_pair(d, s):
    """把单条 get_ir 赋值归一化成块级 IR 形式：
    W 整寄存器写 -> X = zeroExt_64(...)；一般位段写 -> 位段合并表达式。"""
    d2, s2 = wx(d), wx(s)
    s2 = fold_ext(expr_simp(s2))
    if isinstance(d2, ExprId):
        if s2.size == 32:                       # W 写零扩展（如 MOVZ/ADD W 形式）
            s2 = fold_ext(expr_simp(ExprOp("zeroExt_64", s2)))
        return d2, s2
    if isinstance(d2, ExprMem):
        return d2, s2
    if isinstance(d2, ExprSlice) and isinstance(d2.arg, ExprId):
        reg, a, b = d2.arg, d2.start, d2.stop
        if a == 0 and b == 64:
            return reg, s2
        if a == 0 and b == 32:
            return reg, fold_ext(expr_simp(ExprOp("zeroExt_64", s2)))
        width = b - a
        inv = (~(((1 << width) - 1) << a)) & M64
        merged = ExprOp('|', ExprOp('&', reg, ExprInt(inv, 64)),
                        ExprOp('<<', ExprOp("zeroExt_64", s2), ExprInt(a, 64)))
        return reg, fold_ext(expr_simp(merged))
    raise ValueError("不支持的赋值目的: %s" % d2)


def collect_ids(e, out):
    """收集表达式中出现的寄存器名（ExprId.name）。"""
    if isinstance(e, ExprId):
        out.add(e.name)
        return
    if isinstance(e, ExprMem):
        collect_ids(e.ptr, out)
        return
    if isinstance(e, ExprSlice):
        collect_ids(e.arg, out)
        return
    if isinstance(e, ExprCond):
        collect_ids(e.cond, out)
        collect_ids(e.src1, out)
        collect_ids(e.src2, out)
        return
    for a in getattr(e, "args", None) or []:
        collect_ids(a, out)


def resolve_exposed(mdis, ira, blk_start, needed, heads=None, max_back=0x400):
    """从 blk_start 反向线性扫描，收集 needed 中寄存器的定义指令（归一化 IR 对）。
    到达定值语义：无条件转移终止直线；条件分支不停（fall-through 连续，定义跨
    两条边到达）；BL/BLR 跨越后 caller-saved 的更早定义失效（AAPCS），callee-saved
    继续回溯。B 与 B.cond 以编码位区分（高字节 0x54 = 条件分支）。
    heads 给定时只信任落在 IDA 有效指令边界上的定义（过滤字面量池伪解码）。
    返回 (定义列表 [(addr, [(dst, src), ...])] 升序, 仍未决寄存器集)。"""
    todo = set(needed)
    dead = set()                       # 越过调用后 caller-saved 的定义不再有效
    used = {}
    a = blk_start - 4
    while todo and a >= blk_start - max_back:
        if heads is not None and a not in heads:
            a -= 4
            continue
        try:
            ins = mdis.dis_instr(a)
            name = ins.name.upper()
            if is_call(name):
                todo -= CALLER_SAVED
                dead |= CALLER_SAVED
                if not todo:
                    break
                a -= 4                 # 调用本身的赋值（LR 等）不收集
                continue
            if name in UNCOND_STOPS:
                break
            if name == "B":
                # miasm 的 B 可能涵盖 B.cond：用编码位区分
                try:
                    w = int.from_bytes(mdis.bin_stream.getbytes(a, 4), "little")
                except Exception:
                    w = 0
                if (w >> 24) != 0x54:  # 真无条件 B：直线终止
                    break
                a -= 4                 # B.cond：fall-through 连续，无寄存器定义
                continue
            if name in ("CBZ", "CBNZ", "TBZ", "TBNZ"):
                a -= 4                 # 条件分支：不停，无寄存器定义
                continue
            affs, _extra = ira.get_ir(ins)
            pairs = [norm_pair(ea.dst, ea.src) for ea in affs]
        except Exception:
            mdis.bin_stream._atomic_mode = False
            a -= 4
            continue
        ds, rs = set(), set()
        for d, s in pairs:
            if isinstance(d, ExprId):
                ds.add(d.name)
                collect_ids(s, rs)
            elif isinstance(d, ExprMem):
                collect_ids(d.ptr, rs)
                collect_ids(s, rs)
        if ds & todo:
            used[a] = pairs
            todo -= ds
            todo |= {r for r in rs if r not in EXCLUDE_REGS and r not in dead}
        a -= 4
    return sorted(used.items()), todo


def find_flowers(mdis, lo, hi):
    """逐 4 字节扫描：块末为 BR <reg>，且块内用 ADR/ADRP/ADRL 算出同一个 <reg>，即花块。"""
    sites, a = [], lo
    while a < hi:
        try:
            blk = mdis.dis_block(a)
        except Exception:
            # miasm 异常路径可能漏掉 exit_atomic_mode，强制复位避免后续断言崩溃
            mdis.bin_stream._atomic_mode = False
            a += 4
            continue
        if not blk or not blk.lines:
            a += 4
            continue
        tail = blk.lines[-1]
        if tail.name == "BR":
            reg = str(tail.args[0])
            if any(l.name in ("ADR", "ADRP", "ADRL") and str(l.args[0]) == reg for l in blk.lines):
                sites.append((a, tail.offset, blk.lines))
                a = tail.offset + 4
                continue
        a += 4
    return sites


def enc_b(from_addr, target):
    """ARM64 B 指令编码。"""
    return 0x14000000 | (((target - from_addr) >> 2) & 0x03FFFFFF)


def resolve_target(mdis, ira, blk_start, reloc, data, loads, max_iter=8, heads=None):
    """单块符号执行 + 迭代解析内存读 + 块外寄存器定义回溯。
    返回 IRDst 表达式：
    - ExprInt            -> 常量花（或已代换 W25 的状态机花），落点唯一，可直接 patch；
    - 含状态变量的表达式 -> 状态机花，交由 W25_CONST 代换或枚举；
    - None               -> 取块失败。
    """
    defs_map = {}          # 块外定义指令：{addr: [(dst, src), ...]}
    preload = {}
    dst = None
    for _round in range(4):
        for _ in range(max_iter):
            sb = FuncExecutionEngine(ira)
            sb.symbols[ExprId("X29", 64)] = ExprInt(X29_CONST, 64)
            for addr, pairs in sorted(defs_map.items()):    # 先执行块外定义
                for d, s in pairs:
                    sb.eval_updt_assignblk(AssignBlock({d: s}))
            for (addr, size_bits), val in preload.items():
                sb.symbols[ExprMem(ExprInt(addr, 64), size_bits)] = ExprInt(val, size_bits)

            try:
                asm_cfg = mdis.dis_multiblock(blk_start)
            except Exception:
                # 同上：dis_multiblock 失败也可能卡死 atomic mode，复位后按未解析处理
                mdis.bin_stream._atomic_mode = False
                return None
            ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)
            blk = ir_cfg.get_block(blk_start)
            if blk is None:
                return None
            sb.eval_updt_irblock(blk)
            dst = sb.eval_expr(ira.IRDst)
            if isinstance(dst, ExprInt):
                return dst

            mems = []
            collect_const_mems(dst, mems)
            added = 0
            for addr, size_bits in mems:
                if (addr, size_bits) in preload:
                    continue
                val = read_value(reloc, data, loads, addr, size_bits)
                if val is None:
                    continue
                preload[(addr, size_bits)] = val
                added += 1
            if not added:
                break

        # dst 里除环境寄存器外还有未定寄存器？ -> 反向回溯其定义
        unknowns = set()
        collect_ids(dst, unknowns)
        unknowns -= EXCLUDE_REGS
        if not unknowns:
            return dst          # 只剩状态变量/运行时槽值：交由代换、枚举或报告
        new_defs, _todo = resolve_exposed(mdis, ira, blk_start, unknowns, heads=heads)
        progress = False
        for addr, pairs in new_defs:
            if addr not in defs_map:
                progress = True
            defs_map[addr] = pairs
        if not progress:
            return dst          # 无新定义（定义在分支之后等）：保持符号
    return dst


def subst_state(dst, v, reloc, data, loads):
    """把状态变量取值 v 代换进 dst，迭代解析常量内存读（含跳转表），返回落点整数或 None。"""
    wkey = ExprId(STATE_KEY, 64)[0:32]   # IR 中状态变量形如 X25[0:32]（即 W25）
    e = dst.replace_expr({wkey: ExprInt(v, 32)})
    for _ in range(4):
        e = expr_simp(e)
        if isinstance(e, ExprInt):
            return int(e) & M64
        mems = []
        collect_const_mems(e, mems)
        reps = {}
        for addr, size_bits in mems:
            val = read_value(reloc, data, loads, addr, size_bits)
            if val is not None:
                reps[ExprMem(ExprInt(addr, 64), size_bits)] = ExprInt(val, size_bits)
        if not reps:
            return None
        e = e.replace_expr(reps)
    return None


def enum_state_targets(dst, reloc, data, loads, lo, hi):
    """枚举状态变量（STATE_KEY）的取值，求每个状态下 BR 的落点。
    过滤：落点必须落在 [lo, hi) 且 4 字节对齐——不合法状态值的落点会跑出函数范围。
    返回 [(w25, target), ...]。
    """
    out = []
    for w in W25_RANGE:
        t = subst_state(dst, w, reloc, data, loads)
        if t is not None and lo <= t < hi and t % 4 == 0:
            out.append((w, t))
    return out


def main():
    data = open(SO, "rb").read()
    loads, dyn = parse_phdrs(data)
    reloc = build_reloc_map(data, loads, dyn)

    loc_db = LocationDB()
    with open(SO, "rb") as f:
        container = Container.from_stream(f, loc_db)
    machine = Machine("aarch64l")
    mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)
    ira = machine.lifter_model_call(mdis.loc_db)

    sites = []
    for lo, hi in RANGES:
        for s in find_flowers(mdis, lo, hi):
            sites.append(s + ((lo, hi),))       # 记录每个花块归属的区间
    seen, uniq = set(), []
    for s in sites:                      # 按 BR 地址去重
        if s[1] in seen:
            continue
        seen.add(s[1])
        uniq.append(s)

    print(f"[*] 识别花块 {len(uniq)} 处")
    print(f"{'花块起点':>10} {'BR指令':>10} {'落点':>10} {'patch':>20}")
    print("-" * 62)

    out = bytearray(data)
    state_rows = []
    patched = 0
    for blk_start, br_addr, _lines, (lo, hi) in uniq:
        dst = resolve_target(mdis, ira, blk_start, reloc, data, loads)
        if dst is None:
            print(f"{hex(blk_start):>10} {hex(br_addr):>10} {'取块失败':>10}")
            continue

        if isinstance(dst, ExprInt):     # 常量花：落点唯一，直接 patch
            target = int(dst)
            word = NOP if target == br_addr + 4 else enc_b(br_addr, target)
            foff = vaddr_to_fileoff(loads, br_addr)
            out[foff:foff + 4] = struct.pack("<I", word)
            patched += 1
            kind = "NOP(直落)" if word == NOP else "B"
            print(f"{hex(blk_start):>10} {hex(br_addr):>10} {hex(target):>10} {kind:>12}")
        elif W25_CONST is not None and STATE_KEY in str(dst):
            # 状态机花：W25 真实值已求出（见 状态机求解.py），代换后退化为常量花
            target = subst_state(dst, W25_CONST, reloc, data, loads)
            if target is not None and lo <= target < hi and target % 4 == 0:
                word = NOP if target == br_addr + 4 else enc_b(br_addr, target)
                foff = vaddr_to_fileoff(loads, br_addr)
                out[foff:foff + 4] = struct.pack("<I", word)
                patched += 1
                kind = "NOP(直落)" if word == NOP else f"B(v={W25_CONST:#x})"
                print(f"{hex(blk_start):>10} {hex(br_addr):>10} {hex(target):>10} {kind:>12}")
                state_rows.append((br_addr, W25_CONST, target))
            else:
                print(f"{hex(blk_start):>10} {hex(br_addr):>10} {'代换失败':>10} {str(dst)[:36]}")
        elif ENUM_STATE and STATE_KEY in str(dst):   # 状态机花：枚举 W25
            entries = enum_state_targets(dst, reloc, data, loads, lo, hi)
            print(f"{hex(blk_start):>10} {hex(br_addr):>10} {'状态机':>10} "
                  f"{len(entries):>3} 个落点(枚举 {STATE_KEY})")
            state_rows += [(br_addr, w, t) for w, t in entries]
        else:
            print(f"{hex(blk_start):>10} {hex(br_addr):>10} {'未解析':>10} {str(dst)[:36]}")

    with open(OUT, "wb") as f:
        f.write(bytes(out))
    print(f"\n[+] 已 patch {patched} 处，输出: {OUT}")

    # 回读校验
    new = open(OUT, "rb").read()
    print("[*] patch 后 BR 处 4 字节:")
    for blk_start, br_addr, _lines, _rg in uniq:
        foff = vaddr_to_fileoff(loads, br_addr)
        print(f"    0x{br_addr:X}: {new[foff:foff + 4].hex(' ')}")

    # 状态机落点明细写文件，供 IDA 批量 define_code / 人工核对
    if state_rows:
        txt = OUT.replace(".so", "_状态机落点表.txt")
        with open(txt, "w", encoding="utf-8") as f:
            f.write(f"W25 状态机分派落点表（枚举区间 0..{W25_RANGE[-1]}，"
                    f"落点已过滤到所属函数范围且 4 字节对齐）\n")
            f.write(f"{'BR指令':>12} {'状态值':>8} {'落点':>12}\n")
            for br, w, t in sorted(state_rows):
                f.write(f"0x{br:08X}   0x{w:02X}   0x{t:08X}\n")
        n_br = len({r[0] for r in state_rows})
        print(f"\n[+] 状态机落点明细 {len(state_rows)} 条（{n_br} 处 BR）-> {txt}")


if __name__ == "__main__":
    main()
