# -*- coding: utf-8 -*-
"""
复用 跳转花.py 的符号执行引擎，自动解析 libsgmainso sub_67214 里全部 "BR X8" 跳转花的真实落点。

设计原则：不做任何"手工猜测"——
  * 花块：对函数范围逐 4 字节扫描，凡"首指令 ADRP/ADRL 定 X8 + 末指令 BR X8"的块即花块，自动收集；
  * 表页/表基址：由花块首两条指令 ADRP(imm<<12) 与 ADD(imm) 的操作数现场推算，不硬编码；
  * 表项真值：slot 在文件里是 0，真值来自 R_AARCH64_RELATIVE 重定位 addend，按 Elf64_Rela 结构解析后灌入符号内存。

唯一外部输入是 FUNC_LO/FUNC_HI，即 IDA 归属 sub_67214 的地址范围(entry 0x67214 size 0x5E4 -> 0x677F8，
尾部 function chunk 自 0x66A7C 起)。
"""
import os
import sys
import struct
import importlib.util
from miasm.expression.expression import ExprInt, ExprMem
BASE = r"f:\GitHub仓库\home_test\爬虫核心代码包（新版）\js代码包\安卓对抗\测试"
sys.path.insert(0, BASE)
spec = importlib.util.spec_from_file_location("jh", os.path.join(BASE, "跳转花.py"))
jh = importlib.util.module_from_spec(spec)
sys.modules["jh"] = jh
spec.loader.exec_module(jh)  # 触发 pyparsing 补丁 + 载入 engine

SO = r"F:\so文件库合计\libsgmainso-6.8.260901.so"

# IDA 归属 sub_67214 的范围
FUNC_LO, FUNC_HI = 0x66A7C, 0x677F8

PT_LOAD, PT_DYNAMIC = 1, 2


def parse_phdrs(data):
    """该 SO 的 section header 已损坏，只能手工解析 program header。"""
    e_phoff = struct.unpack_from("<Q", data, 0x20)[0]
    e_phentsize = struct.unpack_from("<H", data, 0x36)[0]
    e_phnum = struct.unpack_from("<H", data, 0x38)[0]
    loads, dyn = [], None
    for i in range(e_phnum):
        b = e_phoff + i * e_phentsize
        p_type = struct.unpack_from("<I", data, b)[0]
        p_offset = struct.unpack_from("<Q", data, b + 8)[0]
        p_vaddr = struct.unpack_from("<Q", data, b + 16)[0]
        p_filesz = struct.unpack_from("<Q", data, b + 32)[0]
        p_memsz = struct.unpack_from("<Q", data, b + 40)[0]
        if p_type == PT_LOAD:
            loads.append((p_offset, p_vaddr, p_filesz, p_memsz))
        elif p_type == PT_DYNAMIC:
            dyn = (p_offset, p_vaddr, p_filesz, p_memsz)
    return loads, dyn


def vaddr_to_fileoff(loads, va):
    for off, va0, _fsz, msz in loads:
        if va0 <= va < va0 + msz:
            return off + (va - va0)
    return None


def load_reloc_memory(sb, data, page, size):
    """把 [page, page+size) 内 R_AARCH64_RELATIVE(type=1027) 的 addend 预加载进符号内存。"""
    loads, dyn = parse_phdrs(data)
    d_off, _d_va, d_fsz, _d_msz = dyn
    tags = {}
    for i in range(d_fsz // 16):
        tag, val = struct.unpack_from("<QQ", data, d_off + i * 16)
        if tag == 0:
            break
        tags.setdefault(tag, val)
    rela_va = tags[7]          # DT_RELA
    rela_sz = tags[8]          # DT_RELASZ
    rela_ent = tags.get(9, 24)
    fbase = vaddr_to_fileoff(loads, rela_va)
    count = 0
    for i in range(rela_sz // rela_ent):
        r_off, _info, r_add = struct.unpack_from("<QQq", data, fbase + i * rela_ent)
        if page <= r_off < page + size and r_add:
            sb.symbols[ExprMem(ExprInt(r_off, 64), 64)] = ExprInt(r_add & 0xFFFFFFFFFFFFFFFF, 64)
            count += 1
    return count


def find_flowers(mdis, lo, hi):
    """逐 4 字节扫描：识别"首 ADRP(定 X8) + 末 BR X8"的花块。返回 (块起点, BR地址, 指令行)。"""
    sites = []
    a = lo
    while a < hi:
        try:
            blk = mdis.dis_block(a)
        except Exception:
            a += 4
            continue
        if not blk or not blk.lines:
            a += 4
            continue
        head, tail = blk.lines[0], blk.lines[-1]
        if head.name in ("ADRP", "ADRL") and str(head.args[0]) == "X8" \
                and tail.name == "BR" and str(tail.args[0]) == "X8":
            sites.append((head.offset, tail.offset, blk.lines))
            a = tail.offset + 4          # 跳过本花块
        else:
            a += 4
    return sites


def main():
    data = open(SO, "rb").read()
    loc_db = jh.LocationDB()
    with open(SO, "rb") as f:
        container = jh.Container.from_stream(f, loc_db)
    machine = jh.Machine("aarch64l")
    mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)
    ira = machine.lifter_model_call(mdis.loc_db)

    sites = find_flowers(mdis, FUNC_LO, FUNC_HI)

    # 由花块首两条指令现场推算表页与表基址，不硬编码
    first_lines = sites[0][2]
    page = (sites[0][0] & ~0xFFF) + int(first_lines[0].args[1])   # ADRP: PC页 + (imm<<12)
    table_base = page + int(first_lines[1].args[2])              # ADD:  页基 + 页内偏移
    print(f"[*] 自动识别花块 {len(sites)} 处；由 ADRP/ADD 操作数推算：表页=0x{page:X} 表基址=0x{table_base:X}")
    print("=" * 80)
    print(f"{'花块起点':>10} {'BR指令':>10} | {'IRDst表达式':<26} | 真实落点")
    print("-" * 80)

    for blk_start, br_addr, _lines in sites:
        sb = jh.FuncExecutionEngine(ira)                  # 每站点独立符号状态
        load_reloc_memory(sb, data, page, 0x1000)         # 现场推导的表页窗口

        asm_cfg = mdis.dis_multiblock(blk_start)
        ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)
        blk = ir_cfg.get_block(blk_start)
        if blk is None:
            print(f"{hex(blk_start):>10} {hex(br_addr):>10} | <取块失败>")
            continue
        sb.eval_updt_irblock(blk)
        dst = sb.eval_expr(ira.IRDst)
        dst_int = int(dst) if isinstance(dst, ExprInt) else None
        print(f"{hex(blk_start):>10} {hex(br_addr):>10} | {str(dst):<26} | "
              f"{hex(dst_int) if dst_int is not None else '未解析'}")


if __name__ == "__main__":
    main()
