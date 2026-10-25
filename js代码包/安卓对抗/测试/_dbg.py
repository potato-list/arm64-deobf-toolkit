# -*- coding: utf-8 -*-
import os
import sys
import struct

import pyparsing
if not hasattr(pyparsing, "operatorPrecedence"):
    pyparsing.operatorPrecedence = getattr(pyparsing, "infix_notation", getattr(pyparsing, "infixNotation", None))

from miasm.analysis.binary import Container
from miasm.analysis.machine import Machine
from miasm.core.locationdb import LocationDB
from miasm.expression.expression import ExprId, ExprInt, ExprMem

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from funcEngine import FuncExecutionEngine

SO = r"F:\so文件库合计\libsgmainso-6.8.260901.so"


def parse_phdrs(data):
    e_phoff = struct.unpack_from("<Q", data, 0x20)[0]
    e_phentsize = struct.unpack_from("<H", data, 0x36)[0]
    e_phnum = struct.unpack_from("<H", data, 0x38)[0]
    loads, dyn = [], None
    for i in range(e_phnum):
        b = e_phoff + i * e_phentsize
        p_type = struct.unpack_from("<I", data, b)[0]
        p_offset = struct.unpack_from("<Q", data, b + 8)[0]
        p_vaddr = struct.unpack_from("<Q", data, b + 16)[0]
        p_memsz = struct.unpack_from("<Q", data, b + 40)[0]
        if p_type == 1:
            loads.append((p_offset, p_vaddr, p_memsz))
    return loads


data = open(SO, "rb").read()
loads = parse_phdrs(data)
loc_db = LocationDB()
with open(SO, "rb") as f:
    container = Container.from_stream(f, loc_db)
machine = Machine("aarch64l")
mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)
ira = machine.lifter_model_call(mdis.loc_db)

for blk_start in (0x6D198, 0x671BC):
    print("=" * 70)
    print(f"[block] {hex(blk_start)}")
    asm_cfg = mdis.dis_multiblock(blk_start)
    ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)
    blk = ir_cfg.get_block(blk_start)
    if blk is None:
        print("  get_block None")
        continue
    print("  --- asm ---")
    for line in mdis.dis_block(blk_start).lines:
        print(f"   {hex(line.offset)}  {line}")
    for step in (0, 1):
        sb = FuncExecutionEngine(ira)
        sb.symbols[ExprId("X29", 64)] = ExprInt(0x7000000000, 64)
        if step == 1:
            sb.symbols[ExprMem(ExprInt(0x6D1CC, 64), 32)] = ExprInt(0x1A2, 32)
        sb.eval_updt_irblock(blk)
        dst = sb.eval_expr(ira.IRDst)
        print(f"  [preload_lit={step}] IRDst = {dst}")
        if step == 0:
            for addr in (0x6D1CC,):
                off = None
                for o, va0, msz in loads:
                    if va0 <= addr < va0 + msz:
                        off = o + (addr - va0)
                raw = data[off:off + 4] if off is not None else b""
                print(f"     file[{hex(addr)}] off={hex(off) if off else None} raw={raw.hex(' ')}")
