# -*- coding: utf-8 -*-
"""补 dump emu 内存 GAP 区 (0x3C0000-0x3CA000, 含 PLT) -> main_entry/mem_gap.zlib
并列出所有 uc regions + 程序头, 更新 manifest.json。"""
import os
import sys
import json
import zlib
import faulthandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
faulthandler.enable()
from xperseus_emu import MetasecEmu

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "main_entry")

emu = MetasecEmu(SO, verbose=False)
uc = emu.uc
print("=== uc.mem_regions ===")
for r in uc.mem_regions():
    if isinstance(r, tuple):
        print("  0x%X - 0x%X perm=%d" % (r[0], r[1], r[2]))
    else:
        print("  0x%X - 0x%X perm=%d" % (r.begin, r.end, r.perms))

LO, HI = 0x3C0000, 0x3C7000
LO2, HI2 = 0x3EA000, 0x3F2000
LO3, HI3 = 0x462000, 0x46E000
with open(os.path.join(IMG, "manifest.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)
# 清掉之前错误的 gap 条目, 防重叠
manifest["regions"] = [r for r in manifest["regions"]
                       if r.get("file") != "mem_gap.zlib"]
import zlib as _z
for lo, hi, tag in ((LO, HI, "gap"), (LO2, HI2, "gap2"), (LO3, HI3, "gap3")):
    blob = bytearray(hi - lo)
    got = 0
    for a in range(lo, hi, 0x1000):
        try:
            blob[a - lo:a - lo + 0x1000] = bytes(uc.mem_read(a, 0x1000))
            got += 1
        except Exception as e:
            print("  hole @0x%X: %s" % (a, e))
    nz = sum(1 for b in blob if b)
    print("dump 0x%X-0x%X pages_ok=%d nonzero=%d" % (lo, hi, got, nz))
    fn = "mem_%s.zlib" % tag
    if got:
        with open(os.path.join(IMG, fn), "wb") as f:
            f.write(_z.compress(bytes(blob), 6))
    if got and not any(int(r["begin"], 0) == lo for r in manifest["regions"]):
        manifest["regions"].append({
            "begin": hex(lo), "orig_begin": hex(lo), "end": hex(hi),
            "orig_end": hex(hi), "perms": 7, "raw_size": hi - lo,
            "comp_size": len(_z.compress(blob, 6)), "file": fn,
        })
manifest["regions"].sort(key=lambda r: int(r["begin"], 0))
with open(os.path.join(IMG, "manifest.json"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=1)
print("manifest updated")
blob = bytes(uc.mem_read(LO, HI - LO))
print("sample @0x3C6030:", blob[0x6030:0x6050].hex()
      if LO <= 0x3C6030 < HI else "?")
print("=== END ===")
