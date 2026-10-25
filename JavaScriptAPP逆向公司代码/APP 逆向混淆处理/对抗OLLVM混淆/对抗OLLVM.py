import struct
from keystone import Ks, KS_ARCH_ARM64, KS_MODE_LITTLE_ENDIAN

class CleanDeobfuscator:
    def __init__(self, filepath):
        self.filepath = filepath
        with open(filepath, 'rb') as f:
            self.data = bytearray(f.read())
        self.ks = Ks(KS_ARCH_ARM64, KS_MODE_LITTLE_ENDIAN)
        self._parse_segments()

    def _parse_segments(self):
        self.segments = []
        e_phoff = struct.unpack_from('<Q', self.data, 0x20)[0]
        e_phentsize = struct.unpack_from('<H', self.data, 0x36)[0]
        e_phnum = struct.unpack_from('<H', self.data, 0x38)[0]
        for i in range(e_phnum):
            off = e_phoff + i * e_phentsize
            p_type = struct.unpack_from('<I', self.data, off)[0]
            if p_type == 1:  # PT_LOAD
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

    def patch_asm(self, vaddr, asm_code):
        """支持注入多条汇编指令"""
        offset = self.vaddr_to_offset(vaddr)
        if offset is not None:
            encoding, _ = self.ks.asm(asm_code, vaddr)
            self.data[offset:offset + len(encoding)] = bytes(encoding)

    def save(self, output_path):
        with open(output_path, 'wb') as f:
            f.write(self.data)
        print(f"[*] 修复补丁应用成功: {output_path}")

def main():
    patcher = CleanDeobfuscator("libmetasec_ml.so")

    # =========================================================================
    # 修复核心策略：
    # 绝对不能大面积 NOP，必须在阶段 1 与阶段 3 的跳转缝隙中
    # 将真实的上下文结构指针重新赋给 X0，然后再跳转进入 0x2E20EC。
    # =========================================================================

    # 1. 函数入口初始化完整执行，在 0x2E061C 处直连阶段 1 (0x2E1AE8)
    patcher.patch_asm(0x2E061C, "b #0x2e1ae8")

    # 2. 修复 0x2E1B2C 的崩溃点 (fault addr 0x2)：
    # 利用 0x2E1B2C 处的空闲空间：
    # 从栈帧 [X19, #0x18] 或 X19 中恢复真正的 Context 指针到 X0，再跳向 0x2E20AC/0x2E20EC
    bridge_code_1 = """
        ldr x0, [x19, #0x20]
        b #0x2e20ac
    """
    patcher.patch_asm(0x2E1B28, bridge_code_1)

    # 3. 阶段 3 完成后 (0x2E214C) -> 阶段 4 (0x2E1E14)
    # 确保 X0 不为空
    bridge_code_2 = """
        ldr x0, [x19, #0x20]
        b #0x2e1e14
    """
    patcher.patch_asm(0x2E2148, bridge_code_2)

    # 4. 阶段 4 完成后 (0x2E1EA8) -> 正常平稳退出 (0x2E2AD4)
    patcher.patch_asm(0x2E1EA8, "b #0x2e2ad4")

    patcher.save("libmetasec_ml.clean.so")

if __name__ == '__main__':
    main()




