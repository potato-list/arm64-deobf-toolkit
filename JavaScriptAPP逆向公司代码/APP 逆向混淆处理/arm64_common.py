# -*- coding: utf-8 -*-
"""无第三方依赖的 ELF64 与 AArch64 公共基础操作。"""
import struct


PT_LOAD = 1
PT_DYNAMIC = 2
PF_X = 1
R_AARCH64_RELATIVE = 1027


class Elf64(object):
    """解析 ELF64 小端文件的 LOAD、代码 section 与 R_AARCH64_RELATIVE。

    segments/loads 默认为 (vaddr, offset, filesz, memsz, flags)。内部读取始终
    使用 segments，兼容需要旧式四元组 loads 的调用方。
    """

    def __init__(self, path, include_section_relocs=True):
        self.path = path
        with open(path, "rb") as f:
            self.data = f.read()
        if self.data[:4] != b"\x7fELF" or self.data[4] != 2 or self.data[5] != 1:
            raise ValueError("不是 ELF64 小端文件: %s" % path)
        self.loads = []
        self.segments = self.loads
        self.relocs = {}
        self.code_ranges = []
        self.dyn = None
        self.bss = None
        self.include_section_relocs = include_section_relocs
        self._parse()

    def _u(self, fmt, off):
        return struct.unpack_from(fmt, self.data, off)[0]

    def _parse(self):
        e_phoff = self._u("<Q", 0x20)
        e_phentsize = self._u("<H", 0x36)
        e_phnum = self._u("<H", 0x38)
        for i in range(e_phnum):
            base = e_phoff + i * e_phentsize
            p_type = self._u("<I", base)
            p_offset = self._u("<Q", base + 8)
            p_filesz = self._u("<Q", base + 32)
            if p_type == PT_DYNAMIC:
                self.dyn = (p_offset, p_filesz)
                continue
            if p_type != PT_LOAD:
                continue
            p_flags = self._u("<I", base + 4)
            p_vaddr = self._u("<Q", base + 16)
            p_memsz = self._u("<Q", base + 40)
            self.loads.append((p_vaddr, p_offset, p_filesz, p_memsz, p_flags))
            if p_memsz > p_filesz:
                self.bss = (p_vaddr + p_filesz, p_vaddr + p_memsz)
        self._parse_relocs()
        self._parse_sections()

    def _parse_sections(self):
        e_shoff = self._u("<Q", 0x28)
        e_shentsize = self._u("<H", 0x3A)
        e_shnum = self._u("<H", 0x3C)
        if not e_shoff or not e_shnum:
            return
        fsize = len(self.data)
        for i in range(e_shnum):
            base = e_shoff + i * e_shentsize
            if base + 64 > fsize:
                break
            sh_flags = self._u("<Q", base + 8)
            if sh_flags & ~0xFFFFFFFF:
                continue
            if not (sh_flags & 0x4):  # SHF_EXECINSTR
                continue
            sh_addr = self._u("<Q", base + 0x10)
            sh_size = self._u("<Q", base + 0x20)
            if not sh_addr or not sh_size:
                continue
            if sh_size > fsize or self.v2o(sh_addr) is None:
                continue
            self.code_ranges.append((sh_addr, sh_addr + sh_size))

    def _parse_relocs(self):
        if self.include_section_relocs:
            self._parse_relocs_section()
        self._parse_relocs_dynamic()

    def _reloc_add(self, tab_off, size, entsize):
        if not tab_off or not size:
            return
        entsize = entsize or 24
        for j in range(size // entsize):
            p = tab_off + j * entsize
            if p + 24 > len(self.data):
                break
            r_offset, r_info, r_addend = struct.unpack_from("<QQq", self.data, p)
            if (r_info & 0xFFFFFFFF) == R_AARCH64_RELATIVE:
                self.relocs[r_offset] = r_addend & 0xFFFFFFFFFFFFFFFF

    def _parse_relocs_section(self):
        e_shoff = self._u("<Q", 0x28)
        e_shentsize = self._u("<H", 0x3A)
        e_shnum = self._u("<H", 0x3C)
        if not e_shoff or not e_shnum:
            return
        for i in range(e_shnum):
            base = e_shoff + i * e_shentsize
            if base + 64 > len(self.data):
                break
            if self._u("<I", base + 4) != 4:  # SHT_RELA
                continue
            off = self._u("<Q", base + 0x18)
            size = self._u("<Q", base + 0x20)
            entsize = self._u("<Q", base + 0x38)
            if size > len(self.data) or (off or 0) > len(self.data):
                continue
            self._reloc_add(off, size, entsize)

    def _parse_relocs_dynamic(self):
        if not self.dyn:
            return
        off, fsz = self.dyn
        rela = relasz = 0
        relaent = 24
        p = off
        end = min(off + fsz, len(self.data))
        while p + 16 <= end:
            tag, val = struct.unpack_from("<qQ", self.data, p)
            if tag == 0:
                break
            if tag == 7:  # DT_RELA
                rela = val
            elif tag == 8:  # DT_RELASZ
                relasz = val
            elif tag == 9:  # DT_RELAENT
                relaent = val or 24
            p += 16
        if rela and relasz:
            tab_off = self.v2o(rela)
            if tab_off is not None:
                self._reloc_add(tab_off, relasz, relaent)

    def exec_segments(self):
        return [(va, off, fsz) for va, off, fsz, _msz, fl in self.segments if fl & PF_X]

    def code_ptr_health(self):
        total = bad = 0
        segments = self.exec_segments()
        for value in self.relocs.values():
            if not any(va <= value < va + fsz for va, _off, fsz in segments):
                continue
            total += 1
            if value % 4:
                bad += 1
        return total, bad

    def v2o(self, vaddr):
        for va, off, fsz, _msz, _flags in self.segments:
            if va <= vaddr < va + fsz:
                return off + vaddr - va
        return None

    def read(self, vaddr, size):
        off = self.v2o(vaddr)
        if off is None:
            return None
        return self.data[off:off + size]

    def u32(self, vaddr):
        off = self.v2o(vaddr)
        if off is None or off + 4 > len(self.data):
            return None
        return struct.unpack_from("<I", self.data, off)[0]

    def in_exec(self, addr):
        return any(va <= addr < va + fsz for va, _off, fsz in self.exec_segments())


# AArch64 位模式判定：这些操作不依赖 miasm 的指令覆盖范围。
def is_b(w):
    return (w & 0xFC000000) == 0x14000000


def is_bl(w):
    return (w & 0xFC000000) == 0x94000000


def is_bcond(w):
    return (w & 0xFF000010) == 0x54000000


def is_cbz(w):
    return (w & 0x7E000000) == 0x34000000


def is_tbz(w):
    return (w & 0x7E000000) == 0x36000000


def is_adr(w):
    return (w & 0x9F000000) == 0x10000000


def is_adrp(w):
    return (w & 0x9F000000) == 0x90000000


def is_ldr_literal(w):
    return (w & 0x3B000000) == 0x18000000


def is_br(w):
    return (w & 0xFFFFFC1F) == 0xD61F0000


def is_blr(w):
    return (w & 0xFFFFFC1F) == 0xD63F0000


def is_pac_br(w):
    return (w & 0xFFFFFC00) in (0xD71F0800, 0xD71F0C00)


def is_pac_blr(w):
    return (w & 0xFFFFFC00) in (0xD73F0800, 0xD73F0C00)


def is_indirect_br(w):
    return is_br(w) or is_pac_br(w)


def is_ret(w):
    return (w & 0xFFFFFC1F) == 0xD65F0000 or w in (0xD65F0BFF, 0xD65F0FFF)


def is_eret(w):
    return w in (0xD69F03E0, 0xD6BF03E0)


def is_trap(w):
    return (w & 0xFFE0001F) in (0xD4200000, 0xD4400000)


def sign_extend(value, bits):
    if value & (1 << (bits - 1)):
        value -= 1 << bits
    return value


def branch_target(w, pc):
    if is_b(w) or is_bl(w):
        return pc + sign_extend(w & 0x03FFFFFF, 26) * 4
    if is_bcond(w) or is_cbz(w) or is_ldr_literal(w):
        return pc + sign_extend((w >> 5) & 0x7FFFF, 19) * 4
    if is_tbz(w):
        return pc + sign_extend((w >> 5) & 0x3FFF, 14) * 4
    if is_adr(w) or is_adrp(w):
        imm = ((w >> 5) & 0x7FFFF) << 2 | ((w >> 29) & 0x3)
        imm = sign_extend(imm, 21)
        if is_adrp(w):
            return (pc & ~0xFFF) + (imm << 12)
        return pc + imm
    return None

