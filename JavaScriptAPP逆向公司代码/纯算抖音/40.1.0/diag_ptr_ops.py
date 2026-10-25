# -*- coding: utf-8 -*-
"""诊断: 扫描 live 内存镜像中主 bc 的 pointer-mode 操作码 + 操作数表布局。

目的:
1. 列出 bc 中实际出现的所有 opcode (>=0x100 为 pointer-mode)。
2. 对关键复合指令 (1A2/267 load_deref_add, 199/2AF cond_br_eq, 215/2CD shl32s,
   1AD shl_hi32, 1D2 lsr_hi32, 2A3/2FD load_imm) 抽样, 转储操作数指针处 32 字节,
   验证 operand@+8 是否为可解引用指针 (load_deref_add 需要)。
"""
import os, sys, json, struct
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
manifest = vm.load_mem_image(os.path.join(HERE, "main_entry"), live_dispatch=True)
bc_base = int(manifest["bc_base"], 0)
frame_base = vm.frame_base
print("frame=0x%X bc_base=0x%X" % (frame_base, bc_base))


def rd(addr, n):
    try:
        return bytes(vm.frame.heap_read(addr, n))
    except Exception:
        return None


# ---- 1. 扫描主 bc 的 opcode ----
cnt = Counter()
samples = {}
i = 0
while i < 4000:
    blob = rd(bc_base + i * 48, 48)
    if blob is None or len(blob) < 48:
        break
    op = struct.unpack_from("<H", blob, 0)[0]
    cnt[op] += 1
    if op >= 0x100 and op not in samples:
        samples[op] = (i, blob)
    i += 1

print("\n=== 扫描到 %d 条指令 ===" % i)
ptr_ops = {hex(k): v for k, v in sorted(cnt.items()) if k >= 0x100}
print("pointer-mode ops used:", json.dumps(ptr_ops))

# ---- 2. 转储各复合指令的操作数布局 ----
print("\n=== operand 布局抽样 (ptr-8 .. ptr+24, 共 32B) ===")
for op in sorted(samples):
    idx, blob = samples[op]
    f8, f16, f24, f32, f40 = struct.unpack_from("<QQQQQ", blob, 8)
    line = ["op=0x%03X insn=%d" % (op, idx)]
    for name, ptr in (("f8", f8), ("f16", f16), ("f24", f24), ("f32", f32), ("f40", f40)):
        if ptr == 0:
            continue
        data = rd(ptr, 16)
        if data is None:
            line.append("%s=0x%X<MISSING>" % (name, ptr))
            continue
        b0, b1 = data[0], data[1]
        off = struct.unpack_from("<h", data, 2)[0]
        ptr8 = struct.unpack_from("<Q", data, 8)[0]
        extra = ""
        if ptr8:
            deref = rd(ptr8, 8)
            if deref is not None:
                dv = struct.unpack("<Q", deref)[0]
                extra = " ptr8=0x%X->0x%X" % (ptr8, dv)
            else:
                extra = " ptr8=0x%X<MISS>" % ptr8
        line.append("%s[b0=%d b1=%d off=%d]%s" % (name, b0, b1, off, extra))
    print("  " + "  ".join(line))

# ---- 3. 检查操作数指针间距 (判断 entry stride) ----
print("\n=== operand 指针间距 ===")
gaps = Counter()
prev = None
i = 0
while i < 4000:
    blob = rd(bc_base + i * 48, 48)
    if blob is None or len(blob) < 48:
        break
    op = struct.unpack_from("<H", blob, 0)[0]
    if op >= 0x100:
        f8, f16, f24, f32, f40 = struct.unpack_from("<QQQQQ", blob, 8)
        for ptr in (f8, f16, f24, f32, f40):
            if ptr:
                if prev is not None and ptr > prev:
                    gaps[ptr - prev] += 1
                prev = ptr
    i += 1
print("相邻指针间距分布:", dict(sorted(gaps.items(), key=lambda x: -x[1])[:10]))
