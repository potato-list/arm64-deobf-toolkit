import os
import sys
import json
import re
import struct
import logging
import argparse
import pyparsing

if not hasattr(pyparsing, "operatorPrecedence"):
    pyparsing.operatorPrecedence = pyparsing.infixNotation

logging.getLogger("asmblock").setLevel(logging.ERROR)

from miasm.analysis.binary import Container
from miasm.analysis.machine import Machine
from miasm.core.locationdb import LocationDB
from funcEngine import FuncExecutionEngine, load_elf_info


def is_br_insn(insn: int) -> bool:
    """BR / BRAA / BRAB —— 只有这些指令才允许被改写成 B 或 NOP"""
    return (insn & 0xFFFFFC1F) == 0xD61F0000 or (insn & 0xFFFFFC00) in (0xD71F0800, 0xD71F0C00)


def encode_arm64_b(src_addr: int, dst_addr: int) -> bytes:
    offset = dst_addr - src_addr
    if offset % 4 != 0:
        raise ValueError(f"跳转偏移未4字节对齐: 0x{src_addr:x} -> 0x{dst_addr:x}")
    if not (-0x8000000 <= offset < 0x8000000):
        raise ValueError(f"跳转距离超出 ±128MB: 0x{src_addr:x} -> 0x{dst_addr:x}")
    imm26 = (offset >> 2) & 0x03FFFFFF
    return struct.pack("<I", 0x14000000 | imm26)


def encode_arm64_nop() -> bytes:
    return struct.pack("<I", 0xD503201F)


def parse_pt_load(data: bytes):
    if data[:4] != b"\x7fELF" or data[4] != 2:
        raise ValueError("不是有效的 ELF64 文件")
    e_phoff = struct.unpack_from("<Q", data, 32)[0]
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 54)
    segs = []
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        p_type, _, p_offset, p_vaddr, _, p_filesz, _, _ = struct.unpack_from("<IIQQQQQQ", data, off)
        if p_type == 1:
            segs.append((p_vaddr, p_offset, p_filesz))
    return segs


def vaddr_to_file_offset(vaddr: int, load_segs):
    for seg_vaddr, seg_off, seg_filesz in load_segs:
        if seg_vaddr <= vaddr < seg_vaddr + seg_filesz:
            return seg_off + (vaddr - seg_vaddr)
    return None


def load_tasks_from_txt(txt_path: str):
    """
    自动识别 br_funcs.txt 中的两种格式：
    1. 纯函数地址: 0x58770                     -> 加入待分析函数列表
    2. 已解出跳转: 0xcf2f4 (BR)  --->  0xcf2f8 -> 直接加入待 Patch 字典
    """
    target_funcs = []
    direct_jumps = {}

    if not os.path.exists(txt_path):
        return target_funcs, direct_jumps

    with open(txt_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            # 格式 2: 0xcf2f4 (BR)  --->  0xcf2f8
            m_jump = re.match(r"^(0x[0-9a-fA-F]+).*?--->\s*(0x[0-9a-fA-F]+)$", line)
            if m_jump:
                src = int(m_jump.group(1), 16)
                dst = int(m_jump.group(2), 16)
                direct_jumps.setdefault(src, set()).add(dst)
                continue

            # 格式 1: 纯地址 0x58770
            m_addr = re.match(r"^(0x[0-9a-fA-F]+)$", line)
            if m_addr:
                target_funcs.append(int(m_addr.group(1), 16))
                continue

            print(f"[!] 忽略无法识别的行: {line}")

    return target_funcs, direct_jumps


def load_vmp_targets(json_path: str):
    """只导入 vmp_detect 已证明的常量目标; 多目标/候选集不能改写成唯一 B。"""
    tool_dir = os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "函数切片"))
    if tool_dir not in sys.path:
        sys.path.insert(0, tool_dir)
    from vmp_detect import load_br_hints
    hints = load_br_hints(json_path)
    if hints["conflicts"]:
        raise ValueError("VMP JSON 存在互相矛盾的常量目标, 已拒绝 Patch: %s"
                         % hints["conflicts"][:3])
    return hints["single"]


def patch_so_file(so_path: str, out_path: str, resolved_jumps: dict):
    with open(so_path, "rb") as f:
        buf = bytearray(f.read())

    load_segs = parse_pt_load(buf)
    patched_count = 0
    skipped_multi = 0

    for br_addr, targets in sorted(resolved_jumps.items()):
        if len(targets) != 1:
            skipped_multi += 1
            continue

        target = next(iter(targets))
        file_off = vaddr_to_file_offset(br_addr, load_segs)
        if file_off is None:
            continue

        # 改写前确认该地址上确实是 BR 系列指令，避免把无关代码改成 B
        cur_insn = struct.unpack_from("<I", buf, file_off)[0]
        if not is_br_insn(cur_insn):
            print(f"    [SKIP] 0x{br_addr:x} 不是 BR 指令 (0x{cur_insn:08X})")
            continue

        try:
            if target == br_addr + 4:
                patch_bytes = encode_arm64_nop()
                action = "NOP"
            else:
                patch_bytes = encode_arm64_b(br_addr, target)
                action = f"B 0x{target:x}"
            buf[file_off : file_off + 4] = patch_bytes
            patched_count += 1
            print(f"    [OK] 0x{br_addr:x} (file_off=0x{file_off:x})  ==>  {action}")
        except Exception as e:
            print(f"    [跳过] 0x{br_addr:x} -> 0x{target:x}: {e}")

    with open(out_path, "wb") as f:
        f.write(buf)

    print("\n" + "=" * 60)
    print(f"[+] 批量 Patch 完成！")
    print(f"    成功 Patch: {patched_count} 处")
    print(f"    多目标跳过: {skipped_multi} 处")
    print(f"    输出文件  : {out_path}")
    print("=" * 60)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="按 br_funcs 列表分析并 patch 间接跳转")
    ap.add_argument("--so", required=True, help="输入的 ELF64 SO 路径（必须是原始文件）")
    ap.add_argument("--txt", default=os.path.join(here, "br_funcs.txt"), help="任务列表文件")
    ap.add_argument("--out", help="输出 SO 路径（默认 <so>.patched.so）")
    ap.add_argument("--vmp-json", help="vmp_detect.py --json 结果；仅 Patch 已证明的单目标 BR")
    args = ap.parse_args()

    so_path = args.so
    funcs_txt = args.txt

    base_name, ext = os.path.splitext(so_path)
    out_path = args.out or f"{base_name}.patched{ext}"

    target_funcs, all_resolved_jumps = load_tasks_from_txt(funcs_txt)
    print(f"[+] 从 {funcs_txt} 加载: 待分析函数={len(target_funcs)} 个, 直接 Patch 跳转={len(all_resolved_jumps)} 处")

    if args.vmp_json:
        try:
            vmp_targets = load_vmp_targets(args.vmp_json)
        except (OSError, ValueError, json.JSONDecodeError) as e:
            ap.error("无法导入 VMP JSON: %s" % e)
        for br_addr, target in vmp_targets.items():
            all_resolved_jumps.setdefault(br_addr, set()).add(target)
        print(f"[+] 从 VMP JSON 导入 {len(vmp_targets)} 处单目标 BR")

    # 只有存在待分析函数时才启动 Miasm 符号执行
    if target_funcs:
        relocs, bss_range = load_elf_info(so_path)
        loc_db = LocationDB()
        with open(so_path, "rb") as f:
            container = Container.from_stream(f, loc_db)

        machine = Machine("aarch64l")
        mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)
        ira = machine.lifter_model_call(mdis.loc_db)

        total = len(target_funcs)
        for idx, start_addr in enumerate(target_funcs, 1):
            print(f"\n[{idx}/{total}] 正在分析函数: 0x{start_addr:x}")
            try:
                sb = FuncExecutionEngine(
                    ira,
                    container=container,
                    so_path=None,
                    bss_zero=True,
                    follow_calls=False,
                )
                sb.relocs = relocs
                sb.bss_range = bss_range

                resolved = sb.run_at_into_func(mdis, ira, start_addr, step=False, max_steps=600)
                for br_addr, targets in resolved.items():
                    all_resolved_jumps.setdefault(br_addr, set()).update(targets)
            except Exception as e:
                print(f"[!] 函数 0x{start_addr:x} 分析异常，已跳过: {e}")

    if all_resolved_jumps:
        patch_so_file(so_path, out_path, all_resolved_jumps)
    else:
        print("[!] 未找到任何可 Patch 的间接跳转")


if __name__ == "__main__":
    main()