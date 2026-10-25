import ida_bytes
import ida_search
import idc
import keystone
from keystone import *
def analyze_junk_code(junk_insn_ea):
    dword_addr = idc.get_operand_value(junk_insn_ea +8,1)
    subs_ea = junk_insn_ea +12
    imm8 = idc.get_operand_value(subs_ea,2)
    adds_ea = junk_insn_ea +20
    imm28 = idc.get_operand_value(adds_ea,2)
    final_addr = dword_addr - imm8 + imm28
    return final_addr
def gencd(coke, addr):
    ks = Ks(keystone.KS_ARCH_ARM64, keystone.KS_MODE_LITTLE_ENDIAN)
    encod, ct = ks.asm(coke, addr)
    return encod
if __name__ == '__main__':
    hzl = []
    target_bytes = "E007BEA9E27B01A9"
    current_ea = 0
    num = 0
    while True:
        current_ea = ida_search.find_binary(current_ea, idc.BADADDR, target_bytes,16, ida_search.SEARCH_DOWN)
        if current_ea == idc.BADADDR:
            break
        num +=1
        print(f"Found at 0x{current_ea:X}: {idc.GetDisasm(current_ea)}")
        hzl.append(current_ea)
        current_ea +=4
    print(f'找到了{num}个花指令')
    for hz in hzl:
        jmpcode = analyze_junk_code(hz)
        code = f"B {hex(jmpcode)}"
        bCode = gencd(code, hz)
        nopCode = gencd("nop",0)
        ida_bytes.patch_bytes(hz, bytes(bCode))
        ida_bytes.patch_bytes(hz +4, bytes(nopCode) *9)
        print(f"修改 0x{hz:X} -> B 0x{jmpcode:X}")

