# -*- coding: utf-8 -*-
"""从 emu 提取 PLT 空洞区 (0x3C0000-0x3CA000) + GOT 解析的导入函数名。

输出: plt_thunks.json {thunk_va: import_name}
      mem_gap_3C.bin   该区域原始字节
运行: CIM 后台, ~40s (仅 init, 不调用签名)
"""
import os, sys, time, struct, faulthandler, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
faulthandler.enable()
from xperseus_emu import MetasecEmu

SO = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
HERE = os.path.dirname(os.path.abspath(__file__))

T0 = time.time()


def L(msg):
    print("[%6.1fs] %s" % (time.time() - T0, msg), flush=True)


L("init emu ...")
emu = MetasecEmu(SO, verbose=False)
uc = emu.uc
L("init done; shims=%d" % len(emu.shims))

# shim addr -> name
addr2name = {a: name for a, (name, impl) in emu.shims.items()}
L("addr2name entries: %d" % len(addr2name))

GAP_LO, GAP_HI = 0x3C0000, 0x3CA000
raw = bytes(uc.mem_read(GAP_LO, GAP_HI - GAP_LO))
with open(os.path.join(HERE, "mem_gap_3C.bin"), "wb") as f:
    f.write(raw)
L("gap bytes saved: %d" % len(raw))

# 解析 PLT thunk: 标准 bionic PLT = adrp xN, GOT_page; ldr xN,[xN,#off];
#                  add xN,xN,#off; br xN  (或直接 br 的短形式)
import capstone
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_LITTLE_ENDIAN)

thunks = {}
off = 0
insns = list(md.disasm(raw, GAP_LO))
i = 0
while i < len(insns):
    ins = insns[i]
    if ins.mnemonic == "adrp":
        # 收集后续 4 条
        grp = insns[i:i + 6]
        page = None
        got_off = None
        br = False
        for g in grp:
            if g.mnemonic == "adrp":
                # adrp xN, #imm -> 计算页地址: capstone op_str 形如 'x16, #0x3c9000'
                try:
                    page = int(g.op_str.split("#")[1], 16)
                except Exception:
                    page = None
            elif g.mnemonic == "ldr" and page is not None:
                # ldr x17, [x16, #offset]
                try:
                    got_off = int(g.op_str.split("#")[1].rstrip("]"), 16)
                except Exception:
                    got_off = 0
            elif g.mnemonic in ("br",):
                br = True
        if page is not None and br:
            got_va = page + (got_off or 0)
            try:
                target = struct.unpack("<Q", bytes(uc.mem_read(got_va, 8)))[0]
                name = addr2name.get(target)
            except Exception:
                target, name = 0, None
            thunks[hex(ins.address)] = {"got": hex(got_va), "target": hex(target),
                                        "name": name}
    i += 1

L("PLT thunks parsed: %d" % len(thunks))
named = sum(1 for v in thunks.values() if v["name"])
L("named: %d" % named)
with open(os.path.join(HERE, "plt_thunks.json"), "w") as f:
    json.dump(thunks, f, indent=1)
L("saved plt_thunks.json")
L("=== END ===")
