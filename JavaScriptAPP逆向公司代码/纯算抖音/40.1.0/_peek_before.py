# -*- coding: utf-8 -*-
import json
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(HERE, "full_replay_table_before.json")
d = json.load(io.open(p, encoding="utf-8"))
ks = [k for k in d if k.endswith(":311")]
print("keys ending :311 ->", ks[:5], "total", len(ks))
for k in ks[:3]:
    print(k, "->")
    print(json.dumps(d[k], indent=1)[:900])

# 也看 :312 是否存在 (非 native 应无), 以及循环区其他 native pc 的 before
for suf in (":302", ":660", ":662", ":311"):
    ks2 = [k for k in d if k.endswith(suf)]
    if ks2:
        print("\n%s -> %d keys, first: %s" % (suf, len(ks2), ks2[0]))
        print(json.dumps(d[ks2[0]], indent=1)[:700])
