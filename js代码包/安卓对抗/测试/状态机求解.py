# -*- coding: utf-8 -*-
"""
状态机花 W25 真实值求解（复用 去花.py 的引擎与块外定义回溯）。

原理（无猜测，纯约束）：
  1. 状态机 BR 的落点 = f(ADR, key, imm, W25)，W25 在函数内恒定（函数内无指令写它）；
  2. 花块扫描起点可能切在状态块中间（MOV W8,#imm 等定义在块外），
     resolve_target 已通过反向切片自动补齐块外定义，使 dst 只剩 W25 一个变量；
  3. 对每个可解析 BR：真实 v 的落点必须落在 IDA 认定的有效指令边界集 heads 内，
     全部 BR 的幸存 v 集合求交，交集即真实 v（多个候选时输出全表供 IDA 交叉验证）。

唯一外部输入：FUNC_LO/FUNC_HI（函数范围）与 HEADS_FILE（IDA 导出的指令边界）。
"""
import os
import sys
import importlib.util
from miasm.expression.expression import ExprInt

BASE = r"f:\GitHub仓库\home_test\爬虫核心代码包（新版）\js代码包\安卓对抗\测试"
sys.path.insert(0, BASE)
spec = importlib.util.spec_from_file_location("qh", os.path.join(BASE, "去花.py"))
qh = importlib.util.module_from_spec(spec)
sys.modules["qh"] = qh
spec.loader.exec_module(qh)

SO = qh.SO
FUNC_LO, FUNC_HI = 0x163E28, 0x165924
HEADS_FILE = r"F:\so文件库合计\heads_163E28_165924.txt"
SOLVE_HI = 0x2000                    # v 扫描窗 [0, SOLVE_HI)；无解时调大


def main():
    data = open(SO, "rb").read()
    loads, dyn = qh.parse_phdrs(data)
    reloc = qh.build_reloc_map(data, loads, dyn)

    loc_db = qh.LocationDB()
    with open(SO, "rb") as f:
        container = qh.Container.from_stream(f, loc_db)
    machine = qh.Machine("aarch64l")
    mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)
    ira = machine.lifter_model_call(mdis.loc_db)

    heads = set(int(x, 16) for x in open(HEADS_FILE).read().split())

    sites = qh.find_flowers(mdis, FUNC_LO, FUNC_HI)
    seen, uniq = set(), []
    for s in sites:
        if s[1] not in seen:
            seen.add(s[1])
            uniq.append(s)
    print(f"[*] 花块 {len(uniq)} 处，heads {len(heads)} 个")

    # ---- 符号执行（含块外定义回溯）并分类 ----
    elim, skip = [], []              # elim: (br, dst) 只含 X25；skip: (br, 原因)
    for blk_start, br, lines in uniq:
        dst = qh.resolve_target(mdis, ira, blk_start, reloc, data, loads, heads=heads)
        if dst is None:
            skip.append((br, "取块失败"))
            continue
        if isinstance(dst, ExprInt):
            skip.append((br, f"常量落点 {int(dst):#x}（去花.py 直接 patch，不参与求解）"))
            continue
        ids = set()
        qh.collect_ids(dst, ids)
        ids -= qh.EXCLUDE_REGS
        if ids - {qh.STATE_KEY}:
            skip.append((br, f"未决寄存器 {sorted(ids - {qh.STATE_KEY})}"))
        elif qh.STATE_KEY not in str(dst):
            skip.append((br, "落点与 W25 无关"))
        else:
            elim.append((br, dst))

    for br, why in skip:
        print(f"[-] BR 0x{br:X} 不参与求解：{why}")
    print(f"[*] 参与联合淘汰的 BR：{len(elim)} 处")

    # ---- 联合淘汰法求 v ----
    # 硬判据：真实 v 的每个 BR 落点必须是函数范围内 4 字节对齐的地址（真实指令边界）。
    # 不能用 "t ∈ heads" 做硬判据：花块 BR 的真实落点常常只能经间接跳转到达，
    # IDA 自动分析未必已把它们定义为指令边界，用 heads 会把真 v 一起淘汰。
    # heads 仅作为事后评分（命中越多越可信），供 IDA 交叉验证。
    def ok_target(t):
        return t is not None and FUNC_LO <= t < FUNC_HI and t % 4 == 0

    alive = list(range(0, SOLVE_HI))
    for br, dst in elim:
        prev = len(alive)
        alive = [v for v in alive if ok_target(qh.subst_state(dst, v, reloc, data, loads))]
        print(f"[*] BR 0x{br:X} 淘汰后幸存 v: {len(alive)} (was {prev})")
        if not alive:
            print(f"    dst = {str(dst)[:200]}")
            print("[-] 幸存集为空：该 BR 的落点公式与真实语义不符（检查块外定义/寻址），"
                  "或真实 v 超出扫描窗（调大 SOLVE_HI）")
            return

    # ---- 阶段2：花块体落点检验（结构性硬判据）----
    # 依据：状态机分派的落点是"状态块起点"，而花块体 [blk_start, br) 是一次性线性
    # 写槽序列。分派若落回任何花块体内部（尤其是自身），意味着"半执行写槽序列后
    # 重新分派"的退化语义——在全部已验证花（X8 型 / X22 型共 35 处）中从未出现。
    intervals = [(s, br) for s, br, _ in uniq]
    alive2 = []
    for v in alive:
        bad = []
        for br, dst in elim:
            t = qh.subst_state(dst, v, reloc, data, loads)
            if t is None:
                continue
            for s, br2 in intervals:
                if s < t < br2:   # 落点==花块起点 s 是合法入口（X8 型链式跳转已验证）
                    bad.append((br, t, s, br2))
        if bad:
            print(f"[-] v = {v:#x} 淘汰：{len(bad)} 个落点落入花块体内部（退化语义）")
            for br, t, s, br2 in bad:
                tag = "自身" if br2 == br else "其他"
                print(f"      BR 0x{br:X} -> 0x{t:X}  落入花块 [{s:#x}, {br2:#x}) 的{tag}体")
        else:
            alive2.append(v)
    alive = alive2
    if not alive:
        print("[-] 阶段2 后幸存集为空")
        return

    # ---- 幸存 v 逐个输出全表（heads 命中数作为可信度评分）----
    for v in alive:
        rows, hits = [], 0
        for br, dst in elim:
            t = qh.subst_state(dst, v, reloc, data, loads)
            inh = t is not None and t in heads
            hits += inh
            rows.append((br, t, inh))
        print(f"\n=== 候选 v = {v:#x}（IDA heads 命中 {hits}/{len(elim)}）===")
        for br, t, inh in rows:
            mark = "" if inh else "  <- 非IDA已知边界(需IDA复核)"
            print(f"    BR 0x{br:X}  ->  {hex(t) if t is not None else '未解析'}{mark}")
        if len(alive) == 1:
            print(f"\n[+] v = {v:#x} 通过 范围/对齐 + 花块体落点 两级判据，唯一幸存。"
                  f"\n    将 去花.py 配置改为：W25_CONST = {v:#x} 后运行即可全部 patch。")


if __name__ == "__main__":
    main()
