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
    - 函数体内有间接跳转 BR / BRAA(跳表/动态分派)，无法静态确定完整块集合
    - 字面量池项带重定位(R_AARCH64_RELATIVE)，搬走会丢重定位
    - ADR 目标超出 ±1MB 且无法改写
    - 分支目标未 4 字节对齐(重叠指令/花指令)，不猜测，直接放弃该边
    - 入口既不是可靠函数起点、也不是真实调用目标时，拒绝改写入口

兼容范围(全部是"静态搬运", 不做语义还原):
    - 基本块解码使用纯位模式实现(WordRebuilder)，不依赖 miasm，
      因此 PAC/BTI/SVE 等 miasm 不认识的新指令、以及任意自定义混淆
      指令都能被当作普通 4 字节指令搬运
    - 支持 PAC 间接分支 BRAA/BRAB/BLRAA/BLRAB/RETAA/RETAB
    - 支持 BRK/HLT 陷阱指令作为块终止
    - 批量模式下只信任"真实栈序言/PAC/BTI"入口和从它们实际走到的 BL 目标，
      数据区里伪装成 BL 的假目标会被自动过滤(否则会 patch 坏常量池)
    - ADR 目标在函数外时自动改写为 ADRP+ADD，避免 ±1MB 越界
    - ADRP 超出 ±4GB 时改写为 MOVZ/MOVK 直接物化 64 位地址(占 16 字节, 不占额外寄存器)
    - B/BL 目标超出 ±128MB 时改写为 MOVZ/MOVK X16 + BR/BLR X16(占 20 字节)
    - 超出 ±1MB 的字面量池自动复制为"字面量岛"
    - 每个函数编码完成后会再反汇编复核一次, 分支/字面量目标无法解析就丢弃该函数
    - 写出前自检(新段范围 + 入口补丁)，任何一项不满足都拒绝写文件

边界(必须明确, 不要误用):
    - 本工具只做"物理布局还原", 不等于反混淆的语义还原
    - VMP(自研或商业)的 VM 派发器 / opcode / handler 表仍需单独分析;
      把 VM 函数搬进新段只会得到"能跑但依然虚拟化"的代码, 不叫还原
    - 花指令、重叠指令一旦进入真实控制流就无法静态确定, 工具选择拒绝而不是猜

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
import bisect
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

def is_pac_br(w):
    """BRAA / BRAB / BRAAZ / BRABZ —— 带指针认证的间接跳转
    mask 0xFFFFFC00 同时清掉 Rn[9:5] 和 Rm[4:0]"""
    return (w & 0xFFFFFC00) in (0xD71F0800, 0xD71F0C00)

def is_pac_blr(w):
    """BLRAA / BLRAB / BLRAAZ / BLRABZ —— 带指针认证的间接调用"""
    return (w & 0xFFFFFC00) in (0xD73F0800, 0xD73F0C00)

def is_indirect_br(w):
    """所有"目标来自寄存器"的间接跳转: BR 以及 PAC 版本"""
    return is_br(w) or is_pac_br(w)

def is_trap(w):
    """BRK / HLT: 用户态不可返回的陷阱, 作为块终止而不是顺序执行"""
    return (w & 0xFFE0001F) in (0xD4200000, 0xD4400000)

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


def adrp_fits(target, pc):
    """ADRP 的 imm21 以页为单位, 有效范围是 ±2^20 页(±4GB)。
    超出时 enc_adr 里的 assert 会抛异常, 直接中断整个批量任务,
    所以必须在编码前先判断。"""
    off = target - (pc & ~0xFFF)
    return off % 0x1000 == 0 and -(1 << 32) <= off < (1 << 32)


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
    if is_pac_blr(w):
        return "BLRAA", "call", None
    if is_blr(w):
        return "BLR", "call", None
    if is_pac_br(w):
        return "BRAA", "end", None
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
    if is_trap(w):
        return "BRK", "end", None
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
        if addr % 4:
            return None                     # AArch64 必须 4 字节对齐, 不对齐说明是花指令/重叠指令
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
            if ins.name in ("BR", "BRAA"):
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
        if blk[-1][2].name not in ("B", "BR", "BRAA"):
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
        self.explicit_entries = set()       # 用户显式 --entry 指定的入口, 不受起点校验限制
        self.allow_unsafe_entries = False   # True 时恢复旧行为, 不做入口起点安全校验
        self._reached_ranges = None         # 可达区间(合并后), 代替百万级地址集合省内存
        self._load_ranges = None
        self.rb = WordRebuilder(self.elf, self.real_prologues)

    def _scan_real_prologues(self):
        """只认可靠的函数入口: STP X29,X30,[SP,#-imm]! / PACIASP / PACIBSP / BTI
        (scan_global 里的 SUB SP,SP 在函数体内也大量出现, 不能当函数边界)"""
        out = set()
        for va, off, filesz in self.elf.exec_segments():
            n = filesz & ~3
            if n <= 0:
                continue
            # 批量解码: iter_unpack 在 C 层完成, 比逐字 unpack_from 快数倍
            buf = self.elf.data[off:off + n]
            for i, (w,) in enumerate(struct.iter_unpack("<I", buf)):
                if (w & 0xFFC07FFF) == 0xA9807BFD or w in (0xD503233F, 0xD503237F, 0xD503245F):
                    out.add(va + 4 * i)
        return out

    def _is_plausible_start(self, addr):
        """判断 addr 是否像"真正的函数起点": 前一条必须是终止指令或填充。

        目的: PACIASP/BTI/STP X29,X30 也可能出现在函数体中间。如果误把它们
        当成入口并改写成 `B`, 会把一条正在执行的真实指令替换掉, 直接破坏原函数。
        这里宁可不处理, 也不破坏。"""
        prev = self.elf.u32(addr - 4)
        if prev is None:
            return True                     # 段首/段边界, 视为起点
        if is_b(prev) or is_ret(prev) or is_eret(prev) or is_udf(prev) or is_trap(prev):
            return True
        if is_br(prev) or is_pac_br(prev):
            return True
        if prev in (0x00000000, 0xD503201F):    # 0 填充 / NOP 填充
            return True
        return False

    def _patch_safe(self, entry):
        """入口改写安全判定: 显式指定 > 真实函数起点 > 真实调用目标"""
        if self.allow_unsafe_entries:
            return True
        if entry in self.explicit_entries:
            return True
        if self._is_plausible_start(entry):
            return True
        if entry in self.called and self._in_reached(entry):
            return True
        return False

    def _safe_entries(self, entries, quiet=False):
        safe = []
        for e in entries:
            if self._patch_safe(e):
                safe.append(e)
            elif not quiet:
                print("[!] 0x%X 跳过: 不像函数起点且不是真实调用目标, 改写入口可能破坏原代码" % e)
        return safe

    def discover_reached(self):
        """从可信入口(真实栈序言 / PACIASP / PACIBSP / BTI)出发走一遍控制流,
        标记所有"确实作为指令被执行到"的地址。

        用途: BL 目标里混有大量数据区里"长得像 BL"的假目标(字面量池),
        直接用会把数据当函数还原、还会patch坏常量; 只有确实从可信入口
        走到的 BL 目标才认为是真函数入口。"""
        if self._reached_ranges is not None:
            return self._reached_ranges
        rb = self.rb
        seen = set()
        spans = []
        stack = list(self.real_prologues)
        while stack:
            a = stack.pop()
            if a in seen:
                continue
            blk = rb.block(a)
            if not blk:
                continue
            seen.add(a)
            spans.append((blk[0][0], blk[-1][0]))   # 用区间代替"逐指令地址集合"
            for t, _kind in rb.successors(blk):
                if t not in seen:
                    stack.append(t)
        # 合并重叠/相邻区间, 之后用二分查询任意地址是否被执行过
        spans.sort()
        merged = []
        for s, e in spans:
            if merged and s <= merged[-1][1] + 4:
                if e > merged[-1][1]:
                    merged[-1] = (merged[-1][0], e)
            else:
                merged.append((s, e))
        self._reached_ranges = merged
        return merged

    def _in_reached(self, addr):
        """addr 是否落在"确实被执行到"的区间内(等价于旧版逐地址 set 成员判定)"""
        ranges = self._reached_ranges
        if not ranges:
            return False
        i = bisect.bisect_right(ranges, (addr, float("inf"))) - 1
        return i >= 0 and ranges[i][0] <= addr <= ranges[i][1]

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
                elif addr % 4:
                    warnings.append(("unaligned_target", addr))
                else:
                    warnings.append(("undecodable_exit", addr))
                continue
            if rb.is_plt_block(blk):
                continue                    # 跳板桩保持外部跳转
            last = blk[-1][2].name
            raw[addr] = blk
            if last in ("BR", "BRAA"):
                warnings.append(("indirect_BR", addr))
            for t, kind in rb.successors(blk):
                if t % 4:
                    warnings.append(("unaligned_target", t))
                    continue                # 不对齐的边不跟, 避免把花指令/数据当成代码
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
        if name in ("RET", "RETAA", "RETAB", "BR", "BRAA", "ERET", "BRK", "UDF"):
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

    def _mapped(self, addr):
        """addr 是否落在任意 PT_LOAD 的 [vaddr, vaddr+memsz) 内。

        不能用 v2o: 那只能覆盖文件字节, 而 ADRP 常指向 .bss 页 —— 运行时有映射、
        文件里没有字节, 用 v2o 判断会把正常函数误判成"目标不可解析"。"""
        if self._load_ranges is None:
            phdrs = self._parse_phdrs(self.elf.data)
            self._load_ranges = [(p["va"], p["va"] + p["memsz"])
                                 for p in phdrs if p["type"] == PT_LOAD]
        return any(s <= addr < e for s, e in self._load_ranges)

    def _verify_emitted(self, addr_map, code, cave_base, island_end):
        """独立复核: 重新解码已生成的机器码, 确认每条 PC 相对指令的目标都能解析。
        目标必须落在"新段/字面量岛"或"原镜像"内; 否则说明搬移过程出错, 直接放弃该函数,
        而不是把一个"看起来成功、实际跑飞"的 SO 写出来。

        校验范围包含所有"目标可从指令里静态算出"的指令: B / BL / B.cond /
        CBZ / CBNZ / TBZ / TBNZ / LDR literal, 以及 B 落到新段内时的对齐。
        分支目标如果落在新段的代码区, 必须是 4 字节对齐; 落在代码区与字面量岛
        之间的对齐填充里则一律判失败(那种地址上没有任何有效指令)。"""
        problems = []
        code_end = cave_base + len(code)

        def branch_ok(t):
            if t is None:
                return False
            if cave_base <= t < code_end:      # 新段代码区: 必须 4 字节对齐
                return (t - cave_base) % 4 == 0
            if cave_base <= t < island_end:    # 字面量岛/填充区: 不能当代码跳进去
                return False
            return self._mapped(t)             # 原镜像(含 BSS)

        def literal_ok(t):
            if t is None:
                return False
            if cave_base <= t < island_end:
                return (t - cave_base) % 4 == 0
            return self._mapped(t)

        for a, n in addr_map.items():
            off = n - cave_base
            if off < 0 or off + 4 > len(code):
                problems.append(("verify_overflow", a))
                break
            w = struct.unpack_from("<I", code, off)[0]
            # ADR/ADRP 不校验: 编译器常用 ADRP 指向"未映射的页基址"+ADD 落到真正地址,
            # 页基址本身不在任何 PT_LOAD 里是正常现象。
            if (is_b(w) or is_bl(w) or is_bcond(w)
                    or is_cbz(w) or is_tbz(w)):
                if not branch_ok(branch_target(w, n)):
                    problems.append(("verify_target", a))
                    break
            elif is_ldr_literal(w):
                if not literal_ok(branch_target(w, n)):
                    problems.append(("verify_literal", a))
                    break
        return problems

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

        # 1) 判断哪些 ADR/ADRP 必须展开(目标在函数外, 搬家后超出原编码范围)
        #    ADR  -> ADRP+ADD(8 字节, 覆盖 ±4GB); 仍超范围 -> MOVZ/MOVK(16 字节, 全 64 位)
        #    ADRP -> MOVZ/MOVK(16 字节)
        insn_addrs = set()
        for blk in blocks:
            for a, _, _ in blk:
                insn_addrs.add(a)
        expand_adr = {}                     # a -> 需要占用的字节数(8 或 16)
        for blk in blocks:
            for a, _, _ in blk:
                w = self.elf.u32(a)
                if w is not None and is_adr(w):
                    t = branch_target(w, a)
                    if t is None or t not in insn_addrs:
                        expand_adr[a] = 8

        # 远距离 B/BL: 目标离新位置超过 ±128MB 时, 终止指令扩成 20 字节
        # MOVZ/MOVK X16 + BR/BLR X16。只影响"跳去原镜像"的外部边,
        # 函数内部的块间跳转始终在同一个新段里, 永远不会触发。
        far_br = set()

        # 2) 布局: 默认 4 字节; 展开的 ADR/ADRP 按 8/16 字节, 块尾按需补跳转。
        #    展开长度会影响后续地址, 进而影响 ADRP 是否越界 / B 是否够近,
        #    因此迭代到稳定。
        def slot_size(a):
            if a in far_br:
                return 20
            return expand_adr.get(a, 4)

        def do_layout():
            plan = []
            addr_map = {}
            cur = cave_base
            for blk in blocks:
                kind = self._term_kind(blk[-1][2].name)
                for a, _, _ in blk:
                    addr_map[a] = cur
                    cur += slot_size(a)
                extra = 2 if (kind == "cond" and wide_cond) else \
                    (1 if kind in ("call", "cond", "plain") else 0)
                extra_addr = cur if extra else None
                cur += 4 * extra
                plan.append((blk, kind, extra_addr))
            return plan, addr_map, cur

        for _ in range(8):
            plan, addr_map, code_end = do_layout()
            changed = False
            for blk in blocks:
                for a, _, _ in blk:
                    w = self.elf.u32(a)
                    if w is None or (a in expand_adr and expand_adr[a] == 16):
                        continue
                    if not (is_adr(w) or is_adrp(w)):
                        continue
                    t = branch_target(w, a)
                    if t is None:
                        continue
                    page = (t & ~0xFFF) if is_adr(w) else t
                    if not adrp_fits(page, addr_map[a]):
                        expand_adr[a] = 16
                        changed = True
            # 远距离 B/BL 判定(只增不减, 保证迭代单调收敛)
            for blk in blocks:
                if self._term_kind(blk[-1][2].name) not in ("b", "call"):
                    continue
                last_a = blk[-1][0]
                if last_a in far_br:
                    continue
                w = self.elf.u32(last_a)
                if w is None:
                    continue
                t = branch_target(w, last_a)
                if t is None:
                    continue
                off = addr_map.get(t, t) - addr_map[last_a]
                if off % 4 == 0 and not (-(1 << 27) <= off < (1 << 27)):
                    far_br.add(last_a)
                    changed = True
            if not changed:
                break
        else:
            # 尺寸一直在变说明布局不收敛, 直接放弃, 不能拿不一致的 addr_map 去编码
            return None, [("layout_unstable", entry)], warnings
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

        def put_addr(n, value, rd):
            """把任意 64 位地址物化到 Xd: MOVZ + 3×MOVK(占 16 字节, 不需要额外寄存器)"""
            v = value & 0xFFFFFFFFFFFFFFFF
            put(n, 0xD2800000 | ((v & 0xFFFF) << 5) | rd)
            put(n + 4, 0xF2A00000 | (((v >> 16) & 0xFFFF) << 5) | rd)
            put(n + 8, 0xF2C00000 | (((v >> 32) & 0xFFFF) << 5) | rd)
            put(n + 12, 0xF2E00000 | (((v >> 48) & 0xFFFF) << 5) | rd)

        def put_veneer(n, target, is_call):
            """远距离 B/BL: MOVZ/MOVK X16 物化目标 + BR/BLR X16(共 20 字节)

            X16(IP0) 是 AAPCS64 的过程间临时寄存器, 尾跳/调用点改写它不会
            破坏任何"调用约定保证存活"的值。"""
            put_addr(n, target, 16)
            put(n + 16, 0xD63F0200 if is_call else 0xD61F0200)

        def put_simple(a, n, w):
            """改写非终止指令中的 PC 相对指令(ADR/ADRP/LDR literal)"""
            if is_adr(w):
                t = branch_target(w, a)
                nt = addr_map.get(t)
                if nt is not None and -(1 << 20) <= nt - n < (1 << 20):
                    put(n, enc_adr(w, nt, n, False))
                    return
                if a in expand_adr and t is not None:
                    rd = w & 0x1F
                    if expand_adr[a] == 16:
                        put_addr(n, t, rd)          # 目标是原镜像地址, 原样物化
                        return
                    page = t & ~0xFFF
                    if not adrp_fits(page, n):
                        put_addr(n, t, rd)          # 8 字节放不下时兜底成 16 字节
                        return
                    # ADR -> ADRP + ADD Xd, Xd, #imm12 (保持绝对地址不变, 无额外寄存器)
                    put(n, enc_adr(w | 0x80000000, page, n, True))
                    put(n + 4, 0x91000000 | ((t & 0xFFF) << 10) | (rd << 5) | rd)
                    return
                problems.append(("adr_range", a))
            elif is_adrp(w):
                t = branch_target(w, a)
                nt = addr_map.get(t, t)
                if adrp_fits(nt, n):
                    put(n, enc_adr(w, nt, n, True))
                else:
                    # 超出 ADRP ±4GB: 直接物化页地址, Xd 值与原 ADRP 完全一致,
                    # 后续 ADD/LDR 的页内偏移语义不变
                    put_addr(n, nt, w & 0x1F)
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
                nt = addr_map.get(t, t)
                if last_a in far_br:
                    put_veneer(n, nt, False)
                else:
                    put_b(n, nt)
            elif kind == "end":
                if is_indirect_br(w):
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
                if last_a in far_br:
                    put_veneer(n, nt, True)
                else:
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

        if not problems:
            problems.extend(self._verify_emitted(addr_map, code, cave_base,
                                                 island_base + len(islands_blob)))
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
    def compute_cave(self, vaddr=None):
        """计算新段的虚拟地址/文件偏移(都按页对齐, 保证页同余)

        vaddr 不为空时用指定地址: 用于样本 BSS 很大、默认位置离原代码超过
        ±128MB 导致 B 一律越界的场景。会拒绝与已有 PT_LOAD 重叠的地址。"""
        phdrs = self._parse_phdrs(self.elf.data)
        if vaddr is not None:
            cave_base = align_up(vaddr, 0x1000)
            for p in phdrs:
                if p["type"] == PT_LOAD and p["va"] <= cave_base < p["va"] + p["memsz"]:
                    raise SystemExit("[!] --cave-vaddr 0x%X 落在已有 PT_LOAD [0x%X,0x%X) 内"
                                     % (cave_base, p["va"], p["va"] + p["memsz"]))
        else:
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

    def patch(self, entries, out_path, phdr_index=None, allow_br=True, cave_vaddr=None):
        entries = self._safe_entries(entries)
        if not entries:
            print("[!] 没有通过入口安全校验的函数")
            return None
        data = bytearray(self.elf.data)
        cave_base, cave_file, phdrs = self.compute_cave(cave_vaddr)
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
              max_insns=20000, max_funcs=None, allow_br=True, cave_vaddr=None,
              report_json=None):
        """全文件扫描所有函数入口, 逐个尝试还原, 统一写入一个新 RX 段
        适合"一次处理很多混淆函数"的场景"""
        cave_base, cave_file, phdrs = self.compute_cave(cave_vaddr)
        skipped = Counter()
        if entries is None:
            # 可信入口: 真实栈序言/PAC/BTI; 加上"从可信入口实际走到的"BL 目标
            # (数据区里伪装成 BL 的假目标不会被走到, 因此被自动过滤)
            self.discover_reached()
            base = sorted(set(self.real_prologues) | set(self.called))
            entries = []
            for e in base:
                if e in self.explicit_entries:
                    entries.append(e)
                elif e in self.real_prologues or self._in_reached(e):
                    if not self._patch_safe(e):
                        skipped["unsafe_entry"] += 1    # 不像函数起点, 改写会破坏原代码
                        continue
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
        fail_problems = {}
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
                fail_problems[e] = probs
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
        self._write_report(out, results, fails, reasons, len(entries), skipped,
                           fail_problems)
        if report_json:
            self._write_report_json(report_json, out, entries, results, fails,
                                    reasons, skipped, fail_problems)
        return out

    def _write_report_json(self, path, out_path, entries, results, fails, reasons,
                           skipped, fail_problems=None):
        """机器可读报告: 便于外层脚本按失败原因筛选/重跑"""
        data = {
            "src": self.so_path,
            "out": out_path,
            "candidates": len(entries),
            "ok": len(results),
            "failed": len(fails),
            "skipped": dict(skipped),
            "fail_reasons": dict(reasons),
            "failed_functions": [
                {"entry": e, "reason": r,
                 "problems": sorted(set(p[0] for p in (fail_problems or {}).get(e, [])))}
                for e, r in fails
            ],
            "functions": [
                {"entry": r["entry"], "new_entry": r["new_entry"],
                 "blocks": len(r["order"]), "insns": len(r["addr_map"]),
                 "warnings": [w[0] for w in r["warnings"]]}
                for r in results
            ],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print("[+] JSON 报告: %s" % path)

    def _write_report(self, out_path, results, fails, reasons, candidates, skipped,
                      fail_problems=None):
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
            f.write("\n-- 失败明细(该函数出现的全部问题类型) --\n")
            for e, _reason in fails:
                ps = (fail_problems or {}).get(e) or []
                names = sorted(set(p[0] for p in ps)) or ["unknown"]
                f.write("0x%X %s\n" % (e, " ".join(names)))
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

        # ---- 写出前自检: 段范围 / 入口补丁有任何异常, 一律拒绝写文件 ----
        cave_end = cave_base + seg_size
        hard = []
        for res in results:
            if res["code_end"] > cave_end:
                hard.append(("cave_overflow", res["entry"]))
            if res["island_base"] + len(res["island_blob"]) > cave_end:
                hard.append(("cave_island_overflow", res["entry"]))
            if not (cave_base <= res["new_entry"] < cave_end):
                hard.append(("new_entry_outside", res["entry"]))
            off = self.elf.v2o(res["entry"])
            if off is None:
                continue
            w = struct.unpack_from("<I", out, off)[0]
            if not is_b(w) or branch_target(w, res["entry"]) != res["new_entry"]:
                hard.append(("entry_patch_mismatch", res["entry"]))
        if len(out) < cave_file + seg_size:
            hard.append(("file_short", len(out)))
        if hard:
            print("[!] 自检失败, 拒绝写出(避免生成损坏的 SO): %s" % hard[:8])
            return None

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
    ap.add_argument("--cave-vaddr", type=lambda x: int(x, 0), default=None,
                    help="指定新段虚拟地址(页对齐); BSS 很大导致默认位置超出 ±128MB 时使用")
    ap.add_argument("--allow-unsafe-entries", action="store_true",
                    help="恢复旧行为: 不校验入口是否为可靠函数起点(可能破坏原代码)")
    ap.add_argument("--dry-run", action="store_true", help="只分析不写文件")
    ap.add_argument("--report-json", default=None,
                    help="输出机器可读 JSON 报告(失败原因统计 + 失败函数明细)")
    args = ap.parse_args()

    allow_br = not args.strict_br
    p = Patcher(args.so)
    p.explicit_entries = set(args.entry)
    p.allow_unsafe_entries = args.allow_unsafe_entries

    if args.batch:
        if args.dry_run:
            if args.entry:
                entries = args.entry
            else:
                p.discover_reached()
                entries = sorted(e for e in (set(p.real_prologues) | set(p.called))
                                 if e in p.real_prologues or p._in_reached(e))
            entries = p._safe_entries(entries, quiet=True)
            print("[*] 候选入口 %d 个" % len(entries))
            ok = bad = 0
            reasons = Counter()
            dry_fails = []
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
                    dry_fails.append({"entry": e, "reason": probs[0][0],
                                      "problems": sorted(set(x[0] for x in probs))})
                else:
                    ok += 1
            print("[*] 可还原 %d, 失败 %d" % (ok, bad))
            for k, v in reasons.most_common():
                print("    %-24s %d" % (k, v))
            if args.report_json:
                with open(args.report_json, "w", encoding="utf-8") as f:
                    json.dump({"src": args.so, "dry_run": True,
                               "candidates": len(entries), "ok": ok, "failed": bad,
                               "fail_reasons": dict(reasons),
                               "failed_functions": dry_fails},
                              f, ensure_ascii=False, indent=2)
                print("[+] JSON 报告: %s" % args.report_json)
            return
        out = args.out or (os.path.splitext(args.so)[0] + "_unsplit_batch.so")
        p.batch(out, phdr_index=args.phdr, entries=(args.entry or None),
                min_insns=args.min_insns, max_insns=args.max_insns,
                max_funcs=args.max_funcs or None, allow_br=allow_br,
                cave_vaddr=args.cave_vaddr, report_json=args.report_json)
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
        cave_base, cave_file, _ = p.compute_cave(args.cave_vaddr)
        print("[*] 新段将放在 vaddr=0x%X file=0x%X" % (cave_base, cave_file))
        results, problems_all = p.layout(entries, cave_base, allow_br)
        for r in results:
            print("[+] 0x%X 可还原: 块=%d 指令=%d 代码=%dB 岛=%d 新入口=0x%X"
                  % (r["entry"], len(r["order"]), len(r["addr_map"]),
                     len(r["code"]), len(r["islands"]), r["new_entry"]))
        for info in problems_all:
            print("[!] 0x%X 无法还原: %s" % (info["entry"], info["problems"][:8]))
        if problems_all:
            hist = Counter(pr[0] for info in problems_all for pr in info["problems"])
            print("[*] 失败原因分布:")
            for k, v in hist.most_common():
                print("    %-24s %d" % (k, v))
        if args.report_json:
            with open(args.report_json, "w", encoding="utf-8") as f:
                json.dump({"src": args.so, "dry_run": True,
                           "candidates": len(entries), "ok": len(results),
                           "failed": len(problems_all),
                           "fail_reasons": dict(Counter(
                               pr[0] for info in problems_all for pr in info["problems"])),
                           "failed_functions": [
                               {"entry": info["entry"],
                                "problems": sorted(set(pr[0] for pr in info["problems"]))}
                               for info in problems_all]},
                          f, ensure_ascii=False, indent=2)
            print("[+] JSON 报告: %s" % args.report_json)
        return

    out = args.out or (os.path.splitext(args.so)[0] + "_unsplit.so")
    p.patch(entries, out, phdr_index=args.phdr, allow_br=allow_br,
            cave_vaddr=args.cave_vaddr)


if __name__ == "__main__":
    main()

# 单入口:
# python unsplit_patch.py --so "原.so" --entry 0x54510 --dry-run
# 批量(推荐):
# python unsplit_patch.py --so "原.so" --batch --max-funcs 200
# python unsplit_patch.py --so "原.so" --batch --min-insns 20 --strict-br
# 新段离原代码太远导致 B 越界时, 自己指定一个近处的页对齐地址:
# python unsplit_patch.py --so "原.so" --batch --cave-vaddr 0x3000000
# 确实需要处理"不像函数起点"的候选时(旧行为, 可能破坏原代码):
# python unsplit_patch.py --so "原.so" --batch --allow-unsafe-entries
# 需要机器可读的失败统计时:
# python unsplit_patch.py --so "原.so" --batch --dry-run --report-json report.json
