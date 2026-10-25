# -*- coding: utf-8 -*-
"""导出 emu shim 地址->名字映射 (build-time, 一次性)。输出 shims.json"""
import os, sys, json, faulthandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
faulthandler.enable()
from xperseus_emu import MetasecEmu

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = os.path.dirname(os.path.abspath(__file__))

emu = MetasecEmu(SO, verbose=False)
out = {"0x%X" % a: name for a, (name, _impl) in emu.shims.items()}
with open(os.path.join(HERE, "shims.json"), "w") as f:
    json.dump(out, f, indent=1)
print("shims: %d -> shims.json" % len(out))
print("sample:", sorted(out.items())[:5])
