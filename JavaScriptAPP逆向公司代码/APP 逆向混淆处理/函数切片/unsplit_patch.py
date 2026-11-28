# -*- coding: utf-8 -*-
"""
unsplit_patch.py —— 把"函数切片"物理还原成连续函数，并生成新的 .so
================================================================================
原理:
    1. 复用 slice_rebuild 的切片识别逻辑，从入口沿尾跳把切片收集成一个
       "逻辑函数" 的基本块序列
    2. 在文件末尾追加一个新的 RX 段(复用一个无关紧要的 program header)，
       把块按顺序连续摆进去，得到一段连续代码
    3. 重写所有 PC 相对指令(B / B.cond / CBZ / TBZ / ADRP / ADR / LDR literal)
       让它们指向新布局；字面量池超出 ±1MB 时自动搬一份"字面量岛"
       同时把每个块的 fall-through 显式化(条件反转 + 无条件 B)，这样块与块
       之间不再依赖"原始相邻", 布局顺序可以任意
    4. 把原函数入口的第一条指令改成 `B 新入口`，从而让所有原有调用/符号
       都跳进还原后的连续函数

限制(遇到会明确报错并跳过该入口):
    - 函数体内有间接跳转 BR(跳表/动态分派)，无法静态确定完整块集合
    - 字面量池项带重定位(R_AARCH64_RELATIVE)，搬走会丢重定位
    - ADR 目标超出 ±1MB 且无法改写

兼容性:
    - 基本块解码使用纯位模式实现(WordRebuilder)，不依赖 miasm，
      因此 PAC/BTI/SVE 等 miasm 不认识的新指令、以及任意自定义混淆
      指令都能被当作普通 4 字节指令搬运
    - 批量模式下只信任"真实栈序言/PAC/BTI"入口和从它们实际走到的 BL 目标，
      数据区里伪装成 BL 的假目标会被自动过滤(否则会 patch 坏常量池)
    - ADR 目标在函数外时自动改写为 ADRP+ADD，避免 ±1MB 越界
    - 超出 ±1MB 的字面量池自动复制为"字面量岛"

注意:
    - 新段复用 PT_GNU_RELRO(默认)/ PT_NOTE / PT_GNU_EH_FRAME 之一，
      被复用的那个描述项会失效(RELRO 会变成可写)
    - 原始函数体保持不变，其他函数对切片的引用仍然有效

用法:
    python unsplit_patch.py --so libsgmainso.so --entry 0x54510
    python unsplit_patch.py --so libsgmainso.so --entry 0x54510 --entry 0x175744 --out out.so
    python unsplit_patch.py --so libsgmainso.so --entry 0x54510 --dry-run
    python unsplit_patch.py --so libsgmainso.so --batch          # 全文件批量还原
"""
import os
import sys
import json
import time
import struct
import argparse
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slice_rebuild import ElfImage, scan_global              # noqa: E402

PT_LOAD = 1
PT_GNU_RELRO = 0x6474E552
PT_GNU_EH_FRAME = 0x6474E550
PT_NOTE = 4

# ---- ARM64 指令判定 ----
def is_b(w):
    return (w & 0xFC000000) == 0x14000000

def is_bl(w):
    return (w & 0xFC000000) == 0x94000000

def is_bcond(w):
    return (w & 0xFF000010) == 0x54000000

def is_cbz(w):
    return (w & 0x7E000000) == 0x34000000

def is_tbz(w):
    return (w & 0x7E000000) == 0x36000000

def is_adr(w):
    return (w & 0x9F000000) == 0x10000000

def is_adrp(w):
    return (w & 0x9F000000) == 0x90000000

def is_ldr_literal(w):
    return (w & 0x3B000000) == 0x18000000

def is_br(w):
    return (w & 0xFFFFFC1F) == 0xD61F0000

def is_blr(w):
    return (w & 0xFFFFFC1F) == 0xD63F0000

def sx(v, bits):
    if v & (1 << (bits - 1)):
        v -= (1 << bits)
    return v

def branch_target(w, pc):
    if is_b(w) or is_bl(w):
        return pc + sx(w & 0x03FFFFFF, 26) * 4
    if is_bcond(w) or is_cbz(w) or is_ldr_literal(w):
        return pc + sx((w >> 5) & 0x7FFFF, 19) * 4
    if is_tbz(w):
        return pc + sx((w >> 5) & 0x3FFF, 14) * 4
    if is_adr(w) or is_adrp(w):
        imm = ((w >> 5) & 0x7FFFF) << 2 | ((w >> 29) & 0x3)
        imm = sx(imm, 21)
        if is_adrp(w):
            return (pc & ~0xFFF) + (imm << 12)
        return pc + imm
    return None

# ---- 编码 ----
def enc_b(w, off):
    assert off % 4 == 0 and -(1 << 27) <= off < (1 << 27)
    return (w & 0xFC000000) | ((off >> 2) & 0x03FFFFFF)

def enc_bcond(w, off):
    assert off % 4 == 0 and -(1 << 20) <= off < (1 << 20)
    return (w & 0xFF00001F) | (((off >> 2) & 0x7FFFF) << 5)

def enc_tbz(w, off):
    assert off % 4 == 0 and -(1 << 15) <= off < (1 << 15)
    return (w & 0xFFF8001F) | (((off >> 2) & 0x3FFF) << 5)

def enc_ldr_literal(w, off):
    assert off % 4 == 0 and -(1 << 20) <= off < (1 << 20)
    return (w & 0xFF00001F) | (((off >> 2) & 0x7FFFF) << 5)

def enc_adr(w, target, pc, page):
    base = (pc & ~0xFFF) if page else pc
    off = (target - base)
    if page:
        off >>= 12
    assert -(1 << 20) <= off < (1 << 20)
    imm = off & 0x1FFFFF
    return (w & 0x9F00001F) | (((imm >> 2) & 0x7FFFF) << 5) | ((imm & 0x3) << 29)

def align_up(v, a):
    return (v + a - 1) // a * a


def is_ret(w):
    """RET(含 RET Xn) / RETAA / RETAB"""
    return (w & 0xFFFFFC1F) == 0xD65F0000 or w in (0xD65F0BFF, 0xD65F0FFF)


def is_eret(w):
    return w in (0xD69F03E0, 0xD6BF03E0)      # ERET / DRPS


def is_udf(w):
    """UDF #imm16 (0000 0000 xxxx xxxx): 数据/填充最常见的形态"""
    return (w & 0xFFFF0000) == 0


def is_hint(w):
    """HINT 空间: NOP / YIELD / BTI / PACIASP / PACIBSP / AUTIASP / ESB / SB ...
    这些是 ARMv8.5 新增, miasm 无法解码, 但都是"不改变控制流"的 4 字节指令"""
    return (w & 0xFFFF0000) == 0xD5030000


class DecodedInsn(object):
    """轻量指令记录: 只需要名字/类别/分支目标, 不需要完整操作数"""
    __slots__ = ("name", "kind", "target", "word")

    def __init__(self, name, kind, target, word):
        self.name = name
        self.kind = kind
        self.target = target
        self.word = word

    def __str__(self):
        if self.target is not None:
            return "%s -> 0x%X" % (self.name, self.target)
        return self.name


def classify(w, pc):
    """纯位模式分类 -> (name, kind, target)
    kind: b=无条件跳转 call=调用 cond=条件分支 end=终止 plain=普通
    不依赖反汇编库, 因此 PAC/BTI/SVE 等新指令以及任意被混淆的
    "非控制流" 指令都能正常当作 4 字节指令处理"""
    if is_bl(w):
        return "BL", "call", branch_target(w, pc)
    if is_b(w):
        return "B", "b", branch_target(w, pc)
    if is_blr(w):
        return "BLR", "call", None
    if is_br(w):
        return "BR", "end", None
    if is_bcond(w):
        return "B.cond", "cond", branch_target(w, pc)
    if is_cbz(w):
        return ("CBZ" if (w & 0x01000000) == 0 else "CBNZ"), "cond", branch_target(w, pc)
    if is_tbz(w):
        return ("TBZ" if (w & 0x01000000) == 0 else "TBNZ"), "cond", branch_target(w, pc)
    if is_ret(w):
        return "RET", "end", None
    if is_eret(w):
        return "ERET", "end", None
    if is_udf(w):
        return "UDF", "end", None
    if is_adr(w) or is_adrp(w) or is_ldr_literal(w):
        return "PCREL", "plain", None
    if is_hint(w):
        return "HINT", "plain", None
    return "INS", "plain", None


class WordRebuilder(object):
    """bit-pattern 版基本块解码器(替代 miasm)

    相比 miasm 的优势:
      - PAC/BTI/SVE/自定义指令都能处理(miasm 遇到 BTI/PACIASP 会直接抛异常)
      - 没有任何隐藏状态, 不会出现"解码过某个地址后其它地址突然失败"
      - 快很多, 适合全文件批量扫描
    """

    def __init__(self, elf, stop_at=()):
        self.elf = elf
        self.stop_at = set(stop_at)     # 遇到这些地址就结束当前块(函数边界)
        self.block_cache = {}
        self.succ_cache = {}
        self.br_targets = {}

    def block(self, addr, limit=1024):
        if addr in self.block_cache:
            return self.block_cache[addr]
        out = []
        cur = addr
        for _ in range(limit):
            if cur != addr and cur in self.stop_at:
                break
            w = self.elf.u32(cur)
            if w is None:
                break
            name, kind, target = classify(w, cur)
            ins = DecodedInsn(name, kind, target, w)
            out.append((cur, str(ins), ins))
            if kind in ("b", "call", "cond", "end"):
                break
            cur += 4
        if not out:
            return None
        self.block_cache[addr] = out
        return out

    def successors(self, blk):
        key = blk[-1][0]
        cached = self.succ_cache.get(key)
        if cached is not None:
            return cached
        res = self._successors(blk)
        self.succ_cache[key] = res
        return res

    def _successors(self, blk):
        last_addr, _, ins = blk[-1]
        if ins.kind == "b":
            t = ins.target
            return [(t, "jump")] if t is not None and self.elf.in_exec(t) else []
        if ins.kind == "end":
            if ins.name == "BR":
                return [(t, "br") for t in self.br_targets.get(last_addr, ())]
            return []
        if ins.kind == "cond":
            res = []
            if ins.target is not None and self.elf.in_exec(ins.target):
                res.append((ins.target, "cond"))
            res.append((last_addr + 4, "fall"))
            return res
        if ins.kind == "call":
            return [(last_addr + 4, "call")]
        return [(last_addr + 4, "fall")]

    def is_plt_block(self, blk):
        """PLT/跳板桩: 短块, 以 B/BR 结尾, 并且用到 X16/X17"""
        if len(blk) > 8:
            return False
        if blk[-1][2].name not in ("B", "BR"):
            return False
        for _, _, ins in blk:
            w = ins.word
            if (w & 0x1F) in (16, 17) or ((w >> 5) & 0x1F) in (16, 17):
                return True
        return False


class Patcher(object):
    def __init__(self, so_path):
        self.so_path = so_path
        self.elf = ElfImage(so_path)
        _prologues, _tail_edges, called = scan_global(self.elf)
        self.called = called
        self.real_prologues = self._scan_real_prologues()
        self.reached = set()
        self.rb = WordRebuilder(self.elf, self.real_prologues)

    def _scan_real_prologues(self):
        """只认可靠的函数入口: STP X29,X30,[SP,#-imm]! / PACIASP / PACIBSP / BTI
        (scan_global 里的 SUB SP,SP 在函数体内也大量出现, 不能当函数边界)"""
        out = set()
        for va, off, filesz in self.elf.exec_segments():
            for o in range(off, off + filesz - 3, 4):
                w = struct.unpack_from("<I", self.elf.data, o)[0]
                if (w & 0xFFC07FFF) == 0xA9807BFD or w in (0xD503233F, 0xD503237F, 0xD503245F):
                    out.add(va + (o - off))
        return out

    def discover_reached(self):
        """从可信入口(真实栈序言 / PACIASP / PACIBSP / BTI)出发走一遍控制流,
        标记所有"确实作为指令被执行到"的地址。

        用途: BL 目标里混有大量数据区里"长得像 BL"的假目标(字面量池),
        直接用会把数据当函数还原、还会patch坏常量; 只有确实从可信入口
        走到的 BL 目标才认为是真函数入口。"""
        if self.reached:
            return self.reached
        rb = self.rb
        seen = set()
        stack = list(self.real_prologues)
        while stack:
            a = stack.pop()
            if a in seen:
                continue
            blk = rb.block(a)
            if not blk:
                continue
            seen.add(a)
            for addr, _, _ in blk:
                self.reached.add(addr)
            for t, _kind in rb.successors(blk):
                if t not in seen:
                    stack.append(t)
        return self.reached

    # ---- 收集逻辑函数的所有基本块 ----
    def collect(self, entry, max_blocks=8000):
        """DFS 发现可达块 -> 以所有分支目标为 leader 切分去重 -> BFS 排序
        返回 (blocks, problems, warnings);blocks 是"不重叠"的基本块列表"""
        rb = self.rb
        problems = []
        warnings = []
        raw = {}
        stack = [entry]
        while stack:
            addr = stack.pop()
            if addr in raw:
                continue
            if len(raw) > max_blocks:
                problems.append(("too_many_blocks", addr))
                break
            blk = rb.block(addr)
            if not blk:
                # 目标无法解码(数据/指令边界错乱): 保持外部跳转, 不阻断整个函数
                if addr == entry:
                    problems.append(("undecodable_entry", addr))
                else:
                    warnings.append(("undecodable_exit", addr))
                continue
            if rb.is_plt_block(blk):
                continue                    # 跳板桩保持外部跳转
            last = blk[-1][2].name
            raw[addr] = blk
            if last == "BR":
                warnings.append(("indirect_BR", addr))
            for t, kind in rb.successors(blk):
                if t != entry and t in self.real_prologues:
                    continue                # 独立函数入口: 保持外部跳转(所有边都停)
                stack.append(t)

        # 2) leader = 所有块起始 + 所有分支目标
        leaders = set(raw.keys())
        for blk in raw.values():
            for t, _kind in rb.successors(blk):
                leaders.add(t)

        # 3) 按 leader 切分, 保证任意地址只属于一个块
        blocks = {}
        for st, blk in raw.items():
            cur = []
            for item in blk:
                if cur and item[0] in leaders:
                    blocks[cur[0][0]] = cur
                    cur = [item]
                else:
                    cur.append(item)
            if cur:
                blocks[cur[0][0]] = cur

        # 4) 从入口做 BFS, 得到连续布局顺序
        order = []
        seen = set()
        queue = [entry]
        while queue:
            b = queue.pop(0)
            if b in seen or b not in blocks:
                continue
            seen.add(b)
            order.append(blocks[b])
            for t, _kind in rb.successors(blocks[b]):
                if t in blocks:
                    queue.append(t)
        for b in blocks:                     # 切分后可能产生未被 BFS 访问的尾部块
            if b not in seen:
                order.append(blocks[b])
                seen.add(b)
        return order, problems, warnings

    # ---- 布局 + 编码 ----
    @staticmethod
    def _term_kind(name):
        if name == "B":
            return "b"
        if name in ("RET", "RETAA", "RETAB", "BR", "UDF"):
            return "end"
        if name == "BL":
            return "call"
        if name.startswith("B.") or name in ("CBZ", "CBNZ", "TBZ", "TBNZ"):
            return "cond"
        return "plain"

    @staticmethod
    def _cond_fits(w, off):
        if not off % 4 == 0:
            return False
        if is_tbz(w):
            return -(1 << 15) <= off < (1 << 15)
        return -(1 << 20) <= off < (1 << 20)

    @staticmethod
    def _enc_inv_cond(w, off):
        """条件取反后的条件分支(CBZ<->CBNZ, TBZ<->TBNZ, B.cond 取反)"""
        if is_bcond(w):
            return enc_bcond(w ^ 1, off)
        return enc_tbz(w ^ 0x01000000, off) if is_tbz(w) else enc_bcond(w ^ 0x01000000, off)

    def build_function(self, entry, cave_base, allow_br=True, wide_cond=False):
        """把逻辑函数的所有块搬运成一段自包含的连续代码:
        每个块结尾都显式化跳转(条件反转 + 无条件 B),
        这样块之间不再依赖原始相邻关系, 布局顺序可以任意"""
        blocks, problems, warnings = self.collect(entry)
        if problems:
            return None, problems, warnings
        if not blocks:
            return None, [("empty", entry)], warnings

        rb = self.rb
        problems = []

        # 1) 判断哪些 ADR 必须改写成 ADRP+ADD(目标在函数外, 搬家后超出 ±1MB)
        insn_addrs = set()
        for blk in blocks:
            for a, _, _ in blk:
                insn_addrs.add(a)
        expand_adr = set()
        for blk in blocks:
            for a, _, _ in blk:
                w = self.elf.u32(a)
                if w is not None and is_adr(w):
                    t = branch_target(w, a)
                    if t is None or t not in insn_addrs:
                        expand_adr.add(a)

        # 2) 布局: 每条指令占 4 字节(展开的 ADR 占 8), 块尾按需补一条跳转
        plan = []
        addr_map = {}
        cur = cave_base
        for blk in blocks:
            kind = self._term_kind(blk[-1][2].name)
            for a, _, _ in blk:
                addr_map[a] = cur
                cur += 8 if a in expand_adr else 4
            extra = 2 if (kind == "cond" and wide_cond) else \
                (1 if kind in ("call", "cond", "plain") else 0)
            extra_addr = cur if extra else None
            cur += 4 * extra
            plan.append((blk, kind, extra_addr))
        code_end = cur
        island_base = align_up(code_end, 8)

        islands = {}            # old_data_addr -> (new_addr, size)
        islands_blob = bytearray()
        code = bytearray(code_end - cave_base)

        def put(n, w):
            struct.pack_into("<I", code, n - cave_base, w & 0xFFFFFFFF)

        def island_for(t, size=8):
            if t in islands:
                return islands[t][0]
            if t in self.elf.relocs:
                problems.append(("relocated_literal", t))
                return None
            raw = self.elf.read(t, size)
            if raw is None or len(raw) < size:
                problems.append(("unreadable_literal", t))
                return None
            new = island_base + len(islands_blob)
            islands[t] = (new, size)
            islands_blob.extend(raw)
            return new

        def put_simple(a, n, w):
            """改写非终止指令中的 PC 相对指令(ADR/ADRP/LDR literal)"""
            if is_adr(w):
                t = branch_target(w, a)
                nt = addr_map.get(t)
                if nt is not None and -(1 << 20) <= nt - n < (1 << 20):
                    put(n, enc_adr(w, nt, n, False))
                    return
                if a in expand_adr and t is not None:
                    # ADR -> ADRP + ADD Xd, Xd, #imm12 (保持绝对地址不变, 无额外寄存器)
                    rd = w & 0x1F
                    put(n, enc_adr(w | 0x80000000, t & ~0xFFF, n, True))
                    put(n + 4, 0x91000000 | ((t & 0xFFF) << 10) | (rd << 5) | rd)
                    return
                problems.append(("adr_range", a))
            elif is_adrp(w):
                t = branch_target(w, a)
                nt = addr_map.get(t, t)
                put(n, enc_adr(w, nt, n, True))
            elif is_ldr_literal(w):
                t = branch_target(w, a)
                nt = addr_map.get(t, t)
                off = nt - n
                if not (-(1 << 20) <= off < (1 << 20)) or off % 4:
                    new_t = island_for(t)
                    if new_t is None:
                        return
                    off = new_t - n
                    if not (-(1 << 20) <= off < (1 << 20)) or off % 4:
                        problems.append(("literal_range", a))
                        return
                put(n, enc_ldr_literal(w, off))
            else:
                put(n, w)

        def put_b(addr, target):
            off = target - addr
            if not (-(1 << 27) <= off < (1 << 27)) or off % 4:
                problems.append(("branch_range", addr))
                return
            put(addr, enc_b(0x14000000, off))

        # 2) 编码
        for blk, kind, extra_addr in plan:
            last_a, _, last_ins = blk[-1]
            n = addr_map[last_a]
            for a, _, _ in blk[:-1]:
                w = self.elf.u32(a)
                if w is None:
                    problems.append(("unreadable_insn", a))
                    continue
                put_simple(a, addr_map[a], w)
            w = self.elf.u32(last_a)
            if w is None:
                problems.append(("unreadable_insn", last_a))
                continue
            edges = rb.successors(blk)

            if kind == "b":
                t = branch_target(w, last_a)
                put_b(n, addr_map.get(t, t))
            elif kind == "end":
                if is_br(w):
                    # 间接跳转(跳表/动态分派): 指令里的寄存器由已复制的代码算出,
                    # 保持原样即可; 目标落在原代码区属于"外部出口"(部分还原)
                    if allow_br:
                        warnings.append(("BR_exit", last_a))
                        put(n, w)
                    else:
                        problems.append(("indirect_BR", last_a))
                else:
                    put(n, w)
            elif kind == "call":
                t = branch_target(w, last_a)
                nt = addr_map.get(t, t)
                off = nt - n
                if not (-(1 << 27) <= off < (1 << 27)) or off % 4:
                    problems.append(("bl_range", last_a))
                    continue
                put(n, enc_b(w, off))
                fall = next((x for x, k in edges if k in ("fall", "call")), None)
                if fall is None:
                    problems.append(("no_fall", last_a))
                else:
                    put_b(extra_addr, addr_map.get(fall, fall))
            elif kind == "cond":
                fall = next((x for x, k in edges if k == "fall"), None)
                taken = next((x for x, k in edges if k == "cond"), None)
                nf = addr_map.get(fall, fall)
                nt = addr_map.get(taken, taken)
                if fall is None or taken is None:
                    problems.append(("cond_missing_edge", last_a))
                elif wide_cond:
                    # 两个出口都用 B(±128MB)绕过去, 条件指令只跳到本地 +8,
                    # 这样 TBZ(±32KB)/B.cond(±1MB) 永远不会越界
                    put(n, self._enc_inv_cond(w, 8))
                    put_b(extra_addr, nt)
                    put_b(extra_addr + 4, nf)
                elif self._cond_fits(w, nf - n):
                    # 条件取反 -> fall(近距离, 条件指令可达), 未取反走 B -> taken
                    put(n, self._enc_inv_cond(w, nf - n))
                    put_b(extra_addr, nt)
                elif self._cond_fits(w, nt - n):
                    put(n, self._enc_inv_cond(w, nt - n))
                    put_b(extra_addr, nf)
                else:
                    problems.append(("cond_range", last_a))
            else:   # plain / BLR: 补一条 B 到 fall-through
                put_simple(last_a, n, w)
                fall = next((x for x, k in edges if k in ("fall", "call")), None)
                if fall is None:
                    problems.append(("no_fall", last_a))
                else:
                    put_b(extra_addr, addr_map.get(fall, fall))

        if problems:
            return None, problems, warnings

        return {
            "entry": entry,
            "order": [blk[0][0] for blk in blocks],
            "blocks": blocks,
            "addr_map": addr_map,
            "code": bytes(code),
            "code_end": code_end,
            "islands": {t: v[0] for t, v in islands.items()},
            "island_blob": bytes(islands_blob),
            "island_base": island_base,
            "warnings": warnings,
        }, [], warnings

    def _build(self, entry, cave_base, allow_br=True):
        """条件分支越界(cond_range)时, 自动改用"宽模式"重试:
        两个出口都用 B 绕过去, 条件指令只跳本地 +8"""
        res, probs, warns = self.build_function(entry, cave_base, allow_br)
        if probs and any(p[0] == "cond_range" for p in probs):
            res2, probs2, warns2 = self.build_function(entry, cave_base, allow_br,
                                                       wide_cond=True)
            if not probs2:
                return res2, [], warns2
        return res, probs, warns

    # ---- 生成新 so ----
    def compute_cave(self):
        """计算新段的虚拟地址/文件偏移(都按页对齐, 保证页同余)"""
        phdrs = self._parse_phdrs(self.elf.data)
        max_end = max(p["va"] + p["memsz"] for p in phdrs if p["type"] == PT_LOAD)
        cave_base = align_up(max_end, 0x1000)
        cave_file = align_up(len(self.elf.data), 0x1000)
        return cave_base, cave_file, phdrs

    def layout(self, entries, cave_base, allow_br=True):
        """按顺序为每个入口分配 cave 内的基址并完成编码"""
        results = []
        problems_all = []
        cur_base = cave_base
        for entry in entries:
            res, problems, _ = self._build(entry, cur_base, allow_br)
            if problems:
                problems_all.append({"entry": entry, "problems": problems})
                print("[!] 0x%X 跳过: %s" % (entry, problems[:6]))
                continue
            res["cave_base"] = cur_base
            res["new_entry"] = res["addr_map"][entry]
            results.append(res)
            cur_base = align_up(res["island_base"] + len(res["island_blob"]), 0x10)
            print("[+] 0x%X: 块=%d 指令=%d 新入口=0x%X 字面量岛=%d 代码字节=%d"
                  % (entry, len(res["order"]), len(res["addr_map"]),
                     res["new_entry"], len(res["islands"]), len(res["code"])))
        return results, problems_all

    def patch(self, entries, out_path, phdr_index=None, allow_br=True):
        data = bytearray(self.elf.data)
        cave_base, cave_file, phdrs = self.compute_cave()
        print("[*] 新段: vaddr=0x%X file=0x%X (原文件 0x%X)"
              % (cave_base, cave_file, len(data)))

        results, problems_all = self.layout(entries, cave_base, allow_br)
        if not results:
            print("[!] 没有可还原的函数")
            return None
        return self._emit(results, out_path, cave_base, cave_file, phdrs, phdr_index,
                          problems_all, {"mode": "single"})

    # ---- 批量还原 ----
    def batch(self, out_path, phdr_index=None, entries=None, min_insns=8,
              max_insns=20000, max_funcs=None, allow_br=True):
        """全文件扫描所有函数入口, 逐个尝试还原, 统一写入一个新 RX 段
        适合"一次处理很多混淆函数"的场景"""
        cave_base, cave_file, phdrs = self.compute_cave()
        skipped = Counter()
        if entries is None:
            # 可信入口: 真实栈序言/PAC/BTI; 加上"从可信入口实际走到的"BL 目标
            # (数据区里伪装成 BL 的假目标不会被走到, 因此被自动过滤)
            reached = self.discover_reached()
            base = sorted(set(self.real_prologues) | set(self.called))
            entries = []
            for e in base:
                if e in self.real_prologues or e in reached:
                    entries.append(e)
                else:
                    skipped["unreached_bl_target"] += 1
            print("[*] 可信入口 %d + BL目标 %d -> 采用 %d (过滤假BL目标 %d)"
                  % (len(self.real_prologues), len(self.called), len(entries),
                     skipped["unreached_bl_target"]))
        print("[*] 候选入口 %d 个; 新段 vaddr=0x%X file=0x%X"
              % (len(entries), cave_base, cave_file))

        results = []
        fails = []
        cur = cave_base
        t0 = time.time()
        for i, e in enumerate(entries):
            if max_funcs and len(results) >= max_funcs:
                break
            blk = self.rb.block(e)
            if not blk:
                skipped["undecodable_entry"] += 1
                continue
            if self.rb.is_plt_block(blk):
                skipped["thunk_or_plt"] += 1
                continue
            res, probs, _warns = self._build(e, cur, allow_br=allow_br)
            if probs:
                fails.append((e, probs[0][0]))
                continue
            n_insn = len(res["addr_map"])
            if n_insn < min_insns:
                skipped["too_small"] += 1
                continue
            if n_insn > max_insns:
                skipped["too_big"] += 1
                continue
            res["cave_base"] = cur
            res["new_entry"] = res["addr_map"][e]
            results.append(res)
            cur = align_up(res["island_base"] + len(res["island_blob"]), 0x10)
            if (i + 1) % 200 == 0 or i + 1 == len(entries):
                print("  ... 扫描 %d/%d 已还原 %d 失败 %d 跳过 %d %.0fs"
                      % (i + 1, len(entries), len(results), len(fails),
                         sum(skipped.values()), time.time() - t0))

        if not results:
            print("[!] 没有可还原的函数")
            return None

        reasons = Counter(r for _, r in fails)
        print("[*] 还原 %d 个函数 / 共 %d 条指令 / 新段 %.2f MB, 耗时 %.0fs"
              % (len(results), sum(len(r["addr_map"]) for r in results),
                 (cur - cave_base) / 1048576.0, time.time() - t0))
        print("[*] 跳过原因: %s" % dict(skipped))

        out = self._emit(results, out_path, cave_base, cave_file, phdrs, phdr_index,
                         [{"entry": e, "reason": r} for e, r in fails],
                         {"mode": "batch", "candidates": len(entries),
                          "ok": len(results), "failed": len(fails),
                          "skipped": dict(skipped), "fail_reasons": dict(reasons)})
        self._write_report(out, results, fails, reasons, len(entries), skipped)
        return out

    def _write_report(self, out_path, results, fails, reasons, candidates, skipped):
        path = out_path + ".report.txt"
        with open(path, "w", encoding="utf-8") as f:
            f.write("批量还原报告\n")
            f.write("源文件: %s\n输出: %s\n" % (self.so_path, out_path))
            f.write("候选入口: %d  成功: %d  失败: %d  跳过: %d\n\n"
                    % (candidates, len(results), len(fails), sum(skipped.values())))
            f.write("-- 跳过原因 --\n")
            for k, v in skipped.most_common():
                f.write("  %-24s %d\n" % (k, v))
            f.write("\n-- 失败原因统计 --\n")
            for k, v in reasons.most_common():
                f.write("  %-24s %d\n" % (k, v))
            f.write("\n-- 成功列表 entry new_entry blocks insns BR_exit --\n")
            for r in results:
                brn = sum(1 for w in r["warnings"] if w[0] == "BR_exit")
                f.write("0x%X 0x%X %d %d %d\n"
                        % (r["entry"], r["new_entry"], len(r["order"]),
                           len(r["addr_map"]), brn))
            f.write("\n-- 失败列表 --\n")
            for e, reason in fails:
                f.write("0x%X %s\n" % (e, reason))
        print("[+] 报告: %s" % path)

    # ---- 写出新 so ----
    def _emit(self, results, out_path, cave_base, cave_file, phdrs, phdr_index,
              problems_all, meta):
        # 按布局记录拼装代码块(与 build_function 中的地址严格一致)
        blob = bytearray()
        for res in results:
            pad = res["cave_base"] - cave_base - len(blob)
            if pad > 0:
                blob.extend(b"\0" * pad)
            blob.extend(res["code"])
            pad = res["island_base"] - cave_base - len(blob)
            if pad > 0:
                blob.extend(b"\0" * pad)
            blob.extend(res["island_blob"])

        out = bytearray(self.elf.data)
        if len(out) < cave_file:
            out.extend(b"\0" * (cave_file - len(out)))
        out.extend(blob)
        # 文件必须至少覆盖到 cave 段的末尾(按页补齐), 否则 mmap 最后一页会 SIGBUS
        seg_size = align_up(len(blob), 0x10)
        if len(out) < cave_file + seg_size:
            out.extend(b"\0" * (cave_file + seg_size - len(out)))
        align_end = align_up(len(out), 0x1000)
        if len(out) < align_end:
            out.extend(b"\0" * (align_end - len(out)))

        # 打入口补丁: 原入口第一条改成 B 新入口
        patched = 0
        for res in results:
            old_entry = res["entry"]
            new_entry = res["new_entry"]
            off = self.elf.v2o(old_entry)
            if off is None:
                problems_all.append({"entry": old_entry, "problems": [("entry_unmapped", old_entry)]})
                continue
            delta = new_entry - old_entry
            if delta % 4 or not (-(1 << 27) <= delta < (1 << 27)):
                problems_all.append({"entry": old_entry, "problems": [("entry_range", old_entry)]})
                continue
            struct.pack_into("<I", out, off, 0x14000000 | ((delta >> 2) & 0x03FFFFFF))
            patched += 1

        # 新增 PT_LOAD: 复用 PT_GNU_RELRO / PT_NOTE / PT_GNU_EH_FRAME
        idx = phdr_index if phdr_index is not None else self._pick_phdr(phdrs)
        ph = phdrs[idx]
        self._write_phdr(out, ph["off_phdr"], PT_LOAD, 5, cave_file, cave_base,
                         cave_base, seg_size, seg_size, 0x1000)
        print("[+] 复用 program header #%d (%s) -> 新 PT_LOAD RX: vaddr=0x%X file=0x%X size=0x%X"
              % (idx, ph["type_name"], cave_base, cave_file, seg_size))

        with open(out_path, "wb") as f:
            f.write(out)

        mapinfo = {
            "src": self.so_path,
            "out": out_path,
            "cave_vaddr": cave_base,
            "cave_file_off": cave_file,
            "cave_size": seg_size,
            "patched_entries": patched,
            "function": [{"entry": res["entry"], "new_entry": res["new_entry"],
                          "code_end": res["code_end"],
                          "island_base": res["island_base"],
                          "blocks": len(res["order"]), "insns": len(res["addr_map"]),
                          "warnings": [w[0] for w in res["warnings"]]} for res in results],
            "problems": problems_all,
        }
        mapinfo.update(meta)
        with open(out_path + ".map.json", "w", encoding="utf-8") as f:
            json.dump(mapinfo, f, ensure_ascii=False, indent=2)

        print("[+] 已生成: %s (%.1f MB), 入口已 patch %d 个"
              % (out_path, os.path.getsize(out_path) / 1048576.0, patched))
        return out_path

    # ---- 辅助: phdr ----
    def _parse_phdrs(self, data):
        e_phoff = struct.unpack_from("<Q", data, 32)[0]
        e_phentsize, e_phnum = struct.unpack_from("<HH", data, 54)
        out = []
        names = {PT_LOAD: "PT_LOAD", PT_GNU_RELRO: "PT_GNU_RELRO",
                 PT_GNU_EH_FRAME: "PT_GNU_EH_FRAME", PT_NOTE: "PT_NOTE", 6: "PT_PHDR",
                 2: "PT_DYNAMIC", 1685382481: "PT_GNU_STACK"}
        for i in range(e_phnum):
            off = e_phoff + i * e_phentsize
            t, fl, o, va, pa, fsz, msz, al = struct.unpack_from("<IIQQQQQQ", data, off)
            out.append(dict(idx=i, off_phdr=off, type=t, type_name=names.get(t, hex(t)),
                            flags=fl, off=o, va=va, filesz=fsz, memsz=msz, align=al))
        return out

    @staticmethod
    def _pick_phdr(phdrs):
        for pref in (PT_GNU_RELRO, PT_NOTE, PT_GNU_EH_FRAME):
            for p in phdrs:
                if p["type"] == pref:
                    return p["idx"]
        raise RuntimeError("找不到可复用的 program header")

    @staticmethod
    def _write_phdr(buf, off, p_type, flags, file_off, vaddr, paddr, filesz, memsz, align):
        struct.pack_into("<IIQQQQQQ", buf, off,
                         p_type, flags, file_off, vaddr, paddr, filesz, memsz, align)


def main():
    ap = argparse.ArgumentParser(description="把函数切片还原成连续函数并生成新 so(支持批量)")
    ap.add_argument("--so", required=True)
    ap.add_argument("--entry", type=lambda x: int(x, 0), action="append", default=[],
                    help="指定逻辑函数入口, 可重复; 批量模式下不填则自动扫描")
    ap.add_argument("--batch", action="store_true",
                    help="批量: 自动扫描全文件所有函数入口并全部还原")
    ap.add_argument("--out", default=None)
    ap.add_argument("--phdr", type=int, default=None, help="复用哪个 program header 下标")
    ap.add_argument("--min-insns", type=int, default=8, help="批量时忽略小于该指令数的函数")
    ap.add_argument("--max-insns", type=int, default=20000, help="批量时忽略大于该指令数的函数")
    ap.add_argument("--max-funcs", type=int, default=0, help="批量时最多还原多少个(0=不限)")
    ap.add_argument("--strict-br", action="store_true",
                    help="含间接跳转 BR(跳表) 的函数直接跳过(默认允许, 记为部分还原)")
    ap.add_argument("--dry-run", action="store_true", help="只分析不写文件")
    args = ap.parse_args()

    allow_br = not args.strict_br
    p = Patcher(args.so)

    if args.batch:
        if args.dry_run:
            if args.entry:
                entries = args.entry
            else:
                reached = p.discover_reached()
                entries = sorted(e for e in (set(p.real_prologues) | set(p.called))
                                 if e in p.real_prologues or e in reached)
            print("[*] 候选入口 %d 个" % len(entries))
            ok = bad = 0
            reasons = Counter()
            for e in entries:
                if args.max_funcs and ok + bad >= args.max_funcs:
                    break
                blk = p.rb.block(e)
                if not blk or p.rb.is_plt_block(blk):
                    continue
                res, probs, _ = p._build(e, 0x31A000, allow_br=allow_br)
                if probs:
                    bad += 1
                    reasons[probs[0][0]] += 1
                else:
                    ok += 1
            print("[*] 可还原 %d, 失败 %d" % (ok, bad))
            for k, v in reasons.most_common():
                print("    %-24s %d" % (k, v))
            return
        out = args.out or (os.path.splitext(args.so)[0] + "_unsplit_batch.so")
        p.batch(out, phdr_index=args.phdr, entries=(args.entry or None),
                min_insns=args.min_insns, max_insns=args.max_insns,
                max_funcs=args.max_funcs or None, allow_br=allow_br)
        return

    if not args.entry:
        print("[!] 单入口模式请给 --entry 0x...; 批量模式请加 --batch")
        return

    entries = args.entry
    for e in entries:
        blocks, problems, warnings = p.collect(e)
        insns = sum(len(b) for b in blocks)
        print("[*] 0x%X: 基本块=%d 指令=%d 问题=%s 警告=%s"
              % (e, len(blocks), insns,
                 problems[:5] if problems else "无",
                 warnings[:3] if warnings else "无"))

    if args.dry_run:
        cave_base, cave_file, _ = p.compute_cave()
        print("[*] 新段将放在 vaddr=0x%X file=0x%X" % (cave_base, cave_file))
        results, problems_all = p.layout(entries, cave_base, allow_br)
        for r in results:
            print("[+] 0x%X 可还原: 块=%d 指令=%d 代码=%dB 岛=%d 新入口=0x%X"
                  % (r["entry"], len(r["order"]), len(r["addr_map"]),
                     len(r["code"]), len(r["islands"]), r["new_entry"]))
        for info in problems_all:
            print("[!] 0x%X 无法还原: %s" % (info["entry"], info["problems"][:8]))
        return

    out = args.out or (os.path.splitext(args.so)[0] + "_unsplit.so")
    p.patch(entries, out, phdr_index=args.phdr, allow_br=allow_br)


if __name__ == "__main__":
    main()

# 单入口:
# python unsplit_patch.py --so "原.so" --entry 0x54510 --dry-run
# 批量(推荐):
# python unsplit_patch.py --so "原.so" --batch --max-funcs 200
# python unsplit_patch.py --so "原.so" --batch --min-insns 20 --strict-br