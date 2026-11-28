# -*- coding: utf-8 -*-
"""
slice_rebuild.py —— 离线版: 函数切片(碎片函数/共用尾块) 识别与"逻辑函数"还原
================================================================================
不依赖 IDA，直接分析 .so：
    1. 用 PT_LOAD 解析 ELF64(绕过被篡改的 Section Header)
    2. 结构化扫描全 .text: 栈序言入口、`B` 尾跳、`BL` 调用目标
    3. 识别切片: 无栈序言 + 被尾跳进入 + 无 BL 调用者
    4. 从逻辑函数入口出发，把尾跳进入的切片就地内联展开，输出
       "逻辑函数 -> 切片序列" 报告 + 线性化反汇编清单
    5. 可选 --engine: 复用 ../对抗OLLVM混淆/funcEngine.py 做符号执行，
       把未解析的间接 BR 也接入切片图

用法示例:
    python slice_rebuild.py --so libsgmainso.so --dump 0x175744
    python slice_rebuild.py --so libsgmainso.so --scan-top 20
    python slice_rebuild.py --so libsgmainso.so --scan-top 20 --engine
"""
# python slice_rebuild.py --so libsgmainso-6.8.261102.all_patched.so --scan-top 20
import os
import sys
import json
import logging
import struct
import argparse
from collections import defaultdict

import pyparsing

if not hasattr(pyparsing, "operatorPrecedence"):
    pyparsing.operatorPrecedence = pyparsing.infixNotation

logging.getLogger("asmblock").setLevel(logging.ERROR)
logging.getLogger("disasm").setLevel(logging.ERROR)

from miasm.analysis.binary import Container
from miasm.analysis.machine import Machine
from miasm.core.locationdb import LocationDB

logging.disable(logging.WARNING)   # 屏蔽 miasm 大量 "cannot disasm" 噪声

# ----------------------------------------------------------------------------
# 常量
# ----------------------------------------------------------------------------
EXEC = 0x1
STP_X29X30_PRE = 0xA9800000          # STP X29, X30, [SP, #-imm]!
SUB_SP_SP = 0xD1000000               # SUB SP, SP, #imm
PACIASP = 0xD503233F
PACIBSP = 0xD503237F
BTI_C = 0xD503245F

COND_PREFIX = ("B.", "CB", "TB")
RET_MN = ("RET", "RETAA", "RETAB")
CALL_MN = ("BL", "BLR")
NO_TARGET_MN = RET_MN + ("BR", "TBL", "UDF")


# ----------------------------------------------------------------------------
# ELF64 解析
# ----------------------------------------------------------------------------
class ElfImage(object):
    def __init__(self, path):
        self.path = path
        with open(path, "rb") as f:
            self.data = f.read()
        if self.data[:4] != b"\x7fELF" or self.data[4] != 2:
            raise ValueError("不是 ELF64 文件: %s" % path)
        self.loads = []      # (vaddr, off, filesz, flags)
        self.dyn = None
        self.bss = None
        self._parse_phdr()
        self._parse_dynamic()

    def _parse_phdr(self):
        d = self.data
        e_phoff = struct.unpack_from("<Q", d, 32)[0]
        e_phentsize, e_phnum = struct.unpack_from("<HH", d, 54)
        for i in range(e_phnum):
            off = e_phoff + i * e_phentsize
            p_type, p_flags, p_offset, p_vaddr, _, p_filesz, p_memsz, _ = \
                struct.unpack_from("<IIQQQQQQ", d, off)
            if p_type == 1:  # PT_LOAD
                self.loads.append((p_vaddr, p_offset, p_filesz, p_flags))
                if p_memsz > p_filesz:
                    self.bss = (p_vaddr + p_filesz, p_vaddr + p_memsz)
            elif p_type == 2:  # PT_DYNAMIC
                self.dyn = (p_offset, p_filesz)

    def _parse_dynamic(self):
        self.relocs = {}
        if not self.dyn:
            return
        dyn_off, dyn_size = self.dyn
        rela = relasz = 0
        relaent = 24
        pos = dyn_off
        while pos + 16 <= dyn_off + dyn_size:
            tag, val = struct.unpack_from("<qQ", self.data, pos)
            pos += 16
            if tag == 0:
                break
            if tag == 7:
                rela = val
            elif tag == 8:
                relasz = val
            elif tag == 9:
                relaent = val
        if rela and relasz:
            off = self.v2o(rela)
            if off is not None:
                for i in range(relasz // relaent):
                    r_off, r_info, r_add = struct.unpack_from("<QQq", self.data, off + i * relaent)
                    if (r_info & 0xFFFFFFFF) == 1027:      # R_AARCH64_RELATIVE
                        self.relocs[r_off] = r_add

    def v2o(self, vaddr):
        for seg_va, seg_off, filesz, _ in self.loads:
            if seg_va <= vaddr < seg_va + filesz:
                return seg_off + (vaddr - seg_va)
        return None

    def read(self, vaddr, size):
        off = self.v2o(vaddr)
        if off is None:
            return None
        return self.data[off:off + size]

    def u32(self, vaddr):
        b = self.read(vaddr, 4)
        if b is None or len(b) < 4:
            return None
        return struct.unpack("<I", b)[0]

    def exec_segments(self):
        return [(va, off, filesz) for va, off, filesz, fl in self.loads if fl & EXEC]

    def in_exec(self, addr):
        for va, off, filesz in self.exec_segments():
            if va <= addr < va + filesz:
                return True
        return False


# ----------------------------------------------------------------------------
# 全局结构扫描 (纯 struct, 快)
# ----------------------------------------------------------------------------
def is_prologue_insn(w):
    if w is None:
        return False
    # SUB SP, SP, #imm
    if (w & 0xFFC003FF) == 0xD10003FF:
        return True
    # STP X29, X30, [SP, #-imm]!   (pre-index)
    if (w & 0xFFC07FFF) == 0xA9807BFD:
        return True
    if w in (PACIASP, PACIBSP):
        return True
    return False


def scan_global(elf):
    """返回 prologues / tail-B 边 / BL 调用目标"""
    prologues = set()
    tail_edges = {}
    called = set()

    for va, off, filesz in elf.exec_segments():
        end = off + filesz
        for o in range(off, end - 4 + 1, 4):
            w = struct.unpack_from("<I", elf.data, o)[0]
            vaddr = va + (o - off)
            if is_prologue_insn(w):
                prologues.add(vaddr)
            # B imm26
            if (w & 0xFC000000) == 0x14000000:
                imm = w & 0x03FFFFFF
                if imm & 0x02000000:
                    imm -= 0x04000000
                t = vaddr + imm * 4
                if elf.in_exec(t):
                    tail_edges[vaddr] = t
            # BL imm26
            elif (w & 0xFC000000) == 0x94000000:
                imm = w & 0x03FFFFFF
                if imm & 0x02000000:
                    imm -= 0x04000000
                t = vaddr + imm * 4
                if elf.in_exec(t):
                    called.add(t)
    return prologues, tail_edges, called


# ----------------------------------------------------------------------------
# 快速位模式解码(只用于全量扫描评分; 最终 TopN 报告仍用 miasm 精确反汇编)
# ----------------------------------------------------------------------------
class FastInsn(object):
    __slots__ = ("name", "kind", "target", "word")

    def __init__(self, name, kind, target, word):
        self.name = name
        self.kind = kind
        self.target = target
        self.word = word

    def __str__(self):
        return self.name


def fast_branch_target(w, pc):
    if (w & 0xFC000000) in (0x14000000, 0x94000000):
        imm = w & 0x03FFFFFF
        return pc + (imm - 0x04000000 if imm & 0x02000000 else imm) * 4
    if (w & 0xFF000010) == 0x54000000 or (w & 0x7E000000) == 0x34000000:
        imm = (w >> 5) & 0x7FFFF
        return pc + (imm - 0x80000 if imm & 0x40000 else imm) * 4
    if (w & 0x7E000000) == 0x36000000:
        imm = (w >> 5) & 0x3FFF
        return pc + (imm - 0x4000 if imm & 0x2000 else imm) * 4
    return None


def fast_classify(w, pc):
    """返回 FastInsn; 无需识别普通指令的具体助记符"""
    if (w & 0xFC000000) == 0x94000000:
        return FastInsn("BL", "call", fast_branch_target(w, pc), w)
    if (w & 0xFC000000) == 0x14000000:
        return FastInsn("B", "b", fast_branch_target(w, pc), w)
    if (w & 0xFFFFFC1F) == 0xD63F0000:
        return FastInsn("BLR", "call", None, w)
    if (w & 0xFFFFFC1F) == 0xD61F0000:
        return FastInsn("BR", "end", None, w)
    if (w & 0xFF000010) == 0x54000000:
        return FastInsn("B.cond", "cond", fast_branch_target(w, pc), w)
    if (w & 0x7E000000) == 0x34000000:
        return FastInsn("CBZ" if not w & 0x01000000 else "CBNZ", "cond",
                        fast_branch_target(w, pc), w)
    if (w & 0x7E000000) == 0x36000000:
        return FastInsn("TBZ" if not w & 0x01000000 else "TBNZ", "cond",
                        fast_branch_target(w, pc), w)
    if (w & 0xFFFFFC1F) == 0xD65F0000 or w in (0xD65F0BFF, 0xD65F0FFF,
                                               0xD69F03E0, 0xD6BF03E0):
        return FastInsn("RET", "end", None, w)
    if (w & 0xFFFF0000) == 0:
        return FastInsn("UDF", "end", None, w)
    if (w & 0xFFFF0000) == 0xD5030000:
        return FastInsn("HINT", "plain", None, w)   # NOP/BTI/PACIASP/PACIBSP...
    return FastInsn("INS", "plain", None, w)


# ----------------------------------------------------------------------------
# 逻辑函数还原
# ----------------------------------------------------------------------------
class Rebuilder(object):
    def __init__(self, elf, mdis, prologues, tail_edges, called, br_targets=None,
                 fast=False):
        self.elf = elf
        self.mdis = mdis
        self.prologues = prologues
        self.called = called
        self.br_targets = br_targets or {}
        self.fast = fast
        self.block_cache = {}
        self.succ_cache = {}

        # 尾跳入度
        self.tail_preds = defaultdict(set)
        for s, t in tail_edges.items():
            if s != t:
                self.tail_preds[t].add(s)
        self.fragments = {}
        for t, preds in self.tail_preds.items():
            if t in prologues or t in called:
                continue
            self.fragments[t] = len(preds)
        self.shared = {a: n for a, n in self.fragments.items() if n > 1}

    # ---- 指令解码 ----
    def _insn(self, addr):
        if self.fast:
            w = self.elf.u32(addr)
            return fast_classify(w, addr) if w is not None else None
        try:
            return self.mdis.dis_instr(addr)
        except Exception:
            return None

    def _target(self, ins):
        if self.fast:
            return ins.target
        """取分支目标: 目标操作数不一定在 args[0]
        (CBZ 是 args[1], TBZ/TBNZ 是 args[2], ADR 是 args[1])
        因此从后往前找带 loc_key 的操作数"""
        try:
            for arg in reversed(ins.args):
                lk = getattr(arg, "loc_key", None)
                if lk is not None:
                    off = self.mdis.loc_db.get_location_offset(lk)
                    if off is not None:
                        return off
        except Exception:
            return None
        return None

    def block(self, addr, limit=1024):
        """从 addr 线性解码一个基本块，返回 [(addr, text, insn)]，缓存"""
        if addr in self.block_cache:
            return self.block_cache[addr]
        out = []
        cur = addr
        for _ in range(limit):
            ins = self._insn(cur)
            if ins is None:
                break
            name = ins.name
            text = str(ins)
            if name == "B" or name.startswith("B.") or name in ("CBZ", "CBNZ", "TBZ", "TBNZ", "BL"):
                t = self._target(ins)
                if t is not None:
                    text += "   ; -> 0x%X" % t
            out.append((cur, text, ins))
            if name in ("B", "BR", "BL", "BLR") or name in RET_MN or name.startswith("B.") \
                    or name in ("CBZ", "CBNZ", "TBZ", "TBNZ", "UDF"):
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
        name = ins.name
        if name == "B":
            t = self._target(ins)
            return [(t, "jump")] if t is not None and self.elf.in_exec(t) else []
        if name == "BR":
            return [(t, "br") for t in self.br_targets.get(last_addr, ())]
        if name in RET_MN or name == "UDF":
            return []
        nxt = last_addr + 4
        if name in ("CBZ", "CBNZ", "TBZ", "TBNZ") or name.startswith("B."):
            res = []
            t = self._target(ins)
            if t is not None and self.elf.in_exec(t):
                res.append((t, "cond"))
            res.append((nxt, "fall"))
            return res
        if name in CALL_MN:
            return [(nxt, "call")]
        return [(nxt, "fall")]

    def is_plt_block(self, blk):
        """PLT/跳板桩: 短块, 以 B/BR 结尾, 同时用到 X16/X17"""
        if len(blk) > 8:
            return False
        if blk[-1][2].name not in ("B", "BR"):
            return False
        if self.fast:
            # 精确匹配常见 PLT 形态: ADRP X16 / LDR X17 / [ADD X16] / BR X17。
            # 不能只检查寄存器字段, 否则普通短块很容易被误判为 PLT。
            if len(blk) > 4:
                return False
            first = blk[0][2].word
            last = blk[-1][2].word
            return ((first & 0x9F00001F) == 0x90000010 and
                    ((last >> 5) & 0x1F) in (16, 17))
        joined = " ".join(t for _, t, _ in blk)
        return "X16" in joined and "X17" in joined

    # ---- 内联展开 ----
    def reconstruct(self, entry, max_lines=4000, max_depth=24, summary_only=False):
        lines = []
        visited = set()
        inlined = []
        shared_used = {}
        expanded_shared = set()
        unresolved = []
        stats = {"insns": 0, "blocks": 0, "hit_limit": False}

        def emit(depth, addr, text, kind):
            if not summary_only:
                lines.append((depth, addr, text, kind))

        def walk(addr, depth, path):
            if len(lines) >= max_lines or stats["insns"] >= max_lines:
                stats["hit_limit"] = True
                return
            if addr in path or depth > max_depth:
                return
            blk = self.block(addr)
            if not blk:
                return
            if self.is_plt_block(blk):
                emit(depth, addr, "; PLT/跳板桩 0x%X (跳过)" % addr, "note")
                return
            stats["blocks"] += 1
            is_slice = (addr != entry) and (addr in self.fragments)
            kind = "slice" if is_slice else ("entry" if addr == entry else "body")
            if is_slice:
                if addr in self.shared and addr in expanded_shared:
                    emit(depth, addr,
                         "; 共享切片 0x%X 已在上文展开(此处省略)" % addr, "note")
                    return
                if addr in self.shared:
                    expanded_shared.add(addr)
                if addr not in inlined:
                    inlined.append(addr)
                if addr in self.shared:
                    shared_used[addr] = self.shared[addr]
                    emit(depth, addr, "---- 内联共享切片 0x%X (被 %d 处尾跳) ----"
                         % (addr, self.shared[addr]), "mark")
                else:
                    emit(depth, addr, "---- 内联切片 0x%X ----" % addr, "mark")
            for a, text, _ in blk:
                if len(lines) >= max_lines or stats["insns"] >= max_lines:
                    stats["hit_limit"] = True
                    return
                visited.add(a)
                emit(depth, a, text, kind)
                stats["insns"] += 1

            last_addr, _, ins = blk[-1]
            name = ins.name
            if name == "BR" and last_addr not in self.br_targets:
                unresolved.append(last_addr)
            nxt_path = path | {addr}
            for t, ekind in self.successors(blk):
                if ekind in ("call", "fall"):
                    walk(t, depth, nxt_path)
                elif t == entry:
                    walk(t, depth, nxt_path)
                else:
                    if t in self.prologues:
                        emit(depth, last_addr,
                             "; 尾调用 -> 0x%X (独立函数，未内联)" % t, "note")
                        continue
                    walk(t, depth + 1, nxt_path)

        walk(entry, 0, frozenset())
        return {
            "entry": entry,
            "lines": lines,
            "visited": visited,
            "inlined": inlined,
            "shared_used": shared_used,
            "unresolved_br": unresolved,
            "stats": stats,
        }

    # ---- 格式化 ----
    def format_reconstruct(self, r):
        out = []
        out.append("#" * 78)
        out.append("# 逻辑函数 0x%X   内联切片 %d 个   指令 %d 条"
                   % (r["entry"], len(r["inlined"]), r["stats"]["insns"]))
        out.append("#" * 78)
        if r["inlined"]:
            out.append("切片序列: " + ", ".join("0x%X" % a for a in r["inlined"]))
        if r["shared_used"]:
            out.append("共享切片: " + ", ".join("0x%X(%d)" % (a, n) for a, n in r["shared_used"].items()))
        if r["unresolved_br"]:
            out.append("未解析 BR: " + ", ".join("0x%X" % a for a in r["unresolved_br"]))
        out.append("-" * 78)
        for depth, addr, text, kind in r["lines"]:
            if kind in ("mark", "note"):
                out.append("  " * depth + text)
            else:
                out.append("  " * depth + "0x%08X  %s" % (addr, text))
        out.append("")
        return out


# ----------------------------------------------------------------------------
# 可选: 用符号执行解出间接 BR
# ----------------------------------------------------------------------------
def resolve_br_by_engine(so_path, entries, engine_dir):
    if not os.path.isdir(engine_dir):
        print("[!] 未找到符号执行引擎目录: %s" % engine_dir)
        return {}
    sys.path.insert(0, engine_dir)
    try:
        from funcEngine import FuncExecutionEngine, load_elf_info
    except Exception as e:
        print("[!] 导入 funcEngine 失败: %s" % e)
        return {}

    loc_db = LocationDB()
    with open(so_path, "rb") as f:
        container = Container.from_stream(f, loc_db)
    machine = Machine("aarch64l")
    mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)
    ira = machine.lifter_model_call(mdis.loc_db)
    relocs, bss = load_elf_info(so_path)

    br_targets = defaultdict(set)
    for entry in entries:
        try:
            sb = FuncExecutionEngine(ira, container=container, so_path=None,
                                     bss_zero=True, follow_calls=False)
            sb.relocs = relocs
            sb.bss_range = bss
            resolved = sb.run_at_into_func(mdis, ira, entry, step=False, max_steps=4000)
            for br, targets in resolved.items():
                br_targets[br].update(targets)
        except Exception as e:
            print("[!] 0x%X 符号执行失败: %s" % (entry, e))
    return br_targets


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="函数切片识别与逻辑函数还原(离线版)")
    ap.add_argument("--so", required=True, help="目标 .so 路径")
    ap.add_argument("--dump", type=lambda x: int(x, 0), default=None,
                    help="只导出指定入口的合并清单, 例如 0x175744")
    ap.add_argument("--entry", type=lambda x: int(x, 0), action="append", default=[],
                    help="指定逻辑函数入口(可重复)")
    ap.add_argument("--scan-top", type=int, default=20, help="自动扫描输出前 N 个逻辑函数")
    ap.add_argument("--prologue-only", action="store_true",
                    help="只扫描栈序言入口(旧行为); 默认连 BL 目标和切片入口一起扫描")
    ap.add_argument("--outdir", default=None, help="输出目录, 默认 <so目录>/切片分析")
    ap.add_argument("--max-lines", type=int, default=4000, help="单函数最大导出行数")
    ap.add_argument("--score-lines", type=int, default=900, help="扫描评分时单函数最大行数")
    ap.add_argument("--engine", action="store_true", help="用 funcEngine 符号执行解间接 BR")
    ap.add_argument("--engine-dir", default=None,
                    help="funcEngine.py 所在目录, 默认 ../对抗OLLVM混淆")
    args = ap.parse_args()

    so_path = args.so
    elf = ElfImage(so_path)
    print("[+] ELF 解析: LOAD 段=%d 重定位=%d BSS=%s" % (len(elf.loads), len(elf.relocs), elf.bss))

    prologues, tail_edges, called = scan_global(elf)
    print("[+] 全局扫描: 栈序言入口=%d  B尾跳=%d  BL目标=%d"
          % (len(prologues), len(tail_edges), len(called)))

    loc_db = LocationDB()
    with open(so_path, "rb") as f:
        container = Container.from_stream(f, loc_db)
    machine = Machine("aarch64l")
    mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)

    entries = list(args.entry)
    if args.dump:
        entries = [args.dump]

    br_targets = {}
    if args.engine:
        engine_dir = args.engine_dir or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "..", "对抗OLLVM混淆")
        engine_dir = os.path.abspath(engine_dir)
        probe = entries if entries else sorted(prologues)[:300]
        print("[*] 符号执行解间接 BR (样本入口 %d 个) ..." % len(probe))
        br_targets = resolve_br_by_engine(so_path, probe, engine_dir)
        print("[+] 解出 %d 处间接 BR" % len(br_targets))

    rb = Rebuilder(elf, mdis, prologues, tail_edges, called, br_targets)
    # 全量扫描只用位模式解码和统计数据, 不生成每条指令的文本;
    # 最终 TopN 再用 miasm 精确反汇编。这样即使扫全部入口也不会被 miasm 拖慢。
    scan_rb = Rebuilder(elf, None, prologues, tail_edges, called, br_targets, fast=True)
    print("[+] 切片统计: 尾跳目标=%d (共享=%d, 离线无函数边界, 含函数内 goto)"
          % (len(rb.fragments), len(rb.shared)))

    outdir = args.outdir or os.path.join(os.path.dirname(os.path.abspath(so_path)), "切片分析")
    if not os.path.isdir(outdir):
        os.makedirs(outdir)

    results = []
    scan_stats = {}
    if entries:
        for e in entries:
            r = rb.reconstruct(e, max_lines=args.max_lines)
            results.append(r)
            path = os.path.join(outdir, "逻辑函数_0x%X.txt" % e)
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(rb.format_reconstruct(r)))
            print("\n".join(rb.format_reconstruct(r)))
            print("[+] 已写入: %s" % path)
    else:
        # 候选入口 = 栈序言 + BL 目标 + 所有切片入口。
        # 按这个优先级扫描; 已被前面函数覆盖的地址不再重复展开。
        candidates = sorted(prologues)
        skipped_covered = 0
        if not args.prologue_only:
            rest = (set(called) | set(rb.fragments)) - set(prologues)
            candidates += sorted(rest)
        print("[*] 自动扫描: 候选入口 %d 个(序言 %d + 其余 BL/切片入口 %d), 快速模式 ..."
              % (len(candidates), len(prologues),
                 0 if args.prologue_only else len(candidates) - len(prologues)))
        all_res = []
        covered = set()
        expanded = 0
        for i, e in enumerate(candidates):
            # 序言入口全部扫描; 只有额外的 BL/切片候选才做覆盖去重。
            if e not in prologues and e in covered:
                skipped_covered += 1
                continue
            try:
                r = scan_rb.reconstruct(e, max_lines=args.score_lines,
                                        summary_only=True)
            except Exception:
                continue
            expanded += 1
            covered.update(r["visited"])
            if r["inlined"]:
                all_res.append(r)
            if (i + 1) % 500 == 0:
                print("    ... %d/%d (已展开 %d, 跳过已覆盖 %d)"
                      % (i + 1, len(candidates), expanded, skipped_covered))
        print("[+] 扫描完成: 实际展开 %d, 跳过已覆盖 %d, 有切片 %d"
              % (expanded, skipped_covered, len(all_res)))
        scan_stats = {"candidates": len(candidates), "expanded": expanded,
                      "skipped_covered": skipped_covered, "with_slices": len(all_res)}
        all_res.sort(key=lambda r: (-len(r["inlined"]), -r["stats"]["insns"]))
        # 快速扫描只负责缩小范围; 对高分候选做 miasm 精确复核后重新排序,
        # 避免快速评分与精确反汇编的少量差异把旧入口挤出 TopN。
        verify_count = max(100, args.scan_top * 5) if args.scan_top > 0 else len(all_res)
        scored = all_res[:verify_count]
        verified = []
        for sr in scored:
            try:
                r = rb.reconstruct(sr["entry"], max_lines=args.max_lines)
                if not r["lines"]:
                    r = scan_rb.reconstruct(sr["entry"], max_lines=args.max_lines)
            except Exception:
                r = scan_rb.reconstruct(sr["entry"], max_lines=args.max_lines)
            verified.append(r)
        verified.sort(key=lambda r: (-len(r["inlined"]), -r["stats"]["insns"]))
        results = verified[:args.scan_top] if args.scan_top > 0 else verified
        print("[+] TopN 精确复核: %d 个候选" % len(scored))

        lines = []
        lines.append("=" * 78)
        lines.append("函数切片分析总览")
        lines.append("=" * 78)
        lines.append("栈序言入口   : %d" % len(prologues))
        lines.append("B 尾跳       : %d" % len(tail_edges))
        lines.append("疑似切片     : %d (共享 %d, 含函数内 goto)" % (len(rb.fragments), len(rb.shared)))
        if scan_stats:
            lines.append("扫描候选     : %d (实际展开 %d, 跳过已覆盖 %d)"
                         % (scan_stats["candidates"], scan_stats["expanded"],
                            scan_stats["skipped_covered"]))
        lines.append("")
        if rb.shared:
            lines.append("共享切片 Top20 (被多处尾跳 -> 典型 outlined function):")
            for a, n in sorted(rb.shared.items(), key=lambda kv: -kv[1])[:20]:
                lines.append("    0x%-8X 被 %d 处尾跳" % (a, n))
            lines.append("")
        lines.append("被切片的逻辑函数(按内联切片数排序):")
        for r in results:
            lines.append("    入口 0x%-8X  内联切片 %-3d 基本块 %-4d 指令 %-5d"
                         % (r["entry"], len(r["inlined"]), r["stats"]["blocks"],
                            r["stats"]["insns"]))
        lines.append("")
        for r in results:
            lines.extend(rb.format_reconstruct(r))
            lines.append("")

        report = os.path.join(outdir, "切片分析报告.txt")
        with open(report, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        for r in results:
            path = os.path.join(outdir, "逻辑函数_0x%X.txt" % r["entry"])
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(rb.format_reconstruct(r)))
        for r in results:
            print("    入口 0x%-8X 内联切片=%-3d 指令=%d"
                  % (r["entry"], len(r["inlined"]), r["stats"]["insns"]))
        print("[+] 报告已写入: %s" % report)

    meta = {
        "so": so_path,
        "prologues": len(prologues),
        "tail_jumps": len(tail_edges),
        "slices": len(rb.fragments),
        "shared_slices": len(rb.shared),
        "br_resolved": len(br_targets),
        "scan": scan_stats,
        "logical_functions": [
            {"entry": r["entry"], "slices": r["inlined"], "insns": r["stats"]["insns"]}
            for r in results
        ],
    }
    with open(os.path.join(outdir, "切片分析.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("[+] JSON 已写入: %s" % os.path.join(outdir, "切片分析.json"))


if __name__ == "__main__":
    main()
# python slice_rebuild.py --so "C:\Users\Administrator\Documents\xwechat_files\wxid_1tyoytahus1m22_2da8\msg\file\2026-11\libsgmainso-6.7.260202.patched.so" --scan-top 20
# python slice_rebuild.py --so libsgmainso.so --scan-top 20
