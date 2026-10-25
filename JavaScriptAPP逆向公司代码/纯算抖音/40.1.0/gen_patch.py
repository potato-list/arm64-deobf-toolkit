# -*- coding: utf-8 -*-
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "recipes_auto.json")) as f:
    raw = json.load(f)

lines = []
helpers = set()
natives = 0
compounds = 0
for key in sorted(raw.keys(), key=lambda k: int(k, 16)):
    val = raw[key]
    pc = val["pc_delta"]
    rec = val["recipe"]
    prims = [p[1] for p in rec]
    is_h = len(prims) == 1 and prims[0].startswith("helper_")
    is_n = len(prims) == 1 and prims[0] == "native_call"
    if is_h:
        pc = 0
        helpers.add(prims[0])
    elif is_n:
        pc = 0
        natives += 1
    else:
        pc = max(pc, 1 + len(rec))
        compounds += 1
    rec_s = ", ".join('("%s", "%s")' % (f, p) for f, p in rec)
    lines.append("        0x%s: (%d, [%s])," % (key[2:], pc, rec_s))

with open(os.path.join(HERE, "recipe_lines.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

with open(os.path.join(HERE, "helper_list.txt"), "w") as f:
    for h in sorted(helpers):
        f.write(h + "\n")

print("Recipes: %d (helpers=%d, native=%d, compound=%d)" % (len(lines), len(helpers), natives, compounds))
