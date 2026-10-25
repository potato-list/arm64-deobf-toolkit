# -*- coding: utf-8 -*-
"""静态调用图构建: 以 CF/VM 入口为根, 递归下降跟随 bl/b。

函数起点 = bl/b 的直接目标 (编译器保证对齐)。
函数范围 = 从起点线性反汇编, 停止条件: ret 且下条是已知起点/padding,
          或到达另一个已知起点。
输出: callgraph.json {func_hex: {"size": n, "calls": [callee_hex...],
                                 "data_refs": [...]}}
      root_reach.json  {root_hex: {"depth", "nodes", "leaves"}}
"""
import json, os, struct, sys
import capstone

HERE = os.path.dirname(os.path.abspath(__file__))
TEXT_LO, TEXT_HI = 0x0, 0x3C0000
sys.path.insert(0, HERE)
from disasm_lib import read_va

_md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_LITTLE_ENDIAN)
_md.detail = False

_cache = {}


def disasm_at(va, n=64):
    """从 va 反汇编 n 条指令 [(addr, mnem, op_str)]。"""
    if va in _cache:
        return _cache[va]
    code = read_va(va, n * 4)
    if not code:
        _cache[va] = []
        return []
    out = []
    for i in _md.disasm(code, va):
        out.append((i.address, i.mnemonic, i.op_str))
        if len(out) >= n:
            break
    _cache[va] = out
    return out


def collect_roots():
    roots = set()
    # CF 全集
    ops = json.load(open(os.path.join(HERE, "cf_ops.json")))
    for k in ops:
        roots.add(int(k, 16))
    # VM 入口/派发器/helper
    for a in (0x2E01B8, 0x2E0188, 0x2E7FE8, 0x2E66D0, 0x2E6694, 0x2E66B4,
              0x358E14, 0x309604, 0x30B3B0, 0x30DDBC, 0x2F8790, 0x2E87C4,
              0x2DFA10, 0x2DFC80, 0x2E39F0, 0x2E2B34, 0x2E318C, 0x2E5D1C,
              0x2E5D28, 0x2D7204):
        roots.add(a)
    # dispatch 表 off_3E1E58 / off_3E41D8 的目标
    for tab, cnt in ((0x3E1E58, 512), (0x3E41D8, 16)):
        b = read_va(tab, cnt * 8)
        if b:
            vals = struct.unpack("<%dQ" % cnt, b)
            for v in vals:
                if TEXT_LO <= v < TEXT_HI:
                    roots.add(v)
    return roots


def build(starts):
    """对每个起点确定范围并提取 bl/b 目标。"""
    starts = sorted(starts)
    sset = set(starts)
    import bisect
    graph = {}
    for i, s in enumerate(starts):
        if s in graph:
            continue
        # 上界: 下一个起点
        nxt = starts[i + 1] if i + 1 < len(starts) else TEXT_HI
        limit = min(nxt, s + 0x8000)
        code = read_va(s, limit - s)
        if not code:
            graph[s] = {"size": 0, "calls": [], "data": []}
            continue
        calls, data = set(), set()
        count = 0
        end = s
        for ins in _md.disasm(code, s):
            count += 1
            end = ins.address + 4
            m, o = ins.mnemonic, ins.op_str
            if m in ("bl", "b") and o.startswith("#0x"):
                t = int(o[1:], 16)
                if TEXT_LO <= t < TEXT_HI:
                    calls.add(t)
            elif m in ("adrp",):
                data.add(o)
            if m == "ret":
                # ret 后: 若紧随的是已知起点或 padding 则停
                pad = read_va(end, 4)
                w = struct.unpack("<I", pad)[0] if pad else 0
                if end in sset or w in (0xD503201F, 0) or (end < nxt and end in sset):
                    break
                # 无 pacibsp 的紧凑函数可能紧跟; 检查下条是否也是 ret 系
                if w & 0xFFFFFC1F == 0xD65F03C0:
                    continue
                # 默认: ret 即停 (保守, 防止跨函数)
                break
            if end >= nxt:
                break
            if count > 4000:
                break
        graph[s] = {"size": (end - s) // 4, "calls": sorted(calls), "data": sorted(data)}
    return graph


def main():
    roots = collect_roots()
    print("roots:", len(roots))
    # 递归扩展: 根的所有 bl/b 目标也是函数
    all_starts = set(roots)
    frontier = set(roots)
    depth = 0
    while frontier and depth < 12:
        nxt_f = set()
        newly = 0
        graph = build(sorted(frontier))
        for s, g in graph.items():
            for c in g["calls"]:
                if c not in all_starts:
                    all_starts.add(c)
                    nxt_f.add(c)
                    newly += 1
        depth += 1
        print("depth %d: +%d functions (total %d)" % (depth, newly, len(all_starts)))
        frontier = nxt_f
    print("final: building full graph for %d functions" % len(all_starts))
    graph = build(sorted(all_starts))
    out = {hex(s): {"size": g["size"],
                    "calls": [hex(c) for c in g["calls"]],
                    "data": g["data"]} for s, g in graph.items()}
    with open(os.path.join(HERE, "callgraph.json"), "w") as f:
        json.dump(out, f)
    print("saved callgraph.json")
    # 根可达统计 (只从 CF 根)
    ops = json.load(open(os.path.join(HERE, "cf_ops.json")))
    cf_roots = [int(k, 16) for k in ops]
    reach_stats = {}
    for r in cf_roots:
        seen = set()
        stack = [r]
        maxd = 0
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            g = graph.get(x)
            if not g:
                continue
            for c in g["calls"]:
                if c not in seen:
                    stack.append(c)
        reach_stats[hex(r)] = len(seen)
    import collections
    hist = collections.Counter(reach_stats.values())
    print("CF 可达闭包大小分布:", dict(sorted(hist.items())))
    biggest = sorted(reach_stats.items(), key=lambda x: -x[1])[:10]
    print("最大闭包 CF:", biggest)


if __name__ == "__main__":
    main()
