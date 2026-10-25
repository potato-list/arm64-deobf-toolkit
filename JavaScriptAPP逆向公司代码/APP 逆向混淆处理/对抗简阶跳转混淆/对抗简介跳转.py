import struct
from keystone import Ks, KS_ARCH_ARM64, KS_MODE_LITTLE_ENDIAN
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

class TaobaoSmartPatcher:
    def __init__(self, filepath):
        self.filepath = filepath
        with open(filepath, 'rb') as f:
            self.data = bytearray(f.read())
        self.ks = Ks(KS_ARCH_ARM64, KS_MODE_LITTLE_ENDIAN)
        self.cs = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
        self.cs.detail = True
        self.patches_count = 0
        self._parse_segments()

    def _parse_segments(self):
        self.segments = []
        e_phoff = struct.unpack_from('<Q', self.data, 0x20)[0]
        e_phentsize = struct.unpack_from('<H', self.data, 0x36)[0]
        e_phnum = struct.unpack_from('<H', self.data, 0x38)[0]
        for i in range(e_phnum):
            off = e_phoff + i * e_phentsize
            p_type = struct.unpack_from('<I', self.data, off)[0]
            if p_type == 1:
                p_offset = struct.unpack_from('<Q', self.data, off + 8)[0]
                p_vaddr = struct.unpack_from('<Q', self.data, off + 16)[0]
                p_filesz = struct.unpack_from('<Q', self.data, off + 32)[0]
                p_memsz = struct.unpack_from('<Q', self.data, off + 40)[0]
                self.segments.append({
                    'offset': p_offset, 'vaddr': p_vaddr,
                    'filesz': p_filesz, 'memsz': p_memsz
                })

    def vaddr_to_offset(self, vaddr):
        for seg in self.segments:
            if seg['vaddr'] <= vaddr < seg['vaddr'] + seg['memsz']:
                return seg['offset'] + (vaddr - seg['vaddr'])
        return None

    def patch_branch(self, from_vaddr, to_vaddr):
        offset = self.vaddr_to_offset(from_vaddr)
        if offset is not None:
            encoding, _ = self.ks.asm(f"b #0x{to_vaddr:x}", from_vaddr)
            self.data[offset:offset + 4] = bytes(encoding)
            self.patches_count += 1
            print(f"  [+] 成功直连: 0x{from_vaddr:06X} -> B 0x{to_vaddr:06X}")

    def nop_range(self, start_vaddr, end_vaddr):
        if end_vaddr <= start_vaddr:
            return
        start_off = self.vaddr_to_offset(start_vaddr)
        if start_off is None:
            return
        size = end_vaddr - start_vaddr
        nop = b'\x1f\x20\x03\xd5'  # ARM64 NOP
        for i in range(0, size, 4):
            self.data[start_off + i:start_off + i + 4] = nop

    def fix_taobao_obfuscation(self, start_addr, end_addr):
        file_offset = self.vaddr_to_offset(start_addr)
        if file_offset is None:
            print(f"[!] 起始地址 0x{start_addr:X} 无效")
            return

        code_size = end_addr - start_addr
        code_bytes = bytes(self.data[file_offset:file_offset + code_size])
        insns = list(self.cs.disasm(code_bytes, start_addr))

        for idx, insn in enumerate(insns):
            if insn.mnemonic == 'br' and 'x8' in insn.op_str.lower():
                br_addr = insn.address
                
                # 检查前置指令：淘宝sgmainso的Fall-through假跳转通常带有 ADRP X8, ... 和 LDR X8, [X8, ...]
                # 如果是真实的业务跳转，其计算方式往往包含复杂的算术偏移。
                # 我们可以安全地将这类 Fall-through 目标统一指向 br_addr + 4
                target_addr = br_addr + 4

                # 向上寻找计算 X8 的起点
                patch_start = br_addr
                for back in range(1, min(idx + 1, 8)):
                    prev = insns[idx - back]
                    if prev.mnemonic == 'adrp' and 'x8' in prev.op_str.lower():
                        patch_start = prev.address
                        break

                # 执行精准 Patch：将计算起点改为无条件跳转至下一条指令，中间清 NOP
                self.patch_branch(patch_start, target_addr)
                if br_addr > patch_start:
                    self.nop_range(patch_start + 4, br_addr + 4)

        print(f"\n[*] 区间 0x{start_addr:X} ~ 0x{end_addr:X} 扫描与过滤完成！")

    def save(self, output_path):
        with open(output_path, 'wb') as f:
            f.write(self.data)
        print(f"[*] 修复后文件已保存: {output_path}")
        print(f"[*] 累计清理/修复间接跳转陷阱: {self.patches_count} 处")

def main():
    so_path = r"E:\爬虫代码\爬虫代码\爬虫代码包\爬虫核心代码包（新版）\js代码包\APP 逆向混淆处理\so文件保存\淘宝 10.64.30\libsgmainso-6.8.260602.so"
    out_path = so_path.replace(".so", ".smart_fixed.so")

    patcher = TaobaoSmartPatcher(so_path)

    # 精准覆盖 sub_CC570 所在的完整混淆区间
    print("[*] 正在智能清洗淘宝 sgmainso 间接跳转...")
    patcher.fix_taobao_obfuscation(0xCC570, 0xCDA00)
    # 
    patcher.fix_taobao_obfuscation(0x1A7CF0, 0x1A7D18)

    patcher.save(out_path)

if __name__ == '__main__':
    main()



