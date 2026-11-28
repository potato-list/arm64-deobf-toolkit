# -*- coding: utf-8 -*-
"""
ida_slice_rebuild.py —— 函数切片(碎片函数 / 共用尾块 / outlined function) 识别与还原
====================================================================================
适用场景:
    一个逻辑上的大函数，被混淆(或 LLVM Machine Outliner 式的"代码外提")拆成很多
    小函数/小代码块，通过尾部无条件跳转 `B target` 串联，表现为:
        - 大量 4~0x40 字节的 "函数"
        - 切片入口没有栈序言(SUB SP,SP,#imm / STP X29,X30,[SP,#-..]!)
        - 切片入口只有 `B` 尾跳来源，没有 `BL` 调用者
        - 一个切片被多个不同函数共用(共享尾块 / outlined function)

本脚本做三件事:
    1. 建立全局基本块图(不信任 IDA 的函数边界)，识别"切片"
    2. 从真正的函数入口出发，把尾跳进入的切片"内联"展开，输出 逻辑函数 -> 切片序列 报告
    3. 可选: 重命名切片、在尾跳点/切片入口打注释

用法:
    IDA -> File -> Script file... 选择本文件
    或 IDA 控制台:
        exec(open(r"F:\\...\\函数切片\\ida_slice_rebuild.py", encoding="utf-8").read())

    只分析某个入口并导出该逻辑函数的"合并清单":
        CONFIG["target_entry"] = 0x175744   然后重新运行本脚本
"""
import os
import json
from collections import defaultdict

import idc
import idaapi
import ida_ua
import idautils
import ida_funcs

# ----------------------------------------------------------------------------
# 可调参数
# ----------------------------------------------------------------------------
CONFIG = {
    # 指定入口时只导出该逻辑函数的合并反汇编；None 表示自动扫描全文件
    "target_entry": None,

    # 自动扫描时按"内联切片数量"排序，输出前 N 个逻辑函数
    "auto_top": 30,

    # 自动扫描时每个逻辑函数最多展开多少行(用于评分，防止爆炸)
    "score_lines": 900,

    # 单个逻辑函数导出的最大行数 / 最大内联深度
    "max_lines": 6000,
    "max_depth": 24,

    # 是否重命名切片(不给真正的函数入口改名)
    "rename_fragments": False,

    # 是否在 IDA 里打注释(尾跳点 + 切片入口)
    "annotate": True,

    # 是否为排名靠前的逻辑函数导出合并反汇编清单文件
    "write_listing": True,
}

COND_MN = {
    "B.EQ", "B.NE", "B.LT", "B.GT", "B.HI", "B.LS", "B.GE", "B.LE",
    "B.CS", "B.CC", "B.MI", "B.PL", "B.VS", "B.VC", "B.AL", "B.NV",
    "CBZ", "CBNZ", "TBZ", "TBNZ",
}
TERM_MN = COND_MN | {"B", "BL", "BLR", "BR", "RET", "RETAA", "RETAB", "TBL", "UDF"}
RET_MN = {"RET", "RETAA", "RETAB"}
CALL_MN = {"BL", "BLR"}
NOT_TARGET_MN = RET_MN | {"BR", "TBL", "UDF"}

O_NEAR = 7


def _u32(ea):
    return idc.get_wide_dword(ea) & 0xFFFFFFFF


def _branch_target(ea):
    """取分支指令的目标地址(只认 o_near)，无效返回 None"""
    insn = ida_ua.insn_t()
    if not ida_ua.decode_insn(insn, ea):
        return None
    for i in range(6):
        op = insn.ops[i]
        if op.type == O_NEAR:
            return op.addr
    return None


class SliceGraph(object):
    """全局基本块图 + 切片识别 + 逻辑函数内联展开"""

    def __init__(self):
        self.seg_ranges = []          # [(start, end)]
        self.code = set()             # 所有可执行段内已解码指令地址
        self.mn = {}                  # addr -> mnemonic
        self.target = {}              # branch_end_addr -> target
        self.called = set()           # BL/BLR 目标
        self.func_starts = set()
        self.blocks = {}              # block_start -> block_end(exclusive)
        self.tail_preds = defaultdict(set)   # 切片地址 -> {尾跳来源块}
        self._pro_cache = {}
        self.fragments = set()
        self.shared = {}
        self.orphans = []
        self.roots = []

    # ------------------------------------------------------------------
    # 1. 采集 + 建图
    # ------------------------------------------------------------------
    def build(self):
        for s in idautils.Segments():
            if not (idc.get_segm_attr(s, idc.SEGATTR_PERM) & 1):   # 只要可执行段
                continue
            a, b = idc.get_segm_start(s), idc.get_segm_end(s)
            self.seg_ranges.append((a, b))
            for ea in idautils.Heads(a, b):
                self.code.add(ea)

        leaders = set()
        for ea in self.code:
            m = idc.print_insn_mnem(ea)
            self.mn[ea] = m
            f = ida_funcs.get_func(ea)
            if f is not None and f.start_ea == ea:
                leaders.add(ea)
                self.func_starts.add(ea)
            if m in TERM_MN:
                if m not in NOT_TARGET_MN:
                    t = _branch_target(ea)
                    if t in self.code:
                        leaders.add(t)
                        self.target[ea] = t
                        if m in CALL_MN:
                            self.called.add(t)
                n = ea + 4
                if n in self.code:
                    leaders.add(n)

        # 切分基本块: 下一个 leader 或段尾
        ordered = sorted(x for x in leaders if x in self.code)
        seg_end = {}
        for a, b in self.seg_ranges:
            seg_end[a] = b
        for i, st in enumerate(ordered):
            nxt = ordered[i + 1] if i + 1 < len(ordered) else None
            end = None
            for a, b in self.seg_ranges:
                if a <= st < b:
                    end = min(nxt, b) if (nxt is not None and nxt < b) else b
                    break
            if end is None or end <= st:
                continue
            if (end - 4) not in self.code:
                continue
            self.blocks[st] = end

        # 尾跳(无条件 B) 统计
        for st, end in self.blocks.items():
            last = end - 4
            if self.mn.get(last) != "B":
                continue
            t = self.target.get(last)
            if t in self.blocks and t != st:
                self.tail_preds[t].add(st)

        # thunk / PLT 桩: 以 BR 结尾的块，或 PLT 风格(ADRP/LDR X16/X17 + B)的块，都不是切片
        self.thunks = set()
        for st, end in self.blocks.items():
            if self.mn.get(end - 4) == "BR":
                self.thunks.add(st)
        for st, end in self.blocks.items():
            if end - st > 0x20 or self.mn.get(end - 4) != "B":
                continue
            txt = ",".join(idc.print_operand(a, i) for a in range(st, end, 4) for i in range(3))
            if "X16" in txt and "X17" in txt:
                self.thunks.add(st)
        for _ in range(3):      # B -> thunk 的跳板也视为 thunk
            for st, end in self.blocks.items():
                if st in self.thunks or end - st > 0x10:
                    continue
                if self.mn.get(end - 4) == "B" and self.target.get(end - 4) in self.thunks:
                    self.thunks.add(st)

        def _func_of(a):
            f = ida_funcs.get_func(a)
            return f.start_ea if f else None

        # 切片识别: 无栈序言 + 被尾跳(B)进入 + 没有 BL 调用者 + 跨函数/独立函数入口
        for st in self.blocks:
            if st in self.thunks or self.is_prologue(st) or st in self.called:
                continue
            preds = self.tail_preds.get(st)
            if not preds:
                continue
            st_func = _func_of(st)
            cross = any(_func_of(p) != st_func for p in preds)
            if not cross and st not in self.func_starts:
                continue          # 同一 IDA 函数内部的普通分支目标，不是切片
            self.fragments.add(st)
            if len(preds) > 1:
                self.shared[st] = len(preds)

        # 孤立切片: 无栈序言、无 BL 调用者、没人尾跳进来、也没有任何代码交叉引用
        # (通常是被未解析的 BR / 跳表 / 动态分派接入的碎片)
        for st in self.blocks:
            if st in self.thunks or self.is_prologue(st) or st in self.called:
                continue
            if st in self.fragments or st not in self.func_starts:
                continue
            if self.tail_preds.get(st):
                continue
            if self.blocks[st] - st <= 8:      # 跳过单条 B 的跳板桩
                continue
            if any(x.iscode for x in idautils.XrefsTo(st)):
                continue
            self.orphans.append(st)

        self.roots = [st for st in self.func_starts if self.is_prologue(st)]

    # ------------------------------------------------------------------
    # 2. 基础判断
    # ------------------------------------------------------------------
    def is_prologue(self, ea):
        if ea in self._pro_cache:
            return self._pro_cache[ea]
        ok = False
        if ea in self.code:
            m = self.mn.get(ea)
            if m == "SUB":
                if (idc.print_operand(ea, 0).strip() == "SP"
                        and idc.print_operand(ea, 1).strip() == "SP"):
                    ok = True
            elif m == "STP":
                if (idc.print_operand(ea, 0).strip() == "X29"
                        and idc.print_operand(ea, 1).strip() == "X30"):
                    ok = True
            elif m in ("PACIBSP", "PACIB1716"):
                ok = True
            elif m in ("BTI", "PACIASP"):
                n = ea + 4
                mn2 = self.mn.get(n)
                if mn2 == "SUB" and idc.print_operand(n, 0).strip() == "SP":
                    ok = True
                elif mn2 == "STP" and idc.print_operand(n, 0).strip() == "X29":
                    ok = True
        self._pro_cache[ea] = ok
        return ok

    def is_slice_entry(self, ea):
        return ea in self.fragments

    def successors(self, st):
        """返回 [(succ_addr, kind)]，kind: fall / cond / jump / call"""
        end = self.blocks[st]
        last = end - 4
        m = self.mn.get(last)
        if m == "B":
            t = self.target.get(last)
            return [(t, "jump")] if t in self.blocks else []
        if m in RET_MN:
            return []
        if m == "BR":
            return []                       # 间接跳转未解析
        nxt = end
        if m in COND_MN:
            res = []
            t = self.target.get(last)
            if t in self.blocks:
                res.append((t, "cond"))
            if nxt in self.blocks:
                res.append((nxt, "fall"))
            return res
        if m in CALL_MN:
            return [(nxt, "call")] if nxt in self.blocks else []
        if m in ("TBL", "UDF"):
            return []
        return [(nxt, "fall")] if nxt in self.blocks else []

    # ------------------------------------------------------------------
    # 3. 逻辑函数还原: 从入口出发，尾跳进入的切片就地内联
    # ------------------------------------------------------------------
    def reconstruct(self, entry, max_lines=None, max_depth=None):
        max_lines = max_lines or CONFIG["max_lines"]
        max_depth = max_depth or CONFIG["max_depth"]
        lines = []                 # (depth, addr, text, kind)
        inlined = []               # 依出现顺序的切片入口(去重)
        shared_used = {}
        expanded_shared = set()    # 共享切片只展开一次
        unresolved = []
        stats = {"insns": 0, "blocks": 0, "hit_limit": False}

        def emit(depth, addr, kind):
            if len(lines) >= max_lines:
                stats["hit_limit"] = True
                return False
            lines.append((depth, addr, idc.generate_disasm_line(addr, 0).strip(), kind))
            stats["insns"] += 1
            return True

        def walk(st, depth, path):
            if len(lines) >= max_lines:
                stats["hit_limit"] = True
                return
            if st not in self.blocks or st in path or depth > max_depth:
                return
            if st in self.thunks:
                lines.append((depth, st, "; PLT/跳板桩 0x%X (跳过)" % st, "note"))
                return
            end = self.blocks[st]
            last = end - 4
            stats["blocks"] += 1

            is_slice = (st != entry) and self.is_slice_entry(st)
            if is_slice:
                if st in self.shared and st in expanded_shared:
                    lines.append((depth, st,
                                  "; 共享切片 0x%X 已在上文展开(此处省略)" % st, "note"))
                    return
                if st in self.shared:
                    expanded_shared.add(st)
                if st not in inlined:
                    inlined.append(st)
                if st in self.shared:
                    shared_used[st] = self.shared[st]
                    lines.append((depth, st,
                                  "---- 内联共享切片 0x%X (被 %d 处尾跳) ----"
                                  % (st, self.shared[st]), "mark"))
                else:
                    lines.append((depth, st,
                                  "---- 内联切片 0x%X ----" % st, "mark"))
            # 打印块内指令
            cur = st
            while cur < last:
                if not emit(depth, cur, "slice" if is_slice else ("entry" if st == entry else "body")):
                    return
                cur += 4
            if not emit(depth, last, "slice" if is_slice else ("entry" if st == entry else "body")):
                return

            m = self.mn.get(last)
            if m == "BR":
                unresolved.append(last)
                return
            if m in RET_MN or m in ("TBL", "UDF"):
                return

            nxt_path = path | {st}
            if m == "B":
                t = self.target.get(last)
                if t in self.blocks:
                    if self.is_prologue(t):
                        # 尾调用: 进入另一个独立函数，不再内联
                        lines.append((depth, last,
                                      "; 尾调用 -> 0x%X (独立函数，未内联)" % t, "note"))
                        return
                    walk(t, depth + 1, nxt_path)
                return

            if m in COND_MN:
                t = self.target.get(last)
                if t in self.blocks:
                    walk(t, depth + 1, nxt_path)
                if end in self.blocks:
                    walk(end, depth, nxt_path)
                return

            if m in CALL_MN:
                if end in self.blocks:
                    walk(end, depth, nxt_path)
                return

            if end in self.blocks:
                walk(end, depth, nxt_path)

        walk(entry, 0, frozenset())

        return {
            "entry": entry,
            "lines": lines,
            "inlined": inlined,
            "shared_used": shared_used,
            "unresolved_br": unresolved,
            "stats": stats,
        }

    # ------------------------------------------------------------------
    # 4. 报告
    # ------------------------------------------------------------------
    def summary_lines(self):
        out = []
        out.append("=" * 78)
        out.append("函数切片分析总览")
        out.append("=" * 78)
        out.append("可执行指令      : %d" % len(self.code))
        out.append("基本块          : %d" % len(self.blocks))
        out.append("带栈序言入口    : %d" % len(self.roots))
        out.append("疑似切片        : %d  (其中共享切片 %d)" % (len(self.fragments), len(self.shared)))
        out.append("无引用入口      : %d  (无尾跳/无 xref，通常靠间接 BR 或函数指针进入)" % len(self.orphans))
        out.append("")
        if self.shared:
            out.append("共享切片 Top20 (被多处尾跳 -> 典型 outlined function):")
            for a, n in sorted(self.shared.items(), key=lambda kv: -kv[1])[:20]:
                out.append("    0x%-8X 被 %d 处尾跳" % (a, n))
            out.append("")
        if self.orphans:
            out.append("无引用入口(前 20，怀疑只能通过间接 BR / 函数指针 / 跳表进入):")
            out.append("    " + ", ".join("0x%X" % a for a in sorted(self.orphans)[:20]))
            out.append("")
        return out

    def ratio_lines(self, results):
        out = []
        out.append("按内联切片数量排序的逻辑函数(自动扫描):")
        for r in results:
            out.append("    入口 0x%-8X  内联切片 %-4d  基本块 %-4d  指令 %-5d  %s"
                       % (r["entry"], len(r["inlined"]), r["stats"]["blocks"],
                          r["stats"]["insns"],
                          "(命中行数上限)" if r["stats"]["hit_limit"] else ""))
        out.append("")
        return out

    def format_reconstruct(self, r):
        out = []
        out.append("#" * 78)
        out.append("# 逻辑函数 0x%X   内联切片 %d 个   指令 %d 条" %
                   (r["entry"], len(r["inlined"]), r["stats"]["insns"]))
        out.append("#" * 78)
        if r["inlined"]:
            out.append("切片序列: " + ", ".join("0x%X" % a for a in r["inlined"]))
        if r["shared_used"]:
            out.append("其中共享切片: " +
                       ", ".join("0x%X(%d)" % (a, n) for a, n in r["shared_used"].items()))
        if r["unresolved_br"]:
            out.append("未解析 BR: " + ", ".join("0x%X" % a for a in r["unresolved_br"]))
        out.append("-" * 78)
        for depth, addr, text, kind in r["lines"]:
            if kind == "mark":
                out.append("  " * depth + text)
            elif kind == "note":
                out.append("  " * depth + text)
            else:
                out.append("  " * depth + "0x%08X  %s" % (addr, text))
        out.append("")
        return out

    # ------------------------------------------------------------------
    # 5. 回写 IDA (改名 / 注释)
    # ------------------------------------------------------------------
    def apply_to_ida(self):
        renamed = 0
        do_rename = CONFIG["rename_fragments"]
        do_annotate = CONFIG["annotate"]
        for st in sorted(self.fragments):
            if do_rename:
                if st in self.shared:
                    new = "outlined_%X_shared" % st
                else:
                    owner = sorted(self.tail_preds.get(st, ()))[0]
                    new = "outlined_%X_of_%X" % (st, owner)
                old = idc.get_name(st)
                if idc.set_name(st, new, idc.SN_NOWARN if hasattr(idc, "SN_NOWARN") else 0):
                    renamed += 1
            if do_annotate:
                try:
                    idc.set_cmt(st, "函数切片入口(尾跳进入)%s"
                                % (" 共享×%d" % self.shared[st] if st in self.shared else ""), 1)
                except Exception:
                    pass
        annotated = 0
        if do_annotate:
            for st in self.blocks:
                end = self.blocks[st]
                last = end - 4
                if self.mn.get(last) != "B":
                    continue
                t = self.target.get(last)
                if t in self.fragments:
                    try:
                        idc.set_cmt(last, "尾跳进入切片 -> 0x%X" % t, 1)
                        annotated += 1
                    except Exception:
                        pass
        return renamed, annotated


def _report_dir():
    try:
        p = idaapi.get_idb_path()
    except Exception:
        p = ""
    d = os.path.dirname(p) if p else os.getcwd()
    out = os.path.join(d, "切片分析")
    if not os.path.isdir(out):
        os.makedirs(out)
    return out


def main():
    g = SliceGraph()
    print("[*] 正在建立全局基本块图 ...")
    g.build()
    for line in g.summary_lines():
        print(line)

    out_dir = _report_dir()
    report_path = os.path.join(out_dir, "切片分析报告.txt")

    target = CONFIG["target_entry"]
    if target:
        r = g.reconstruct(target)
        text = g.summary_lines() + g.format_reconstruct(r)
        path = os.path.join(out_dir, "逻辑函数_0x%X.txt" % target)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(text))
        print("\n".join(g.format_reconstruct(r)))
        print("[+] 合并清单已写入: %s" % path)
        results = [r]
    else:
        print("[*] 自动扫描：从 %d 个带序言入口展开，找出被切片的逻辑函数 ..." % len(g.roots))
        results = []
        for i, entry in enumerate(g.roots):
            try:
                r = g.reconstruct(entry, max_lines=CONFIG["score_lines"])
            except Exception as e:
                continue
            if r["inlined"]:
                results.append(r)
            if (i + 1) % 200 == 0:
                print("    ... %d/%d" % (i + 1, len(g.roots)))
        results.sort(key=lambda r: (-len(r["inlined"]), -r["stats"]["insns"]))
        results = results[:CONFIG["auto_top"]]

        text = g.summary_lines() + g.ratio_lines(results)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("\n".join(text))
            f.write("\n")
            for r in results:
                f.write("\n".join(g.format_reconstruct(r)))
                f.write("\n")
        print("\n".join(g.ratio_lines(results)))
        print("[+] 报告已写入: %s" % report_path)

    if CONFIG["write_listing"]:
        for r in results:
            full = g.reconstruct(r["entry"])
            path = os.path.join(out_dir, "逻辑函数_0x%X.txt" % r["entry"])
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(g.format_reconstruct(full)))
        print("[+] 逻辑函数合并清单已导出到: %s" % out_dir)

    renamed, annotated = g.apply_to_ida()
    print("[+] IDA 回写: 重命名 %d，注释 %d" % (renamed, annotated))

    meta = {
        "insns": len(g.code),
        "blocks": len(g.blocks),
        "roots": len(g.roots),
        "slices": len(g.fragments),
        "shared_slices": len(g.shared),
        "orphan_slices": len(g.orphans),
        "logical_functions": [
            {"entry": r["entry"], "slices": r["inlined"], "insns": r["stats"]["insns"]}
            for r in results
        ],
    }
    with open(os.path.join(out_dir, "切片分析.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("[+] JSON 已写入: %s" % os.path.join(out_dir, "切片分析.json"))


if __name__ == "__main__":
    main()
# python slice_rebuild.py --so F:\so文件库合计\淘宝\10.69.10\libsgmainso-6.8.261102.all_patched.so --dump 0x54510

