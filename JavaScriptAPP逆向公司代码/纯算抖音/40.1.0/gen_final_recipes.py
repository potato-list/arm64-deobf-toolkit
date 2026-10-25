# -*- coding: utf-8 -*-
"""生成最终 POINTER_MODE_RECIPES 并修补 xperseus_pure.py。
pc_delta 修正: compound handler (含非 helper/native 原语) -> 1 + len(recipe)
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(HERE, "recipes_auto.json")) as f:
    raw = json.load(f)

# 收集所有 helper 地址
helper_addrs = set()
for key, val in raw.items():
    for fname, prim in val["recipe"]:
        if prim.startswith("helper_"):
            helper_addrs.add(prim)

# 修正 pc_delta
final = {}
for key, val in raw.items():
    pc_delta = val["pc_delta"]
    recipe = val["recipe"]
    prims = [p[1] for _, p in recipe]

    is_helper = len(prims) == 1 and prims[0].startswith("helper_")
    is_native = len(prims) == 1 and prims[0] == "native_call"
    is_compound = not is_helper and not is_native

    if is_compound and pc_delta == 0:
        pc_delta = 1 + len(recipe)
    elif is_compound and pc_delta < 1 + len(recipe):
        # pc_delta 至少应该是 1 + len(recipe)
        pc_delta = 1 + len(recipe)

    final[key] = (pc_delta, recipe)

# 输出 Python dict
lines = []
lines.append("    POINTER_MODE_RECIPES = {")
for key in sorted(final.keys(), key=lambda k: int(k, 16)):
    pc_delta, recipe = final[key]
    recipe_str = ", ".join('("%s", "%s")' % (f, p) for f, p in recipe)
    lines.append("        0x%s: (%d, [%s])," % (key[2:], pc_delta, recipe_str))
lines.append("    }")

# 输出 helper 列表
print("# Helpers needed:")
for h in sorted(helper_addrs):
    print("#   %s" % h)

# 输出 recipe dict
with open(os.path.join(HERE, "recipes_final.py"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print("\n# Total: %d recipes" % len(final))
print("# Written to recipes_final.py")

# 统计 pc_delta=0 的
zero_pd = [k for k, v in final.items() if v[0] == 0]
print("# pc_delta=0: %d (helpers+native)" % len(zero_pd))
compound = [k for k, v in final.items() if v[0] > 0]
print("# pc_delta>0: %d (compound)" % len(compound))
