import struct
import os

# ***************** 配置区域 *****************
so_path = r"D:\爬虫核心代码包（新版）\js代码包\APP逆向测试包\去除花指令\libsgmainso-6.7.260102.so"
new_so_path = so_path.replace(".so", "_clean.so")

NOP = b'\x1F\x20\x03\xD5'

# 定义 Patch 列表
# type 'nop': 抹除一段区域
# type 'branch': 强行修复跳转（解决 JUMPOUT 问题）
# type 'return_zero': 暴力过检测（让函数直接返回 0）
junk_configs = [
    # --- 1. 修复 JNI_OnLoad 迷宫 ---
    {"range": (0x5B40C, 0x5B40C), "type": "branch", "target_va": 0x5B420}, # 修复 BR X3
    {"range": (0x5B434, 0x5B444), "type": "nop"}, # 清理地址计算
    {"range": (0x5B448, 0x5B450), "type": "nop"}, 
    {"range": (0x5B45C, 0x5B47C), "type": "nop"}, # 清理第一个解密调用
    {"range": (0x5B480, 0x5B488), "type": "nop"},
    {"range": (0x5B494, 0x5B4B4), "type": "nop"}, # 清理第二个解密调用

    # --- 2. 修复子函数 sub_5ECE0 (过检测的关键) ---
    # 规律：0x5ED6C 是 TBZ 标志位检查，如果不符合就 JUMPOUT
    # 我们直接让它跳到业务逻辑入口 0x5ED74
    {"range": (0x5ED5C, 0x5ED6C), "type": "nop"}, # 抹除入口 Flag 检查
    {"range": (0x5ED70, 0x5ED70), "type": "branch", "target_va": 0x5ED74}, # 强制连通

    # --- 3. 暴力过检测模式 (针对所有安全检查函数) ---
    # 如果你不想分析 sub_5ECE0 到底干了啥，直接取消下面这一行的注释
    # 它会在函数开头直接返回 0 (Success)
    # {"range": (0x5ECE0, 0x5ECE0), "type": "return_zero"}, 
    # {"range": (0x75DB4, 0x75DB4), "type": "return_zero"},
    # {"range": (0x120774, 0x120774), "type": "return_zero"},
]

def get_file_offset(va):
    # 针对 libsgmain，虚拟地址通常直接对应文件偏移
    return va 

def patch_it():
    if not os.path.exists(so_path):
        print(f"❌ 找不到文件: {so_path}")
        return

    with open(so_path, "rb") as f:
        data = bytearray(f.read())

    for config in junk_configs:
        start_va, end_va, p_type = config["range"][0], config["range"][1], config["type"]
        start_offset = get_file_offset(start_va)
        
        if p_type == "nop":
            count = (end_va - start_va) // 4 + 1
            for i in range(count):
                data[start_offset + (i * 4) : start_offset + (i * 4) + 4] = NOP
            print(f"✅ [NOP] 0x{start_va:X} - 0x{end_va:X}")

        elif p_type == "branch":
            target_va = config["target_va"]
            offset_val = (target_va - start_va) >> 2
            # 生成 B 指令机器码
            b_instr = 0x14000000 | (offset_val & 0x03FFFFFF)
            data[start_offset:start_offset+4] = struct.pack("<I", b_instr)
            print(f"🎯 [修复跳转] 0x{start_va:X} -> B 0x{target_va:X}")

        elif p_type == "return_zero":
            # 构造: MOV W0, #0; RET
            # MOV W0, #0 -> 00 00 80 52
            # RET        -> C0 03 5F D6
            data[start_offset:start_offset+4] = b'\x00\x00\x80\x52'
            data[start_offset+4:start_offset+8] = b'\xC0\x03\x5F\xD6'
            print(f"🛡️ [暴力过检测] 0x{start_va:X} 已强制返回 0")

    with open(new_so_path, "wb") as f:
        f.write(data)
    print(f"\n✨ 处理完成！新文件: {new_so_path}")

if __name__ == "__main__":
    patch_it()