# -*- coding: utf-8 -*-
"""从 trace 构建全量 native 重放表 (键控: bc:pc, VM 上下文隔离)。

背景: 旧版 key="frame:pc" 有致命冲突 —— 主 VM (bc=0x30061EE0) 与链式子 VM
(bc=0x3004BF10) 共用 frame=0x107D91D0, pc 区间重叠 (77/302/311 精确撞键),
replay 互相污染槽位 -> 主 VM 分支错乱 -> 281-674 死循环。
bc (字节码基址, [2E7FE8] 行) 才是 VM run 的真实身份: 同 frame 会被回收复用
(0x107CC550 被 5+ 个 VM run 用过)。

归属算法 (平铺): 顺序扫 trace, [2E7FE8] 开新 run (当前 bc 换新), [358E14]
归当前 run。局限: 子 run 结束后父 VM 若在同块内再 dispatch, 会被误归到子
bc —— 本 trace 已验证关键区 (0x107D91D0: 主 64..311 -> 链 62..654) 无此情况。

输出: full_replay_table.json  key="bc:pc" -> {slot: new_val}
       full_replay_table_before.json  key -> slots_before (校验用)
"""
import re, json, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    HERE, "main_entry", "trace_main_entry.log")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "full_replay_table.json")

RE_ENT = re.compile(r'\[2E7FE8\] holder=\S+ bc=(0x[0-9A-Fa-f]+) frame=(0x[0-9A-Fa-f]+)')
RE_DISP = re.compile(r'\[358E14\].*?frame=(0x[0-9A-Fa-f]+).*?\| pc=(\d+)')


def parse_slots(s):
    """parse 'slotsNZ=[(1, '0x107d23f0'), (3, '0x32')]' -> {1: 0x107d23f0, 3: 0x32}"""
    m = re.search(r'slotsNZ=\[(.*?)\]', s)
    if not m:
        return {}
    slots = {}
    for pair in re.finditer(r"\((\d+),\s*'?(0x[0-9a-fA-F]+)'?\)", m.group(1)):
        slots[int(pair.group(1))] = int(pair.group(2), 0)
    return slots


# ---- 顺序扫描: 归属 dispatch 到当前 VM run (bc) ----
events = []          # [(bc, frame, pc, slots)]
cur_bc = None
cur_frame = None
n_ent = 0
with open(TRACE, "r", encoding="utf-8") as f:
    for line in f:
        m = RE_ENT.search(line)
        if m:
            cur_bc = int(m.group(1), 0)
            cur_frame = int(m.group(2), 0)
            n_ent += 1
            continue
        m = RE_DISP.search(line)
        if m and cur_bc is not None:
            frame = int(m.group(1), 0)
            pc = int(m.group(2), 0)
            events.append((cur_bc, frame, pc, parse_slots(line)))

print("VM entries: %d, attributed dispatches: %d" % (n_ent, len(events)))

from collections import Counter, defaultdict
bc_cnt = Counter(e[0] for e in events)
print("\n=== 按 bc 分组的 dispatch 数 ===")
for bc, c in bc_cnt.most_common():
    pcs = [e[2] for e in events if e[0] == bc]
    print("bc=0x%X: %d dispatches pc=[%d..%d]" % (bc, c, min(pcs), max(pcs)))

# ---- 组内相邻差分 -> 重放表 ----
by_bc = defaultdict(list)
for e in events:
    by_bc[e[0]].append(e)

replay = {}
replay_before = {}   # key -> slots_before (纯算 VM 前置状态校验)
total = 0
conflicts = 0
multi_hits = []      # 同 (bc,pc) 多次出现且变更不同 (重复调用)

for bc, evs in by_bc.items():
    for i in range(len(evs) - 1):
        e = evs[i]
        nxt = evs[i + 1]
        slots_before = e[3]
        slots_after = nxt[3]
        key = "0x%X:%d" % (bc, e[2])
        changes = {}
        for s in set(slots_before) | set(slots_after):
            old = slots_before.get(s, 0)
            new = slots_after.get(s, 0)
            if old != new:
                changes[s] = new
        total += 1
        if not changes:
            continue
        if key in replay:
            old = replay[key]
            if old != changes:
                conflicts += 1
                multi_hits.append(key)
                if len(changes) > len(old):
                    replay[key] = changes
                    replay_before[key] = slots_before
        else:
            replay[key] = changes
            replay_before[key] = slots_before

print("\nReplay entries: %d (from %d pairs), conflicts: %d, 重复调用键: %d"
      % (len(replay), total, conflicts, len(set(multi_hits))))
if multi_hits:
    for k in sorted(set(multi_hits))[:10]:
        print("  重复(取变更多者): %s" % k)

with open(OUT, "w") as f:
    json.dump({k: {str(s): "0x%X" % v for s, v in ch.items()}
               for k, ch in replay.items()}, f, indent=2)
print("Saved %s" % OUT)

before_out = OUT.replace(".json", "_before.json")
with open(before_out, "w") as f:
    json.dump({k: {str(s): "0x%X" % v for s, v in sb.items()}
               for k, sb in replay_before.items()}, f, indent=2)
print("Saved %s" % before_out)

# 主/链式撞键验证: 旧 frame:pc 键下冲突的 pc, 现在应分离
print("\n=== 主/链式 VM 同 pc 键对比 (frame=0x107D91D0 区) ===")
for pc in (77, 302, 311):
    k1 = "0x30061EE0:%d" % pc
    k2 = "0x3004BF10:%d" % pc
    print("  pc=%d 主=%s 链=%s" % (pc,
        "有(%d项)" % len(replay[k1]) if k1 in replay else "无",
        "有(%d项)" % len(replay[k2]) if k2 in replay else "无"))
    if k1 in replay and k2 in replay:
        same = replay[k1] == replay[k2]
        print("    变更相同: %s" % same)
