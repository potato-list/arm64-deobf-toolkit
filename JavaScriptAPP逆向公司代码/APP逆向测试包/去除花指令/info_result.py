import idc
import idautils
import idaapi

def patch_junk_code(start_address, end_address):
    addr = start_address
    while addr < end_address:
        # 查找特征：例如 0xEB 0x01 (JMP 到下一条指令的下一字节)
        if idc.get_wide_byte(addr) == 0xEB and idc.get_wide_byte(addr + 1) == 0x01:
            # 将花指令部分填充为 NOP (0x90)
            # 这里的逻辑是识别到跳转偏移后，将干扰字节抹除
            idc.patch_byte(addr, 0x90)     # patch jmp
            idc.patch_byte(addr + 1, 0x90) # patch offset
            idc.patch_byte(addr + 2, 0x90) # patch junk byte
            print(f"Patched junk code at: {hex(addr)}")
            addr += 3
        else:
            addr += 1

# 调用示例：对当前选中的区域或整个段进行处理
patch_junk_code(idc.get_segm_start(idc.here()), idc.get_segm_end(idc.here()))



