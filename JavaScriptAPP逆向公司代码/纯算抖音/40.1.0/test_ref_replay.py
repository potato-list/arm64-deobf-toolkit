# -*- coding: utf-8 -*-
"""用 ref_output.json 的原始输入重放引擎, 对比输出定位差异"""
import json
import io
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from xperseus import generate

with open("main_entry/ref_output.json", "r", encoding="utf-8") as f:
    ref = json.load(f)

url = ref["url"]
cronet = ref["cronet"]

# 解析 cronet 描述串为 dict
items = [x for x in cronet.split("\r\n") if x]
hdrs = dict(zip(items[0::2], items[1::2]))

ref_khronos = ref["output"]["X-Khronos"]
sigs = generate(url, hdrs, verbose=True, freeze_ts=int(ref_khronos))

print("=== 对比 (ref -> ours) ===")
for k in ("X-Khronos", "X-Ladon", "X-Argus", "X-Gorgon", "X-Helios",
          "X-Neptune", "X-Medusa", "X-Perseus"):
    rv = ref["output"].get(k, "")
    ov = sigs.get(k.lower(), "")
    mark = "SAME" if rv == ov else "DIFF"
    print("[%s] %s" % (mark, k))
    print("  ref : %s" % rv[:120])
    print("  ours: %s" % ov[:120])

