# ==================== 1. pyparsing 兼容性补丁 (必须置顶) ====================
import pyparsing

if not hasattr(pyparsing, "operatorPrecedence"):
    # pyparsing 3.x 使用 infix_notation 替代了已废弃的 operatorPrecedence
    pyparsing.operatorPrecedence = getattr(
        pyparsing, "infix_notation", getattr(pyparsing, "infixNotation", None)
    )
# ==============================================================================

import re
import struct
from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection

from miasm.analysis.binary import Container
from miasm.analysis.machine import Machine
from miasm.core.locationdb import LocationDB
from miasm.expression.expression import ExprId, ExprInt, ExprMem

# 自定义符号执行引擎
from funcEngine import FuncExecutionEngine

# ==================== 配置项 ====================
soPath = r"F:\so文件库合计\libsgmainso-6.8.260901.so"
start_addr = 0x6D198

# sub_6CE7C 这朵 BR X22 花的 X22 由花块内 ADR 自算，不需要注入基址
X22_BASE_ADDR = 0x0


def get_elf_section_containing(elf, vaddr):
    """获取包含指定虚拟地址的 ELF Section"""
    for section in elf.iter_sections():
        sh_addr = section["sh_addr"]
        sh_size = section["sh_size"]
        if sh_addr <= vaddr < sh_addr + sh_size:
            return section
    return None


def is_valid_text_address(elf, target_vaddr):
    """判断地址是否落在可执行段 (.text 等) 中"""
    sec = get_elf_section_containing(elf, target_vaddr)
    if sec and (sec["sh_flags"] & 0x4):  # SHF_EXECINSTR 标记
        return True, sec.name
    return False, None


def read_raw_bytes(so_path, target_vaddr, size=8):
    """从 ELF 二进制对应段读取原始字节"""
    with open(so_path, "rb") as f:
        elf = ELFFile(f)
        sec = get_elf_section_containing(elf, target_vaddr)
        if sec:
            offset_in_sec = target_vaddr - sec["sh_addr"]
            data = sec.data()
            if offset_in_sec + size <= len(data):
                return data[offset_in_sec : offset_in_sec + size]
    return None


def resolve_jump_table_target(so_path, target_mem_addr, x22_base, br_pc):
    """
    解析跳转表项对应的真实函数地址：
    1. 检索重定位表 (Relocation Table)
    2. 尝试作为 64 位绝对指针
    3. 尝试作为 32 位相对基址 / 相对 PC 偏移
    """
    with open(so_path, "rb") as f:
        elf = ELFFile(f)

        # ---------------- 方案 1: 检查重定位表 ----------------
        for section in elf.iter_sections():
            if isinstance(section, RelocationSection):
                for rel in section.iter_relocations():
                    if rel["r_offset"] == target_mem_addr:
                        addend = rel.get("r_addend", 0)
                        dest = addend & 0xFFFFFFFFFFFFFFFF
                        print("-" * 50)
                        print(f"[+] [重定位表命中] 内存地址: 0x{target_mem_addr:X}")
                        print(f"[*] 重定位类型: {rel['r_info_type']}")
                        print(f"[*] 目标函数偏移: 0x{dest:X}")
                        print("-" * 50)
                        return dest

        # ---------------- 方案 2: 读取原始二进制数据分析 ----------------
        raw_8bytes = read_raw_bytes(so_path, target_mem_addr, 8)
        if not raw_8bytes:
            print(f"[-] 内存地址 0x{target_mem_addr:X} 未映射到有效的 ELF 段！")
            return None

        val_u64 = struct.unpack("<Q", raw_8bytes)[0]
        val_u32 = struct.unpack("<I", raw_8bytes[:4])[0]
        val_s32 = struct.unpack("<i", raw_8bytes[:4])[0]

        hex_dump = " ".join(f"{b:02X}" for b in raw_8bytes)
        print("-" * 50)
        print(f"[*] 内存地址 0x{target_mem_addr:X} 处的原始字节: [ {hex_dump} ]")

        # 2.1 检查是否是绝对地址代码指针
        is_exec, sec_name = is_valid_text_address(elf, val_u64)
        if is_exec:
            print(f"[+] [绝对指针命中] 读取到代码段 {sec_name} 目标: 0x{val_u64:X}")
            print("-" * 50)
            return val_u64

        # 2.2 检查是否是相对 X22 基址偏移
        target_cand1 = (x22_base + val_s32) & 0xFFFFFFFFFFFFFFFF
        is_exec, sec_name = is_valid_text_address(elf, target_cand1)
        if is_exec:
            print(f"[+] [相对基址命中] 目标 = X22 + int32(0x{val_s32:X}): 0x{target_cand1:X} ({sec_name})")
            print("-" * 50)
            return target_cand1

        # 2.3 检查是否是相对当前 BR 指令 PC 偏移
        target_cand2 = (br_pc + val_s32) & 0xFFFFFFFFFFFFFFFF
        is_exec, sec_name = is_valid_text_address(elf, target_cand2)
        if is_exec:
            print(f"[+] [相对PC命中] 目标 = PC + int32(0x{val_s32:X}): 0x{target_cand2:X} ({sec_name})")
            print("-" * 50)
            return target_cand2

        # 2.4 未能命中任何已知可执行区域
        print(f"[!] 警告: 静态二进制中该地址未直接呈现有效代码指针。")
        print(f"    - 作为 64位 无符号整数: 0x{val_u64:X}")
        print(f"    - 作为 32位 相对基地址: 0x{target_cand1:X}")
        print(f"    - 若该 SO 带有运行期解密逻辑，该数据属于未初始化的占位符。")
        print("-" * 50)
        return val_u64


def auto_find_x22_base(mdis, target_addr, max_back_search=100):
    """从目标地址向上自动搜索 ADRP/ADD 对 X22 的基地址配置"""
    for offset in range(4, max_back_search * 4, 4):
        check_addr = target_addr - offset
        try:
            asm_blk = mdis.dis_block(check_addr)
            if not asm_blk:
                continue
            for i, line in enumerate(asm_blk.lines):
                if line.name == "ADRP" and str(line.args[0]) == "X22":
                    adrp_imm = int(line.args[1])
                    if i + 1 < len(asm_blk.lines):
                        next_line = asm_blk.lines[i + 1]
                        if next_line.name == "ADD" and str(next_line.args[0]) == "X22":
                            add_imm = int(next_line.args[2])
                            return adrp_imm + add_imm
                    return adrp_imm
        except Exception:
            continue
    return None


def extract_mem_address(expr_str):
    """从求值后的表达式中提取绝对内存地址，例如 @64[0x450B30] -> 0x450B30"""
    m = re.search(r"@64\[0x([0-9a-fA-F]+)\]", expr_str)
    if m:
        return int(m.group(1), 16)
    return None


if __name__ == "__main__":
    loc_db = LocationDB()
    with open(soPath, "rb") as f_bin:
        container = Container.from_stream(f_bin, loc_db)

    # 架构配置: ARM64 小端
    machine = Machine("aarch64l")
    mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)
    ira = machine.lifter_model_call(mdis.loc_db)

    sb = FuncExecutionEngine(ira)
    print(f"[*] 符号执行引擎已初始化: {sb}")

    # 1. 形态B(BR X22)：令帧指针定值，让 [X29-0x48] 栈槽可寻址；并预加载 LDRSW 字面量池
    sb.symbols[ExprId("X29", 64)] = ExprInt(0x7000000000, 64)
    sb.symbols[ExprMem(ExprInt(0x6D1CC, 64), 32)] = ExprInt(0x1A2, 32)
    print("[*] 已注入 X29 定值，并预加载字面量池 @0x6D1CC = 0x1A2")

    # 2. 只对花块做单块符号执行（不沿 IRDst 继续往下走，避免结果被后续块覆盖）
    asm_cfg = mdis.dis_multiblock(start_addr)
    ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)
    blk = ir_cfg.get_block(start_addr)
    if blk is None:
        raise RuntimeError(f"未能取到 0x{start_addr:X} 的 IR 基本块")
    sb.eval_updt_irblock(blk)

    # 3. 形态B 的落点直接就是 IRDst 的整数值，无需再查内存表
    dst = sb.eval_expr(ira.IRDst)
    print(f"\n[*] BR X22 的目标表达式: {dst}")
    if isinstance(dst, ExprInt):
        print(f"[+] BR X22 跳转落点 = 0x{int(dst):X}")
    else:
        print(f"[-] 仍含未决寄存器，需补充预加载: {dst}")




