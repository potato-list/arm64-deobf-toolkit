# -*- coding: utf-8 -*-
"""从 trace_native_truth.log 提取 (pc, cf) -> slot 变化的重放表。

trace 格式:
  [2E6694-M0in] ... CF=0x... | pc=N f0=F slotsNZ=[(s,'v'), ...]
  [2E66B4-M0out] | pc=N f0=F slotsNZ=[(s,'v'), ...]

对每对 M0in/M0out, 计算 slot 变化 (哪些 slot 改变了, 新值是什么)。
重放时: 按 (pc, cf) 查表, 直接设置 slot 新值。
"""
import re, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "trace_native_truth.log")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "m0_replay_table.json")

SLOT_RE = re.compile(r"\((\d+), '(0x[0-9a-fA-F]+)'\)")
M0IN_RE = re.compile(r"\[2E6694-M0in\].*frame=(0x[0-9a-fA-F]+).*CF=(0x[0-9a-fA-F]+).*pc=(\d+).*slotsNZ=\[(.*)\]")
M0OUT_RE = re.compile(r"\[2E66B4-M0out\].*pc=(\d+).*slotsNZ=\[(.*)\]")


def parse_slots(s):
    d = {}
    for m in SLOT_RE.finditer(s):
        d[int(m.group(1))] = int(m.group(2), 16)
    return d


def main():
    with open(TRACE, "r", encoding="utf-8") as f:
        lines = f.readlines()

    replay = {}       # "frame:pc:cf" -> {slot: new_val}
    replay_before = {}  # key -> slots_before (校验用)
    conflicts = 0
    total = 0

    pending_in = None  # (frame, pc, cf, slots_before)

    for line in lines:
        m = M0IN_RE.search(line)
        if m:
            frame = int(m.group(1), 16)
            cf = int(m.group(2), 16)
            pc = int(m.group(3))
            slots_before = parse_slots(m.group(4))
            pending_in = (frame, pc, cf, slots_before)
            continue

        m = M0OUT_RE.search(line)
        if m and pending_in is not None:
            pc_out = int(m.group(1))
            slots_after = parse_slots(m.group(2))
            frame_in, pc_in, cf, slots_before = pending_in
            if pc_out != pc_in:
                pending_in = None
                continue
            # 计算 slot 变化
            changes = {}
            all_slots = set(slots_before.keys()) | set(slots_after.keys())
            for s in all_slots:
                v_before = slots_before.get(s, 0)
                v_after = slots_after.get(s, 0)
                if v_before != v_after:
                    changes[s] = v_after
            key = "0x%X:%d:0x%X" % (frame_in, pc_in, cf)
            if key in replay:
                old = replay[key]
                if old != changes:
                    conflicts += 1
            else:
                replay[key] = changes
                replay_before[key] = slots_before
            total += 1
            pending_in = None

    print("total M0 calls: %d" % total)
    print("unique (frame,pc,cf) keys: %d" % len(replay))
    print("conflicts: %d" % conflicts)
    # 统计无变化的 (no-op CF)
    noop = sum(1 for v in replay.values() if not v)
    print("no-op CFs: %d" % noop)

    # 按帧分组统计
    from collections import Counter
    frame_cnt = Counter()
    for k in replay:
        frame = k.split(":")[0]
        frame_cnt[frame] += 1
    print("by frame:", dict(frame_cnt))

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({k: {str(s): "0x%X" % v for s, v in ch.items()}
                    for k, ch in replay.items()}, f, indent=2)
    print("saved to %s" % OUT)

    before_out = OUT.replace(".json", "_before.json")
    with open(before_out, "w", encoding="utf-8") as f:
        json.dump({k: {str(s): "0x%X" % v for s, v in sb.items()}
                    for k, sb in replay_before.items()}, f, indent=2)
    print("saved to %s" % before_out)

    # 打印前 20 个有变化的
    cnt = 0
    for k, ch in sorted(replay.items()):
        if ch:
            print("  %s -> %s" % (k, {s: v for s, v in ch.items()}))
            cnt += 1
            if cnt >= 20:
                break


if __name__ == "__main__":
    main()
