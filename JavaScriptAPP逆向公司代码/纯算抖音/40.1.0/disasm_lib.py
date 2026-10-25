# -*- coding: utf-8 -*-
"""本地 ARM64 反汇编库: 基于 main_entry 内存镜像 (无需 IDA/.so)。

镜像来源: dump_main_entry.py 从 emu 抓取的加载态内存 (含重定位后的代码)。
用法:
    from disasm_lib import disasm_func, read_va, func_extent
    insns = disasm_func(0x176b38)   # [(addr, mnem, op_str, bytes)]
"""
import json, zlib, os, struct
import capstone

HERE = os.path.dirname(os.path.abspath(__file__))
_IMGDIR = os.path.join(HERE, "main_entry")

_REGS = None
_md = None


def _load():
    global _REGS, _md
    if _REGS is not None:
        return
    with open(os.path.join(_IMGDIR, "manifest.json")) as f:
        m = json.load(f)
    _REGS = []
    for r in m["regions"]:
        with open(os.path.join(_IMGDIR, r["file"]), "rb") as f:
            buf = zlib.decompress(f.read())
        _REGS.append((int(r["begin"], 0), buf))
    _md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_LITTLE_ENDIAN)
    _md.detail = True


def read_va(va, n):
    """读虚拟地址 n 字节; 不在镜像内返回 None。"""
    _load()
    for base, buf in _REGS:
        if base <= va < base + len(buf):
            off = va - base
            return buf[off:off + n]
    return None


def _is_prologue(va):
    """判断 va 是否像函数入口 (pacibsp / stp 系列压栈)。"""
    b = read_va(va, 8)
    if not b or len(b) < 4:
        return False
    w = struct.unpack("<I", b[:4])[0]
    # pacibsp = 0xD503237F
    if w == 0xD503237F:
        return True
    # stp xN, xM, [sp, #-0xNN]!  编码: 0xA9Bxxxxx 高位模式
    if (w >> 22) == 0b1010100101 or (w >> 22) == 0b1010100110:  # stp pre-dec / stp signed
        return True
    # stp x29,x30 或 stp x28.. 常见入口; sub sp
    return False


def func_extent(start, max_insns=20000):
    """线性反汇编确定函数边界: 到 ret/br-epilogue 且下一条像 prologue。"""
    _load()
    code = read_va(start, max_insns * 4 + 16)
    if not code:
        return start, start
    end = start
    count = 0
    for i in _md.disasm(code, start):
        count += 1
        end = i.address + 4
        if i.mnemonic == "ret":
            # 检查后续是否 padding 或新 prologue
            nxt = read_va(end, 4)
            if nxt is None:
                break
            w = struct.unpack("<I", nxt)[0]
            if w == 0xD503201F:  # nop padding
                continue
            if _is_prologue(end) or w == 0:
                break
            # ret 后紧跟非 prologue -> 可能是 padding-free 相邻函数, 也停
            break
        if count >= max_insns:
            break
    return start, end


def disasm_func(start, max_insns=20000):
    """反汇编整个函数, 返回 [(addr, mnem, op_str, raw_u32)]。"""
    _load()
    _, end = func_extent(start, max_insns)
    code = read_va(start, end - start)
    out = []
    for i in _md.disasm(code, start):
        raw = struct.unpack("<I", code[i.address - start:i.address - start + 4])[0]
        out.append((i.address, i.mnemonic, i.op_str, raw))
    return out


def fmt_insns(insns):
    return "\n".join("%08x  %-8s %s" % (a, m, o) for a, m, o, r in insns)


if __name__ == "__main__":
    import sys
    for a in sys.argv[1:]:
        va = int(a, 0)
        ins = disasm_func(va)
        print("===== 0x%X (%d insns) =====" % (va, len(ins)))
        print(fmt_insns(ins))
        print()
