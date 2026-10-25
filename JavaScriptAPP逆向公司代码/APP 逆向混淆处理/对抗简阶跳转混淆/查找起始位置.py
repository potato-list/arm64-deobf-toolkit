import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from miasm.analysis.binary import Container
from miasm.analysis.machine import Machine
from miasm.core.locationdb import LocationDB

# ===================== 配置路径 =====================
soPath = r"E:\爬虫代码\爬虫代码\爬虫代码包\爬虫核心代码包（新版）\js代码包\APP 逆向混淆处理\so文件保存\淘宝 10.64.30\libsgmainso-6.8.260602.so"
func_check_list = [
    0x1ABD00,
    0x1ABD0C
]

# ===================== 初始化 Miasm & Capstone =====================
loc_db = LocationDB()
container = Container.from_stream(open(soPath, "rb"), loc_db)
machine = Machine("aarch64l")
mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)

cs = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
cs.detail = True

print("=" * 100)
print("             函数汇编指令解析 & 混淆/间接跳转自动标注")
print("=" * 100)

for check_addr in func_check_list:
    cfg = mdis.dis_multiblock(check_addr)
    block_list = list(cfg.blocks)
    if not block_list:
        print(f"\n[!] 0x{check_addr:X} 无法解析出代码块")
        continue

    all_instr = []
    for blk in block_list:
        for instr in blk.lines:
            all_instr.append(instr)

    if not all_instr:
        print(f"\n[!] 0x{check_addr:X} 没有解析到指令")
        continue

    all_instr_sorted = sorted(all_instr, key=lambda x: x.offset)
    func_start = min(i.offset for i in all_instr_sorted)
    func_end = max(i.offset for i in all_instr_sorted)

    print(f"\n输入偏移: 0x{check_addr:X}")
    print(f"解析起始: 0x{func_start:X}")
    print(f"解析结束: 0x{func_end:X}")
    print("-" * 100)
    print(f"{'地址':<12} | {'指令内容':<35} | {'混淆分析 / 跳转标注'}")
    print("-" * 100)

    total_len = len(all_instr_sorted)
    for idx, instr in enumerate(all_instr_sorted):
        addr = instr.offset
        instr_str = str(instr).strip()
        annotation = ""

        # ---------------- 模式 1: 间接跳转 BR X8 及其引导计算块 ----------------
        if instr.name == "BR" and "X8" in instr_str.upper():
            target_addr = addr + 4
            annotation = f"[间接跳转] 实际跳转目标 -> 0x{target_addr:X}"

        # 向上探测是否是引导 BR 的计算序列 (ADRP / LDR / ADD)
        elif instr.name == "ADRP":
            # 检查后续 4 条指令内是否接 BR X8
            for forward in range(1, 5):
                if idx + forward < total_len:
                    next_insn = all_instr_sorted[idx + forward]
                    if next_insn.name == "BR" and "X8" in str(next_insn).upper():
                        br_addr = next_insn.offset
                        real_target = br_addr + 4
                        annotation = f"[间接跳转计算起点] 计算范围: 0x{addr:X} ~ 0x{br_addr:X} -> 直连目标 0x{real_target:X}"
                        break

        # ---------------- 模式 2: 不透明谓词 (TBNZ / CBZ / B.cond) ----------------
        elif instr.name in ["TBNZ", "TBZ"]:
            annotation = f"[条件分流/谓词] 分支点，需关注真实后继块"
        
        elif instr.name in ["CBZ", "CBNZ"]:
            annotation = f"[零值校验/异常退出分支]"

        # ---------------- 模式 3: 栈写入特征 ----------------
        elif "STR" in instr.name and "[SP" in instr_str.upper():
            if "0x4" in instr_str or "0x5" in instr_str or "0x6" in instr_str:
                annotation = f"[大栈帧操作] 处于函数体内部，非函数头序言"

        print(f"0x{addr:<10X} | {instr_str:<35} | {annotation}")

print("\n" + "=" * 100)
print("解析完成")
print("=" * 100)


