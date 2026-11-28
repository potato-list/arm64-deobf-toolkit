import sys
import logging
import pyparsing

if not hasattr(pyparsing, "operatorPrecedence"):
    pyparsing.operatorPrecedence = pyparsing.infixNotation

# 如需打印 Miasm 自身的反汇编警告日志，保持下面这行注释即可
# logging.getLogger("asmblock").setLevel(logging.ERROR)

from miasm.analysis.binary import Container
from miasm.analysis.machine import Machine
from miasm.core.locationdb import LocationDB
from funcEngine import FuncExecutionEngine, load_elf_info


class TeeLogger:
    """同时输出到控制台和日志文件，实时刷新防止截断或丢失"""
    def __init__(self, filepath):
        self.terminal = sys.stdout
        self.log = open(filepath, "w", encoding="utf-8")

    def write(self, message):
        self.terminal.write(message)
        self.log.write(message)
        self.log.flush()

    def flush(self):
        self.terminal.flush()
        self.log.flush()


logger = TeeLogger("日志.txt")
sys.stdout = logger
sys.stderr = logger  # 同时捕获 Miasm 的 WARNING / 异常堆栈到 日志.txt

soPath = r"C:\Users\Administrator\Documents\xwechat_files\wxid_1tyoytahus1m22_2da8\msg\file\2026-11\libsgmainso-6.7.260202.patched.so"

start_addrs = [
    0x174F00
]

relocs, bss_range = load_elf_info(soPath)
loc_db = LocationDB()
with open(soPath, "rb") as f:
    container = Container.from_stream(f, loc_db)

machine = Machine("aarch64l")
mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)
ira = machine.lifter_model_call(mdis.loc_db)

all_resolved = {}
total = len(start_addrs)

for idx, addr in enumerate(start_addrs, 1):
    print(f"\n{'#' * 60}")
    print(f"[{idx}/{total}] 开始分析函数: 0x{addr:x}")
    print(f"{'#' * 60}")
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

        # 改为 step=True 打印所有指令与寄存器状态
        resolved = sb.run_at_into_func(mdis, ira, addr, step=True, max_steps=1000)
        for br_addr, targets in resolved.items():
            all_resolved.setdefault(br_addr, set()).update(targets)
    except Exception as e:
        print(f"[!] 函数 0x{addr:x} 分析异常，已跳过: {e}")

print("\n" + "=" * 60)
print(f"[+] 全部 {total} 个函数分析完成，共汇总 {len(all_resolved)} 处间接跳转:")
for br_addr, targets in sorted(all_resolved.items()):
    t_str = ", ".join(f"0x{t:x}" for t in sorted(targets))
    print(f"    0x{br_addr:x} (BR)  --->  {t_str}")
print("=" * 60)