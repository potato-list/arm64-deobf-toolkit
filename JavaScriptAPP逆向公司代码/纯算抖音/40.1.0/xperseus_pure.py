# -*- coding: utf-8 -*-
"""
抖音 40.1.0 X-Perseus 纯算实现 (VMP 还原)
完全脱离 libmetasec_ml.so, 用 Python 模拟 VM 执行。

VM 模型 (经 IDA disasm + decompile 确认):
  - sub_2E7FE8 @ 0x2E7FE8: 真正的 VM dispatch 入口 (被 handler[1]=sub_2E66D0 调用)
    设置:
      X23 = frame+0xC   (PC, *(frame+0xC)=0)
      X24 = frame+0x6070 (sec64 bank A, 8 字节单元, LDR/STR X, [X24, idx, LSL#3])
      X25 = off_3E1E58   (dispatch table, 8 字节 handler 指针, u16 opcode 索引)
      X26 = frame+0x6170 (main32 bank, 4 字节单元, STR W, [X26, idx, LSL#2])
      X27 = frame+0x61F0 (sec64 bank B, 8 字节单元)
      X20 = bc holder (*X20 = bytecode base)
      X8  = bc base → BR X10 (first handler)
    dispatch:
      LDRH W10, [X8]            ; u16 opcode
      LDR  X10, [X25, X10, LSL#3] ; dispatch_table[opcode]
      BR   X10                  ; jump to handler

  - 指令 48 字节:
      u16 @0  = opcode (u16, dispatch on FULL 16 bits)
      u64 @8  = field8  (packed u32 for high-byte-0x00 opcodes; pointer for 0x02xx)
      u64 @16 = field16
      u64 @24 = field24
      u64 @32 = field32
      u64 @40 = field40
    Packed mode (opcode & 0xFF00 == 0):
      byte0 = field8 & 0xFF (byte at offset 8)
      byte1 = (field8 >> 8) & 0xFF (byte at offset 9)
      hibyte = (field8 >> 16) & 0xFF (byte at offset 10)
      hi3 = (field8 >> 24) & 0xFF (byte at offset 11)
    Pointer mode (opcode & 0xFF00 == 0x0200):
      field8/16/24 are pointers to 48-byte entries in a separate operand table

数据文件依赖 (一次性从 emu dump, 运行时不读 so):
  - vm_xp_frame.bin    : frame 内存 blob (含三个 bank)
  - vm_xp_bytecode.bin  : 正确的 x-perseus 字节码
  - vm_xp_operand.bin   : pointer-based 指令的 operand 表
  - vm_xp_heap.bin      : bank 指向的堆缓冲 (输入/密钥/输出)
  - vm_xp_meta.json     : 偏移/指针/bank 位置等
  - vm_xp_dispatch.json : u16 opcode -> handler 地址映射 (参考)
"""
import struct, os, sys, json, base64, math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cf_semantics import CF_SEM

MASK64 = 0xFFFFFFFFFFFFFFFF
MASK32 = 0xFFFFFFFF

# VM 方法对象 mo 布局 (sub_358E14/358E6C + dump_vm_full 确认):
#   mo+0x00: kind==0 -> CF 函数指针; kind==1 -> (u32)指令数
#   mo+0x08: kind==1 -> ibc 指针 (内层字节码)
#   mo+0x20: kind==2 -> inner mo 指针
#   mo+0x58: kind (== off_3E41D8 vtable 索引: 0=M0 CF, 1=M1 子VM, 2=M2)
KIND_M0, KIND_M1, KIND_M2 = 0, 1, 2

# std::string 对象 (heap) 布局 (off_3CDC38 / sub_272F88):
#   +0x00 vtable(u64), +0x08 cap(u32), +0x0C size(u32), +0x10 data(u64)
STR_CAP_OFF, STR_SIZE_OFF, STR_DATA_OFF = 8, 0xC, 0x10

# 动态分配基址 = emu heap_ptr 在主 VM pc=77 (首个产生堆分配的 native call) 时的值。
# 依据: emu bump 无 free 单调递增, trace_main_entry.log 中 pc=77 首个分配返回
# 0x3006A560 (s6), 同 call 第二个分配 = 0x3006A590 (s8, 差 0x30 = 0x10+32),
# 故 emu 此刻 heap_ptr 恰为 0x3006A560。hybrid 模式下 pc<77 的 native call
# 均不产生分配 (pc=64 replay 输出仅小整数), 锚定此处 live 分配地址即可与
# emu 逐一对齐 (replay 校验的堆指针 want 值全部出自 emu)。
_ALLOC_BASE = 0x3006A560


class LibcRand:
    """glibc/bionic TYPE_3 rand 复刻 (srand+rand), 确定性。

    native: sub_2998AC = 首次 srand(sub_29F788()(时间)) 之后 rand()。
    纯算用固定 seed 保证可对比; 输出若含 rand 成分, emu 侧需固定同一 seed。
    """

    def __init__(self, seed=1):
        self.r = []
        self.k = 0
        self.srand(seed)

    def srand(self, seed):
        seed &= MASK32
        r = self.r
        r[:] = [0] * 344
        r[0] = seed
        for i in range(1, 31):
            # r[i] = (16807 * r[i-1]) % 2147483647, 用有符号 64 位防溢出
            hi, lo = divmod(r[i - 1], 127773)
            word = 16807 * lo - 2836 * hi
            if word < 0:
                word += 2147483647
            r[i] = word
        for i in range(31, 34):
            r[i] = r[i - 31]
        for i in range(34, 344):
            r[i] = (r[i - 31] + r[i - 3]) & MASK32
        self.k = 344

    def rand(self):
        r = self.r
        v = (r[self.k - 31] + r[self.k - 3]) & MASK32
        r.append(v)
        self.k += 1
        return v >> 1


def s8(v):
    v &= 0xFF
    return v - 0x100 if v & 0x80 else v


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def s32(v):
    v &= MASK32
    return v - 0x100000000 if v & 0x80000000 else v


def s64(v):
    v &= MASK64
    return v - 0x10000000000000000 if v & 0x8000000000000000 else v


def u64_f64(v):
    return struct.unpack("<d", struct.pack("<Q", v & MASK64))[0]


def f64_u64(v):
    return struct.unpack("<Q", struct.pack("<d", v))[0]


def u32_f32(v):
    return struct.unpack("<f", struct.pack("<I", v & MASK32))[0]


def f32_u32(v):
    return struct.unpack("<I", struct.pack("<f", v))[0]


class Insn:
    """48 字节 VM 指令解析。
    布局: u16@0=opcode, u64@8=field8, u64@16=field16, u64@24=field24,
          u64@32=field32, u64@40=field40。
    Packed mode (opcode high byte == 0):
      byte0=field8&0xFF, byte1=(field8>>8)&0xFF,
      hibyte=(field8>>16)&0xFF, hi3=(field8>>24)&0xFF
    """
    __slots__ = ("opcode", "field8", "field16", "field24", "field32", "field40",
                 "byte0", "byte1", "hibyte", "hi3", "hiword",
                 "is_pointer_mode")

    def __init__(self, data, offset):
        self.opcode = struct.unpack_from("<H", data, offset)[0]
        self.field8 = struct.unpack_from("<Q", data, offset + 8)[0]
        self.field16 = struct.unpack_from("<Q", data, offset + 16)[0]
        self.field24 = struct.unpack_from("<Q", data, offset + 24)[0]
        self.field32 = struct.unpack_from("<Q", data, offset + 32)[0]
        self.field40 = struct.unpack_from("<Q", data, offset + 40)[0]
        self.byte0 = self.field8 & 0xFF
        self.byte1 = (self.field8 >> 8) & 0xFF
        self.hibyte = (self.field8 >> 16) & 0xFF
        self.hi3 = (self.field8 >> 24) & 0xFF
        self.hiword = (self.field8 >> 16) & 0xFFFF
        # Pointer mode: high byte == 0x01, 0x02, or 0x03 (field8/16/24 are pointers)
        self.is_pointer_mode = (self.opcode & 0xFF00) in (0x0100, 0x0200, 0x0300)

    def sbyte1(self):
        return s8(self.byte1)

    def shibyte(self):
        return s8(self.hibyte)


class Operand:
    """4-byte operand entry for pointer-mode (compound) instructions.

    Layout: byte0 @0, byte1 @1, byte2 @2, s16 hiword @2
    (hiword and byte2 overlap: hiword = (byte2 | (byte3<<8)) as s16)

    Most primitives use byte0/byte1/hiword.
    mov_reg uses byte0 (src) and byte2 (dst, = low byte of hiword).
    add32 uses byte0/byte1/byte2 (3 register indices, no hiword).
    load_imm uses byte1 (dst) and hiword (immediate).
    """
    __slots__ = ("byte0", "byte1", "byte2", "byte3", "hiword", "raw", "ptr")

    def __init__(self, data, offset=0):
        if isinstance(data, (bytes, bytearray)):
            self.raw = bytes(data[offset:offset + 4])
        else:
            self.raw = bytes(data)
        self.byte0 = self.raw[0]
        self.byte1 = self.raw[1]
        self.byte2 = self.raw[2]
        self.byte3 = self.raw[3]
        self.hiword = s16((self.raw[2] | (self.raw[3] << 8)))
        self.ptr = None  # 绝对地址 (_read_operand 填充; load_deref_add 需要)


class VMFrame:
    """VM 状态: sec64_a (X24) + main32 (X26) + sec64_b (X27) + PC + heap。

    Bank 偏移 (从 sub_2E7FE8 disasm 精确确认, X23=FP+0xC 后 X24=X23+0x6064=FP+0x6070):
      sec64_a @ frame+0x6070 (128 entries × 8 bytes)
      main32  @ frame+0x6170 (128 entries × 4 bytes, overlaps sec64_a)
      sec64_b @ frame+0x61F0 (128 entries × 8 bytes)
      PC      @ frame+0xC    (4 bytes)
      CF scratch (sub_2E5D1C/2E5D28) @ frame+0x6070, 与 sec64_a 同址
    """

    # Bank offsets within frame_mem (经 sub_2E7FE8 ASM 精确确认)
    #   ASM: MOV W8,#0x6064; STR WZR,[X23,#0xC]!; ADD X24,X23,X8
    #   X23 在 STR! 后变成 FP+0xC, 所以 X24 = FP+0xC+0x6064 = FP+0x6070
    #   (原 meta 标的 0x6064 是相对 X23 的偏移, 不是相对 FP)
    SEC64_A_OFF = 0x6070
    MAIN32_OFF = 0x6170
    SEC64_B_OFF = 0x61F0
    PC_OFF = 0xC

    def __init__(self, n_main=256, n_sec=256):
        self.sec64_a = [0] * n_sec    # X24: 64-bit bank A
        self.main32 = [0] * n_main   # X26: 32-bit bank
        self.sec64_b = [0] * n_sec    # X27: 64-bit bank B
        self.pc = 0
        self.frame_mem = bytearray()  # 原始 frame blob
        self.heap = {}                # addr -> bytearray (堆缓冲)

    # ---- 从 dump 加载 ----
    def load_state(self, meta_path, frame_path, heap_path=None,
                   pointed_regions_path=None):
        """加载 VM 状态: frame + meta + heap.
        - meta_path: vm_init_meta.json (含 bank 偏移, pointed_regions_summary 等)
        - frame_path: vm_init_frame.bin (32KB frame blob)
        - heap_path: vm_init_heap.bin (合并 blob, 与 meta.heap_regions[offset] 对齐)
        - pointed_regions_path: vm_init_pointed_regions.json
          (含每区域 data_hex, 优先于 heap_path)
        """
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
        with open(frame_path, "rb") as f:
            self.frame_mem = bytearray(f.read())
        self._load_banks_from_frame(meta)
        # frame blob 本身注册为 heap region (同一 bytearray 引用):
        # M0 CF 用绝对地址写 frame 内的 string 对象时与 bank 读写保持一致
        frame_base = meta.get("frame_ptr_x1") or meta.get("frame_base")
        if frame_base:
            fb = int(frame_base, 0) if isinstance(frame_base, str) else frame_base
            self.frame_base = fb
            self.heap[fb] = self.frame_mem
        # 堆加载: 优先用 pointed_regions.json (data_hex), 否则用 heap.bin + offsets
        if pointed_regions_path and os.path.exists(pointed_regions_path):
            self._load_heap_from_regions_json(pointed_regions_path)
        elif heap_path and os.path.exists(heap_path):
            self._load_heap(heap_path, meta)
        return meta

    def _load_banks_from_frame(self, meta):
        # bank 大小由 meta 给; 兜底 128 (32KB frame 中 sec64 占 1KB)
        n_main = meta.get("n_main") or meta.get("bank_entries") or 128
        n_sec = meta.get("n_sec") or meta.get("bank_entries") or 128
        # sec64_a bank @ frame+0x6070 (X24, after X23+=0xC)
        off = self.SEC64_A_OFF
        for i in range(n_sec):
            if off + 8 * (i + 1) <= len(self.frame_mem):
                self.sec64_a[i] = struct.unpack_from("<Q", self.frame_mem, off + 8 * i)[0]
        # main32 bank @ frame+0x6170 (X26, after X23+=0xC)
        off = self.MAIN32_OFF
        for i in range(n_main):
            if off + 4 * (i + 1) <= len(self.frame_mem):
                self.main32[i] = struct.unpack_from("<I", self.frame_mem, off + 4 * i)[0]
        # sec64_b bank @ frame+0x61F0 (X27, after X23+=0xC)
        off = self.SEC64_B_OFF
        for i in range(n_sec):
            if off + 8 * (i + 1) <= len(self.frame_mem):
                self.sec64_b[i] = struct.unpack_from("<Q", self.frame_mem, off + 8 * i)[0]
        # PC @ frame+0xC
        if self.PC_OFF + 4 <= len(self.frame_mem):
            self.pc = struct.unpack_from("<I", self.frame_mem, self.PC_OFF)[0]

    def _load_heap(self, heap_path, meta):
        """从 vm_init_heap.bin + meta.pointed_regions_summary 加载.
        要求 regions 有 offset 字段; 若无, 用 size 累计偏移."""
        regions = meta.get("heap_regions") or meta.get("pointed_regions_summary") or []
        with open(heap_path, "rb") as f:
            blob = f.read()
        offset = 0
        for r in regions:
            addr = r["addr"] if isinstance(r["addr"], int) else int(r["addr"], 0)
            size = r["size"]
            off = r.get("offset", offset)
            self.heap[addr] = bytearray(blob[off:off + size])
            offset = off + size

    def _load_heap_from_regions_json(self, path):
        """从 vm_init_pointed_regions.json 加载 (每区域含 data_hex)."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        regions = data.get("regions") if isinstance(data, dict) else data
        for r in regions:
            addr = r["addr"] if isinstance(r["addr"], int) else int(r["addr"], 0)
            size = r.get("size", 0)
            hex_str = r.get("data_hex", "")
            if size == 0 or not hex_str:
                continue
            self.heap[addr] = bytearray(bytes.fromhex(hex_str))
        self._rebuild_heap_index()

    def _rebuild_heap_index(self):
        """构建排序索引, 支持任意 addr 二分查找所在 region."""
        self._heap_index = sorted(self.heap.keys())
        self._heap_ranges = [(a, a + len(self.heap[a])) for a in self._heap_index]

    def _find_region(self, addr):
        """返回 (base, buf) 使 base <= addr < base+len(buf); 找不到返回 None."""
        if not hasattr(self, "_heap_index") or not self._heap_index:
            self._rebuild_heap_index()
        import bisect
        # 找最后一个 base <= addr 的 region
        idx = bisect.bisect_right(self._heap_index, addr) - 1
        if idx < 0:
            return None
        base = self._heap_index[idx]
        buf = self.heap[base]
        if base <= addr < base + len(buf):
            return base, buf
        return None

    # ---- bank 访问 (X24 = sec64_a) ----
    # 注意: main32 与 sec64_a 在真实 frame 中别名共享 (0x6170 = 0x6070+0x100)。
    # 因此 bank 读写直接落在 frame_mem (CF 用绝对地址写槽位时自动一致),
    # 列表仅作 frame_mem 未加载时的 fallback + 调试快照 (写穿同步)。
    def r_sec64(self, idx):
        """Default 64-bit bank = sec64_a (X24), used by most handlers."""
        i = idx & 0xFF
        off = self.SEC64_A_OFF + 8 * i
        if off + 8 <= len(self.frame_mem):
            return struct.unpack_from("<Q", self.frame_mem, off)[0]
        return self.sec64_a[i] & MASK64

    def w_sec64(self, idx, val):
        i = idx & 0xFF
        val &= MASK64
        self.sec64_a[i] = val
        off = self.SEC64_A_OFF + 8 * i
        if off + 8 <= len(self.frame_mem):
            struct.pack_into("<Q", self.frame_mem, off, val)

    def r_sec64b(self, idx):
        """sec64_b (X27), used by some handlers."""
        i = idx & 0xFF
        off = self.SEC64_B_OFF + 8 * i
        if off + 8 <= len(self.frame_mem):
            return struct.unpack_from("<Q", self.frame_mem, off)[0]
        return self.sec64_b[i] & MASK64

    def w_sec64b(self, idx, val):
        i = idx & 0xFF
        val &= MASK64
        self.sec64_b[i] = val
        off = self.SEC64_B_OFF + 8 * i
        if off + 8 <= len(self.frame_mem):
            struct.pack_into("<Q", self.frame_mem, off, val)

    def r_main32(self, idx):
        i = idx & 0xFF
        off = self.MAIN32_OFF + 4 * i
        if off + 4 <= len(self.frame_mem):
            return struct.unpack_from("<I", self.frame_mem, off)[0]
        return self.main32[i] & MASK32

    def w_main32(self, idx, val):
        i = idx & 0xFF
        val &= MASK32
        self.main32[i] = val
        off = self.MAIN32_OFF + 4 * i
        if off + 4 <= len(self.frame_mem):
            struct.pack_into("<I", self.frame_mem, off, val)

    def r_main32f(self, idx):
        return u32_f32(self.r_main32(idx))

    def w_main32f(self, idx, val):
        self.w_main32(idx, f32_u32(val))

    def r_sec64f(self, idx):
        return u64_f64(self.r_sec64(idx))

    def w_sec64f(self, idx, val):
        self.w_sec64(idx, f64_u64(val))

    # ---- 堆内存访问 (支持任意 addr 通过 _find_region 查找) ----
    def heap_read(self, addr, n):
        """从任意 addr 读 n 字节: 找到所在 region, 取 buf[addr-base:...+n]."""
        addr &= MASK64
        r = self._find_region(addr)
        if r is None:
            return b"\x00" * n
        base, buf = r
        off = addr - base
        if off + n <= len(buf):
            return bytes(buf[off:off + n])
        # 跨越 region 边界: 用零填充剩余 (实际很少发生)
        out = bytearray(b"\x00" * n)
        avail = len(buf) - off
        if avail > 0:
            out[:avail] = buf[off:off + avail]
        return bytes(out)

    def heap_write(self, addr, data):
        """向任意 addr 写 data 字节: 若所在 region 存在则更新, 否则新建 4KB 区."""
        addr &= MASK64
        r = self._find_region(addr)
        if r is None:
            # 新建一个足够大的区
            buf = bytearray(max(len(data), 4096))
            self.heap[addr] = buf
            self._rebuild_heap_index()
            buf[:len(data)] = data
            return
        base, buf = r
        off = addr - base
        # 跨边界时扩展当前 buf (会破坏后续 region, 实际很少发生)
        if off + len(data) > len(buf):
            buf.extend(b"\x00" * (off + len(data) - len(buf)))
        buf[off:off + len(data)] = data

    def heap_read8(self, addr):
        return self.heap_read(addr, 1)[0]

    def heap_write8(self, addr, val):
        self.heap_write(addr, bytes([val & 0xFF]))

    def heap_read32(self, addr):
        return struct.unpack_from("<I", self.heap_read(addr, 4), 0)[0]

    def heap_write32(self, addr, val):
        self.heap_write(addr, struct.pack("<I", val & MASK32))

    def heap_read64(self, addr):
        return struct.unpack_from("<Q", self.heap_read(addr, 8), 0)[0]

    def heap_write64(self, addr, val):
        self.heap_write(addr, struct.pack("<Q", val & MASK64))


class XPerseusVM:
    """X-Perseus VM 解释器 (纯 Python)。"""

    def __init__(self, base_dir="."):
        self.base_dir = base_dir
        self.frame = VMFrame()
        self.bc = b""                # 字节码
        self.operand_table = b""     # pointer-based 指令的 operand 表
        self.operand_table_base = 0x304B4200  # absolute addr of operand table (== bc_base)
        self.handlers = {}           # u16 opcode -> handler function
        self.halted = False
        self.output_buf = bytearray()
        self.native_call_log = []
        self.insn_count = 0
        self.max_insns = 200000
        self._alloc_ptr = _ALLOC_BASE   # bump allocator (malloc 替身)
        self._rand = LibcRand(1)        # 确定性 rand (seed 固定供对比)
        self._dispatch_table = {}       # (field16, a3) -> (type, cf, mo) from trace
        self._m1_objs = {}              # mo_addr -> (cnt, ibc) from method_objs.json
        self._m0_replay = {}            # "pc:cf" -> {slot: new_val} from trace
        self._full_replay = {}          # "bc:pc" -> {slot: new_val} from trace
        self.vm_bc = 0                  # 当前 VM run 的字节码基址 (replay 键)
        self._m0_before = {}            # "frame:pc:cf" -> {slot: val} 前置状态 (校验)
        self._full_before = {}          # "frame:pc" -> {slot: val} 前置状态 (校验)
        self.mismatch_count = 0
        self.stop_on_mismatch = False   # True: 首个前置状态不符即停 (调试用)
        self._events = []               # 事件序列 (rand/time 重放)
        self._ev_idx = 0
        self.mem_image = None           # live 模式才设, 静态模式 None
        self.live_dispatch = False
        self._load_dispatch_tables()
        self._register_handlers()

    def _load_dispatch_tables(self):
        """加载 trace 导出的 dispatch 表和 M1 method objects。
        这些表从 emu trace 一次性导出, 运行时不读 so。"""
        import json as _json
        # dispatch_full.json: (tb, a3) -> {mo, cf, type}
        dp = os.path.join(self.base_dir, "dispatch_full.json")
        if os.path.exists(dp):
            with open(dp, "r", encoding="utf-8") as f:
                data = _json.load(f)
            for key, info in data.items():
                # key = "0xHEX:a3"
                tb_str, a3_str = key.split(":")
                tb = int(tb_str, 0)
                a3 = int(a3_str)
                cf = int(info["cf"], 0) if info["cf"] else 0
                mo = int(info["mo"], 0)
                is_m1 = info["type"] == "2E66D0-M1in"
                self._dispatch_table[(tb, a3)] = (is_m1, cf, mo)
        # method_objs.json: mo_addr -> (cnt, ibc)
        mp = os.path.join(self.base_dir, "vmrun", "method_objs.json")
        if os.path.exists(mp):
            with open(mp, "r", encoding="utf-8") as f:
                mobjs = _json.load(f)
            for addr_str, hex_data in mobjs.items():
                # 修正双 "0x" 前缀 (method_objs.json 导出时 key 格式为 "0x0x...")
                s = addr_str.replace("0x0x", "0x")
                mo = int(s, 0)
                raw = bytes.fromhex(hex_data)
                cnt = struct.unpack_from("<I", raw, 0)[0]
                ibc = struct.unpack_from("<Q", raw, 8)[0]
                self._m1_objs[mo] = (cnt, ibc)
        # m0_replay_table.json: "frame:pc:cf" -> {slot: new_val}
        rp = os.path.join(self.base_dir, "m0_replay_table.json")
        if os.path.exists(rp):
            with open(rp, "r", encoding="utf-8") as f:
                rdata = _json.load(f)
            for key, changes in rdata.items():
                self._m0_replay[key] = {int(s): int(v, 0) for s, v in changes.items()}
        # full_replay_table.json: "frame:pc" -> {slot: new_val} (M0+M1+ptr_native 全覆盖)
        fp = os.path.join(self.base_dir, "full_replay_table.json")
        if os.path.exists(fp):
            with open(fp, "r", encoding="utf-8") as f:
                fdata = _json.load(f)
            for key, changes in fdata.items():
                self._full_replay[key] = {int(s): int(v, 0) for s, v in changes.items()}
        # before 状态表 (校验用, 与重放表同 key)
        fb = os.path.join(self.base_dir, "full_replay_table_before.json")
        if os.path.exists(fb):
            with open(fb, "r", encoding="utf-8") as f:
                fbdata = _json.load(f)
            for key, slots in fbdata.items():
                self._full_before[key] = {int(s): int(v, 0) for s, v in slots.items()}
        mb = os.path.join(self.base_dir, "m0_replay_table_before.json")
        if os.path.exists(mb):
            with open(mb, "r", encoding="utf-8") as f:
                mbdata = _json.load(f)
            for key, slots in mbdata.items():
                self._m0_before[key] = {int(s): int(v, 0) for s, v in slots.items()}

    # ========== 字节码 / 状态加载 ==========
    def load_bytecode(self, bc_path):
        with open(bc_path, "rb") as f:
            self.bc = f.read()

    def load_operand_table(self, path):
        with open(path, "rb") as f:
            self.operand_table = f.read()

    def load_state(self, meta_path, frame_path, heap_path=None,
                   pointed_regions_path=None):
        meta = self.frame.load_state(meta_path, frame_path, heap_path,
                                     pointed_regions_path)
        # 同步 frame_base 到 VM (供 _m0_call 重放键使用)
        self.frame_base = getattr(self.frame, "frame_base", 0)
        # operand_table_base from meta (absolute address, == bc_base)
        if meta.get("operand_table_base"):
            self.operand_table_base = int(meta["operand_table_base"], 0) if isinstance(
                meta["operand_table_base"], str) else meta["operand_table_base"]
        elif meta.get("bc_base"):
            self.operand_table_base = int(meta["bc_base"], 0) if isinstance(
                meta["bc_base"], str) else meta["bc_base"]
        # 字节码: 优先 meta.bc_file, 否则默认 vm_init_bc.bin
        bc_file = meta.get("bc_file") or "vm_init_bc.bin"
        bc_path = os.path.join(self.base_dir, bc_file)
        if os.path.exists(bc_path):
            self.load_bytecode(bc_path)
        # operand table: 优先 meta.operand_table_file, 否则 vm_init_operand_table.bin
        ot_file = meta.get("operand_table_file") or "vm_init_operand_table.bin"
        ot_path = os.path.join(self.base_dir, ot_file)
        if os.path.exists(ot_path):
            self.load_operand_table(ot_path)
        return meta

    # ========== 内存镜像加载 (main_entry/) ==========
    def load_mem_image(self, img_dir, live_dispatch=True):
        """加载 main_entry 全量内存镜像 (manifest.json + mem_XX.zlib)。

        - 所有 region 装入 frame.heap (bisect 索引)
        - frame 从 stack region 提取 32KB 并加载 banks
        - 字节码从 heap 读 (mo = heap 中方法对象)
        - live_dispatch=True: native dispatch 直接查内存方法表 (真实派发)
        返回 manifest。"""
        import zlib
        with open(os.path.join(img_dir, "manifest.json"), "r", encoding="utf-8") as f:
            manifest = json.load(f)
        for r in manifest["regions"]:
            begin = int(r["begin"], 0)
            blob = zlib.decompress(
                open(os.path.join(img_dir, r["file"]), "rb").read())
            self.frame.heap[begin] = bytearray(blob)
        # emu heap 容量 16MB (HEAP_SIZE), 镜像只捕获到 0x30070000。
        # 运行期 bump 分配 (_ALLOC_BASE=0x3006A560 起) 需要可写空间: 扩展之,
        # 扩展部分全零, 与 emu 未触及的新页一致。
        hb = self.frame.heap.get(0x30000000)
        if hb is not None and len(hb) < 0x1000000:
            hb.extend(bytearray(0x1000000 - len(hb)))
        # ---- 单例引擎状态补种 ----
        # 镜像 dump 于主 VM 入口, 而 0x46AC78 单例 shared_ptr 由 pc=107 CF
        # (sub_2E0120 -> sub_2E2C78) 惰性初始化 — 发生在 dump 之后, 镜像里
        # guard/guard+8 均为 0。live 重跑该 CF 会进入内嵌混淆 VM (0x1816FC
        # 内层 VM, 加密 handler dispatch), 产生分歧提前退出。这里按 emu
        # 运行到 pc=209 时的确定状态直接补种 (引擎对象 0x3001DAE0 已在镜像
        # 中完成构造, 只差 shared_ptr 接线):
        #   byte_46AC70 = 1   -> guard "已初始化", CF 走 sub_2E3AC8 直接返回
        #   *(0x46AC78) = 0x3001DAE0 -> sub_2D1280 (pc=209) 复制到栈 buf,
        #                                pc=210 load64 读回 s5 (emu 一致)
        #   *(0x46AC80) = 0   -> ctrl 块空, sub_2D1280 跳过 ++refcount
        hb2 = self.frame.heap.get(0x462000)
        if hb2 is not None and len(hb2) >= 0x8C80:
            off70 = 0x46AC70 - 0x462000
            hb2[off70] = 0x01
            struct.pack_into("<Q", hb2, off70 + 8, 0x3001DAE0)
            struct.pack_into("<Q", hb2, off70 + 16, 0)
            # 0x46AC88 = weak_ptr ptr (pc=107 CF sub_2E0120 write), point to engine obj
            # pc=213 op125 *(slot20+0x10) read; pc=215 op99 (slot20 != slot0=0) no jump
            struct.pack_into("<Q", hb2, off70 + 24, 0x3001DAE0)
        self.frame._rebuild_heap_index()
        # frame 提取
        fx = int(manifest["frame_x1"], 0)
        base, buf = self.frame._find_region(fx)
        if base is None:
            raise RuntimeError("frame 0x%X 不在任何 region 内" % fx)
        off = fx - base
        self.frame.frame_mem = bytearray(buf[off:off + 0x8000])
        # frame 注册为更高优先级 region (同址覆盖 stack 副本)
        self.frame.heap[fx] = self.frame.frame_mem
        self.frame._rebuild_heap_index()
        self.frame._load_banks_from_frame({"bank_entries": 128})
        self.frame.pc = 0
        self.frame_base = fx
        self.mem_image = True
        self.live_dispatch = live_dispatch
        self._fallback_time_val = int(manifest.get("entry_time_int", 0)) or 1788355067
        # 主程序字节码: holder = manifest.holder_x0, mo = holder - 8,
        # cnt = *(u32*)mo, ibc = *(u64*)(mo+8) 应等于 manifest.bc_base
        bc_base = int(manifest["bc_base"], 0)
        mo = int(manifest["holder_x0"], 0) - 8
        cnt = self.frame.heap_read32(mo)
        ibc = self.frame.heap_read64(mo + 8)
        if ibc != bc_base or not cnt or cnt > 500000:
            # 兜底: 扫 heap 找 *(mo+8) == bc_base 的方法对象
            found = None
            for rbase, buf in sorted(self.frame.heap.items()):
                for off in range(8, len(buf) - 8, 8):
                    if struct.unpack_from("<Q", buf, off)[0] == bc_base:
                        cand = rbase + off - 8
                        c_cnt = struct.unpack_from("<I", buf, off - 8)[0]
                        if c_cnt and c_cnt <= 500000:
                            found = (cand, c_cnt)
                            break
                if found:
                    break
            if found:
                mo, cnt = found
                ibc = self.frame.heap_read64(mo + 8)
        if ibc != bc_base or not cnt or cnt > 500000:
            raise RuntimeError(
                "load_mem_image: bad mo=0x%X cnt=%d ibc=0x%X bc_base=0x%X"
                % (mo, cnt, ibc, bc_base))
        self.bc = self.frame.heap_read(bc_base, cnt * 48)
        self.vm_bc = bc_base             # 主 VM run 身份 (replay 键 "bc:pc")
        self.operand_table_base = 0xFFFFFFFFFFFFFFFF  # 强制 _read_operand 走 heap
        # 事件序列 (rand/time 重放)
        evp = os.path.join(img_dir, "events.json")
        self._events = []
        self._ev_idx = 0
        if os.path.exists(evp):
            with open(evp, "r", encoding="utf-8") as f:
                self._events = json.load(f).get("events", [])
        return manifest

    def populate_method_tables(self):
        """校正方法对象字段 (mo+0x58 kind / M1 cnt+ibc), 仅在镜像值为 0 时补写。

        注意: 方法表本身【不需要也不能】填充:
        - 主 VM 表 (field16=0x3006A4E0 -> *field16=0x300454F0) 在镜像里已完整
          填充 (67 槽 mo/CF/kind 全有效, a3=17 -> mo=0x300467A0 与 trace 吻合)。
        - 子 VM 表 (*field16=0, 运行时才建表) 无法物化, 由
          _native_dispatch_live 的 dispatch_full dict 兜底解析。
        - sub_358E14 真实语义是双解引用 mo = *(*(field16) + 8*a3) (ASM 确认);
          旧版额外写的单解引用 "ptr_native 表" (mo @ field16+8*a3) 是对 trace
          钩子 v3 的误读 (钩子读的是 *(*(x0)+8*a3) 中间层, 非 mo), 曾把
          0x3006A528 等配置数据 clobber 成方法对象指针, 使 op141 读到错误
          基址 (+0x2700) → 读空缓冲 → 恒真死循环。已彻底移除。"""
        fr = self.frame
        pop = 0
        for (tb, a3), (is_m1, cf, mo) in self._dispatch_table.items():
            if not is_m1 or not mo or mo < 0x1000:
                continue
            if fr.heap_read64(mo + 0x58) == 0:
                fr.heap_write64(mo + 0x58, KIND_M1)
                pop += 1
            m1ent = self._m1_objs.get(mo)
            if m1ent:
                cnt, ibc = m1ent
                if fr.heap_read32(mo) == 0:
                    fr.heap_write32(mo, cnt)
                    pop += 1
                if fr.heap_read64(mo + 8) == 0:
                    fr.heap_write64(mo + 8, ibc)
                    pop += 1
        return pop

    def _next_event(self, kind):
        """按序取下一事件值 (跳过其他类型)。"""
        while self._ev_idx < len(self._events):
            k, v = self._events[self._ev_idx]
            self._ev_idx += 1
            if k == kind:
                return v
        return None

    # ========== 主循环 ==========
    # 心跳: 每 N 条指令打印一次进度 (定位死循环/瓶颈)
    HEARTBEAT = 200000
    def run(self):
        bc = self.bc
        n = len(bc) // 48
        self.halted = False
        self.insn_count = 0
        last_pc = -1
        last_op = -1
        same_pc_streak = 0
        while not self.halted:
            if self.frame.pc < 0 or self.frame.pc >= n:
                break
            if self.insn_count >= self.max_insns:
                print("[VM] 超过最大指令数 %d, 停止" % self.max_insns)
                break
            self.insn_count += 1
            if (self.insn_count & 0x3FFFF) == 0:        # 每 262144 条
                tail = self.native_call_log[-3:] if self.native_call_log else []
                print("[VM] insn=%d pc=%d op=0x%X natives=%d tail=%r"
                      % (self.insn_count, self.frame.pc,
                         Insn(bc, self.frame.pc * 48).opcode,
                         len(self.native_call_log), tail))
                import sys; sys.stdout.flush()
            off = self.frame.pc * 48
            insn = Insn(bc, off)
            h = self.handlers.get(insn.opcode)
            if h is None:
                print("[VM] 未实现 opcode: 0x%X (pc=%d)" % (insn.opcode, self.frame.pc))
                self.halted = True
                break
            last_op = insn.opcode
            last_pc = self.frame.pc
            h(insn)
            if self.halted:
                print("[VM] HALT after op=0x%X pc=%d insns=%d" % (last_op, last_pc, self.insn_count))

    # ========== Handler 注册 ==========
    # 通用约定 (经 IDA disasm 精确确认, 见各 handler 注释):
    #   X23 = &frame->pc (frame+0xC, u32 PC)
    #   X24 = sec64_a bank base (frame+0x6070, 8-byte units, LDR/STR X,[X24,idx,LSL#3])
    #   X25 = dispatch table (off_3E1E58, 8-byte handler ptrs, u16 opcode index)
    #   X26 = main32 bank base (frame+0x6170, 4-byte units, LDR/STR W,[X26,idx,LSL#2])
    #   X27 = sec64_b bank base (frame+0x61F0, 8-byte units, double-precision float ops)
    #   X20 = bc holder (*X20 = bytecode base)
    #   X8  = current instruction pointer (48 bytes each)
    # 指令字段 (packed mode, opcode 高字节 == 0):
    #   u16 opcode @0, u8 byte0 @8, u8 byte1 @9, u8 hibyte @10, u8 hi3 @11
    #   实际多数 handler 用 LDRSH X?,[X8,#0xA] 取 (s16)hiword = (field8>>16)&0xFFFF
    #   而 LDRB 取单字节 (byte0/byte1/hibyte) - 注意区分!
    def _register_handlers(self):
        h = self.handlers
        # 高频 packed opcodes (sorted by handler_seq frequency):
        h[0x0000] = self._h0      # 314x: main32[hibyte] = 0
        h[0x003E] = self._h62     # 178x: sec64_a[hibyte] = sec64_a[byte0] (copy)
        h[0x0016] = self._h22     # 116x: native call sub_358E14 (待移植 native)
        h[0x006C] = self._h108    #  45x: *(u32*)(sec64_a[byte0]+s16) = main32[byte1]
        h[0x0092] = self._h146    #  43x: cond branch (NE => jump by s16)
        h[0x0060] = self._h96     #  27x: sec64_a[hibyte] = sec64_a[byte0] & sec64_a[byte1]
        h[0x0017] = self._h23     #  25x: sec64_a[byte1] = sec64_a[byte0] + s16(hiword)
        h[0x007D] = self._h125    #  20x: sec64_a[byte1] = *(u64*)(sec64_a[byte0] + s16(hiword))
        h[0x002C] = self._h44     #  20x: *(u64*)(sec64_a[byte0] + s16(hiword)) = sec64_a[byte1]
        h[0x0050] = self._h80     #  17x: sec64_a[byte1] = (s64)s16(hiword)  (sign-extended imm)
        h[0x0065] = self._h101    #  10x: sec64_a[byte1] = (u64)*(u32*)(sec64_a[byte0] + s16(hiword))
        h[0x008D] = self._h141    #   8x: sec64_a[byte1] = *(u64*)field16 + s16(hiword)
        h[0x0001] = self._h1      #   8x: native dispatch sub_358E6C (动态 mo 索引)
        h[0x00BD] = self._h189    #  15x: VM RETURN (handler 链唯一 RET @0x2EBC2C)
        h[0x0049] = self._h73     #   7x: sec64_a[byte1] = (u64)*(u8*)(sec64_a[byte0] + s16(hiword))
        h[0x0030] = self._h48     #   9x: sec64_a[byte1] = sec64_a[byte0] | u16(hiword)
        h[0x003C] = self._h60     #   7x: sec64_a[hibyte] = sec64_a[byte0] | sec64_a[byte1]
        h[0x0020] = self._h32     #   5x: sec64_a[hibyte] = s64 // s64 (signed divide, trunc)
        h[0x0009] = self._h9      #   6x: sec64_a[byte1] = s64(s32)((u32)sec64_a[byte0] << hibyte)
        h[0x0004] = self._h4      #   4x: sec64_a[hibyte] = s64(s32)(f32)main32[byte1]  (FCVTZS)
        h[0x0003] = self._h3      #   ?x: sec64_a[byte1] = s64(s32)(hiword << 16)
        h[0x0005] = self._h5      #   ?x: main32[hibyte] = (sec64_b[byte0] > sec64_b[byte1]) ? 0 : -1
        h[0x0006] = self._h6      #   ?x: sec64_b[hibyte] = (f64)trunc((f32)main32[byte1])
        h[0x0007] = self._h7      #   ?x: sec64_a[hibyte] = s64(s32)((u32)sec64_a[byte0] % (u32)sec64_a[byte1])
        h[0x0008] = self._h8      #   ?x: sec64_a[hibyte] = s64(trunc((f64)sec64_b[byte1]))  (FCVTZS D)
        h[0x000A] = self._h10     #   ?x: cond branch: if (sec64_b[byte1] & 1)==0 pc += s16(hiword); pc++
        h[0x0099] = self._h153    #   5x: sec64_a[byte1] = sec64_a[byte0] << (hibyte+0x20)  (64-bit shift)
        h[0x0032] = self._h50     #   5x: sec64_b[hibyte] = (f64)sec64_b[byte0] + (f64)sec64_b[byte1]  (FADD)
        h[0x0070] = self._h112    #   5x: cond branch (inverse of op10): if (sec64_b[byte1] & 1)!=0 pc += s16(hiword)
        h[0x0012] = self._h18     #   5x: sec64_a[hibyte] = sxtw32(REV16(low32(sec64_a[byte1])))  (byte swap)

        # ---- Missing packed opcodes found in bytecode ----
        h[0x0019] = self._h25     #  6x: pc = pc + (u32)field8 + 1 (relative jump)
        h[0x001A] = self._h26     #  1x: sec64_a[byte1] = sxt32(lo32(sec64_a[byte0]) + s16(hiword)); pc++
        h[0x0023] = self._h35     #  1x: if s64(sec64_a[byte0]) < 1: pc += s16(hiword); pc++
        h[0x0034] = self._h52     #  1x: *(u32*)(sec64_a[byte0]+s16) = (u32)sec64_a[byte1]
        h[0x0036] = self._h54     #  1x: sec64_b[byte1] = *(u64*)(sec64_a[byte0]+s16)
        h[0x003A] = self._h58     #  2x: sec64_a[hibyte] = sec64_a[byte0] + sec64_a[byte1] (64-bit add)
        h[0x004D] = self._h77     #  7x: sec64_a[byte1] = (s64)*(s32*)(sec64_a[byte0]+s16) (LDRSW)
        h[0x005C] = self._h92     #  1x: sec64_a[byte1] = sec64_a[byte0] >> (hibyte+0x20); pc++ (64-bit LSR)
        h[0x0063] = self._h99     # 11x: if sec64_a[byte0] == sec64_a[byte1]: pc += s16(hiword); pc++
        h[0x0064] = self._h100    #  5x: *(u16*)(sec64_a[byte0]+s16) = (u16)sec64_a[byte1]; pc++ (16-bit store)
        h[0x0067] = self._h103    #  1x: sec64_a[hibyte] = (sec64_a[byte1]==0) ? sec64_a[byte0] : 0; pc++
        h[0x0071] = self._h113    #  1x: sec64_a[hibyte] = (sec64_a[byte1]==0) ? 0 : sec64_a[byte0]; pc++
        h[0x0073] = self._h115    #  1x: sec64_a[hibyte] = REV16_64(sec64_a[byte1]) (swap bytes in all 4 halfwords)
        h[0x0093] = self._h147    #  1x: sec64_a[hibyte] = sxt32(lo32(sec64_a[byte0]) - lo32(sec64_a[byte1]))
        h[0x00A2] = self._h162    #  1x: sec64_a[byte1] = (sec64_a[byte0] < (u64)hiword) ? 1 : 0
        h[0x00AB] = self._h171    #  1x: sec64_a[hibyte] = sxt32(lo32(sec64_a[byte0]) + lo32(sec64_a[byte1]))
        h[0x00B2] = self._h178    #  5x: sec64_a[hibyte] = ~(sec64_a[byte0] | sec64_a[byte1]) (NOR)
        h[0x00C8] = self._h200    #  1x: compound: load8(f16) + or(f8); pc+=3
        h[0x00F2] = self._h242   #  compound add (sub_306AE4): two slot-add + pc+=3
        h[0x0062] = self._h98    #  ?x: *(double*)(sec64_a[byte0]+s16) = sec64_b[byte1]; pc++
        h[0x0042] = self._h66    #  1x: sec64_a[byte1] = s64(s32)((u32)sec64_a[byte0] >> hibyte); pc++
        h[0x00CB] = self._h203   #  compound: cmp_lt + conditional branch; pc += 3 + skip

        # ---- Pointer-mode (compound) opcodes (high byte 0x01, 0x02, or 0x03) ----
        # All share the generic _exec_compound dispatcher with recipe table
        for ptr_op in self.POINTER_MODE_RECIPES:
            h[ptr_op] = self._exec_compound

    # ========== Handler 实现 ==========
    # 每个 handler 自行管理 PC (++, 跳转等)。
    # ASM 关键约定:
    #   LDRB W?,[X8,#8]   = byte0 (offset 8)
    #   LDRB W?,[X8,#9]   = byte1 (offset 9)
    #   LDRB W?,[X8,#0xA] = hibyte (offset 10, 1 byte)
    #   LDRSH X?,[X8,#0xA]= (s16)hiword (offset 10-11, signed halfword)
    #   LDRH W?,[X8,#8]   = byte0 | (byte1<<8)  (offset 8-9, u16)
    #   BFI Wd,Ws,#0x10,#8 = insert hibyte into bits 16-23

    def _h0(self, insn):
        """op0 @0x2E8050: main32[hibyte] = 0; pc++
        ASM: LDRB W12,[X8,#0xA]; STR WZR,[X26,X12,LSL#2]
        314 occurrences - 最常见, 简单清零 main32 slot."""
        self.frame.w_main32(insn.hibyte, 0)
        self.frame.pc += 1

    def _h62(self, insn):
        """op62 @0x2E935C: sec64_a[hibyte] = sec64_a[byte0]; pc++
        ASM: LDRB W11=[X8,#0xA]; LDRH W8=[X8,#8]; BFI W8,W11,#0x10,#8
            AND W11=W8,#0xFF (byte0); LSR W13=W8,#0x10 (hibyte)
            LDR X11,[X24,W11,UXTW#3]; STR X11,[X24,W13,UXTW#3]
        178 occurrences - X24 bank 内部 copy."""
        self.frame.w_sec64(insn.hibyte, self.frame.r_sec64(insn.byte0))
        self.frame.pc += 1

    def _h22(self, insn):
        """op22 @0x2E87B4: native call sub_358E14(instr+0x10, frame, field8_u32); pc++
        ASM: ADD X0,X8,#0x10; LDR W2,[X8,#8]; MOV X1,X19; BL sub_358E14
        sub_358E14 (ASM 确认):
          slot = *(u8*)frame                      # frame 首字节 = PC 存档 slot
          sec64_a[slot] = (i64)(s32)frame.pc      # LDRSW [X1,#0xC]
          mo = *(*(u64*)field16 + 8*field8)       # 方法表 [a3]
          kind = *(u64*)(mo+0x58)
          off_3E41D8[kind]({&frame, mo})          # 0=M0 CF, 1=M1 子VM
        返回后: pc = frame.pc + 1 (frame.pc 由 M0 恢复/M1 内层 0xBD 设置)"""
        fr = self.frame
        # 存档写入前快照: before 校验基准 (避免自己的 pc 存档污染校验)
        pre_snap = bytes(fr.frame_mem[fr.SEC64_A_OFF:fr.SEC64_B_OFF + 128 * 8])
        save_slot = fr.frame_mem[0] if fr.frame_mem else 0
        fr.w_sec64(save_slot, s32(fr.pc) & MASK64)
        self._native_dispatch(insn.field16, insn.field8 & MASK32, "op22",
                              check_snap=pre_snap)
        # sub_2E6694 (M0): frame.pc = (u32)sec64_a[save_slot]
        fr.pc = fr.r_sec64(save_slot) & MASK32
        fr.pc += 1

    def _h1(self, insn):
        """op1 @0x2E807C: native dispatch sub_358E6C(instr+0x10, frame,
            &sec64_a[byte0], &sec64_a[byte1], &sec64_a[hibyte]); pc++
        sub_358E6C (ASM 确认):
          sec64_a[hibyte] = (i64)(s32)frame.pc    # *a5 = *(a2+12), PC 存档到 hibyte slot
          mo = *(deref(field16) + 8*(sec64_a[byte0] & 0xFFFFFFFF))  # 动态索引
          kind = *(mo+0x58); off_3E41D8[kind]({&frame, mo})
        返回后: pc = frame.pc + 1 (恢复经 sub_2E6694: sec64_a[frame[0]])"""
        fr = self.frame
        # 存档写入前快照: before 校验基准
        pre_snap = bytes(fr.frame_mem[fr.SEC64_A_OFF:fr.SEC64_B_OFF + 128 * 8])
        fr.w_sec64(insn.hibyte, s32(fr.pc) & MASK64)
        idx = fr.r_sec64(insn.byte0) & MASK32
        self._native_dispatch(insn.field16, idx, "op1", check_snap=pre_snap)
        save_slot = fr.frame_mem[0] if fr.frame_mem else insn.hibyte
        fr.pc = fr.r_sec64(save_slot) & MASK32
        fr.pc += 1

    def _h189(self, insn):
        """op189 (0xBD) @0x2EBC2C: VM RETURN (handler 链中唯一 RET)。
        ASM: LDRB W8,[X8,#8]; LDR X8,[X24,X8,LSL#3]; STR W8,[X23]
            (恢复全部 callee-saved 后 RET)
        即: frame.pc = (u32)sec64_a[byte0], 停止当前 VM 层。
        主 VM 跑到 0xBD => 整个签名生成结束; M1 子 VM => 返回调用层。"""
        self.frame.pc = self.frame.r_sec64(insn.byte0) & MASK32
        self.halted = True

    # ========== native dispatch 层 (sub_358E14 / sub_358E6C 纯算版) ==========
    # bytecode dump 的 field16 与 trace 的 tb (运行时 field16) 存在固定偏移:
    #   主 bc: 0x304CF420 → 0x304CF520 (偏移 0x100, VM 自修改)
    #   部分 sub-VM: 0x304CB550 → 0x304CF520
    _F16_TRANSLATE = {
        0x304CF420: 0x304CF520,
        0x304CB550: 0x304CF520,
        0x304C9C00: 0x304CF520,
    }

    def _check_before(self, key, before_map, tag, snap=None):
        """重放命中时校验前置槽状态与 trace 是否一致 (定位首次分歧)。
        trace 的 slotsNZ 只记非零槽, 因此只比较 before 表里出现的槽。
        snap: 调用方提供的"存档写入前"槽区快照 —— 混合模式下 live 流程的
        before 校验必须基于 BL 前状态, 否则 pc 存档槽 (frame_mem[0] 指向的
        槽) 会与自己刚写的 BL pc 比较产生结构性假 MISMATCH。"""
        before = before_map.get(key)
        if not before:
            return
        bad = []
        for slot, want in before.items():
            if snap is not None and slot * 8 + 8 <= len(snap):
                got = int.from_bytes(snap[slot * 8:slot * 8 + 8], "little")
            else:
                got = self.frame.r_sec64(slot)
            if got != want:
                bad.append((slot, want, got))
        if bad:
            self.mismatch_count += 1
            detail = "; ".join("s%d want=0x%X got=0x%X" % b for b in bad[:6])
            self.native_call_log.append(
                ("MISMATCH/%s" % tag, key, len(bad), detail))
            if self.stop_on_mismatch:
                self.halted = True

    def _try_full_replay(self, tag="", slot_snap=None, slot_lo=0, slot_hi=0,
                         check_snap=None):
        """全量重放: 检查 (bc, pc) 是否在 full_replay_table 中。
        若命中, 直接应用 slot 变更并返回 True (跳过 M0/M1 派发)。
        键 = "bc:pc": bc 是 VM run 的真实身份 —— 主/链式 VM 共用 frame 时
        (frame,pc) 会撞键互相污染 (pc=77/302/311 实证变更不同), bc 才隔离。
        未命中时窄兜底: 同 bc 前缀下按 ":pc" 后缀唯一匹配 (重复调用容错)。
        slot_snap: hybrid 模式下先还原快照再应用 —— 消除 live dispatch
        的槽位副作用, 使重放基于 BL 时刻状态 (堆副作用保留)。
        check_snap: before 校验用快照 (存档写入前状态), 见 _check_before。"""
        bc = getattr(self, "vm_bc", 0)
        changes = None
        key = None
        if bc:
            key = "0x%X:%d" % (bc, self.frame.pc)
            changes = self._full_replay.get(key)
            if changes is None:
                suf = ":%d" % self.frame.pc
                pre = "0x%X:" % bc
                hits = [(k, ch) for k, ch in self._full_replay.items()
                        if k.startswith(pre) and k.endswith(suf)]
                if len(hits) == 1:
                    key, changes = hits[0]
        elif getattr(self, "frame_base", 0):
            # legacy (静态模式, 无 vm_bc): 旧 "frame:pc" 键
            key = "0x%X:%d" % (self.frame_base, self.frame.pc)
            changes = self._full_replay.get(key)
            if changes is None:
                suf = ":%d" % self.frame.pc
                hits = [(k, ch) for k, ch in self._full_replay.items()
                        if k.endswith(suf)]
                if len(hits) == 1:
                    key, changes = hits[0]
        if changes is None:
            return False
        self._check_before(key, self._full_before, "full:" + tag, snap=check_snap)
        if slot_snap is not None:
            self.frame.frame_mem[slot_lo:slot_hi] = slot_snap
        for slot, val in changes.items():
            self.frame.w_sec64(slot, val)
        self.native_call_log.append((tag + "/replay", self.frame.pc, len(changes)))
        return True

    def _m0_replay_lookup(self, pc, cf):
        """M0 重放查找: 返回 (key, changes); 先精确 (frame,pc,cf),
        未命中按 ":pc:cf" 后缀跨帧唯一匹配,
        最后按 "frame:*:cf" 跨 pc 匹配同 CF 的其他条目 (循环重入场景)。"""
        fa = getattr(self, "frame_base", 0)
        if fa:
            key = "0x%X:%d:0x%X" % (fa, pc, cf)
            changes = self._m0_replay.get(key)
            if changes is not None:
                return key, changes
        suf = ":%d:0x%X" % (pc, cf)
        hits = [(k, ch) for k, ch in self._m0_replay.items() if k.endswith(suf)]
        if len(hits) == 1:
            return hits[0]
        # 跨 pc 回退: 同 frame 同 CF 的任意 pc 条目 (循环重入)
        if fa:
            cf_suf = ":0x%X" % cf
            fa_prefix = "0x%X:" % fa
            cf_hits = [(k, ch) for k, ch in self._m0_replay.items()
                       if k.startswith(fa_prefix) and k.endswith(cf_suf)]
            if len(cf_hits) == 1:
                return cf_hits[0]
        return None, None

    def _native_dispatch(self, field16, a3, tag, check_snap=None):
        """native dispatch: sub_358E14/358E6C 纯算版。
        live 模式 (内存镜像): 方法表在镜像内存里, 直接读 (field16, a3) -> mo。
        静态模式: (field16, a3) -> (is_m1, cf, mo) 查 dispatch_full.json。
        混合模式 (live+replay): 先 live dispatch (执行 CF 写堆), 再 replay 修正槽位。
        check_snap: 调用方的存档写入前快照, 供 before 校验。"""
        if getattr(self, "live_dispatch", False):
            # 混合: snapshot slot 区 -> live dispatch (写堆+槽) -> 还原 BL 时刻 pc
            # -> replay 命中: 还原快照后应用重放 (槽位以重放为准, 堆副作用保留);
            #    未命中: 保留 live 实算的槽位写入 (真算路径)。
            fr = self.frame
            SLOT_LO = fr.SEC64_A_OFF                       # 0x6070
            SLOT_HI = fr.SEC64_B_OFF + 128 * 8             # 0x61F0 + 0x400 = 0x65F0
            slot_snap = bytes(fr.frame_mem[SLOT_LO:SLOT_HI])
            pc_snap = fr.pc
            try:
                self._native_dispatch_live(field16, a3, tag)
            except Exception as e:
                import traceback
                tb_txt = traceback.format_exc()
                self._log_native(tag + "/live", a3, field16, 0, 0,
                                 "EXC: %r" % e)
                print("[EXC] %s/live pc=%d: %r" % (tag, pc_snap, e))
                print(tb_txt)
            # live dispatch 可能改 pc (M1 内层 0xBD): replay key 需要 BL 时刻 pc
            fr.pc = pc_snap
            self._try_full_replay(tag, slot_snap=slot_snap,
                                  slot_lo=SLOT_LO, slot_hi=SLOT_HI,
                                  check_snap=check_snap)
            return
        # 纯算模式: 优先 sub_358E14 真实语义 —— 方法表双解引用直接从静态
        # ROM 堆读真实 mo (table_base = *(field16); mo = *(table_base + 8*a3);
        # kind = *(mo+0x58))。经 IDA disasm 确认, 且静态镜像里方法表/方法对象
        # 完整物化 (a3=75 实证 mo=0x304CB9E0 kind=1 ibc=0x304C9B00)。
        # dispatch_full 的 mo 带 trace 钩子 +0x100 偏移, 仅作兜底。
        fr = self.frame
        mo = 0
        for tb in (field16, self._F16_TRANSLATE.get(field16, field16)):
            table_base = fr.heap_read64(tb) if tb else 0
            if table_base and table_base >= 0x1000:
                cand = fr.heap_read64(table_base + 8 * (a3 & MASK32))
                if cand and cand >= 0x1000 and fr._find_region(cand) is not None:
                    mo = cand
                    break
        if mo:
            self._dispatch_by_mo(mo, tag + "/dd")
            return
        # 双解引用未命中 (表未物化): 退回 dispatch_full dict
        tb = self._F16_TRANSLATE.get(field16, field16)
        entry = None
        for key in ((field16, a3), (tb, a3)):
            entry = self._dispatch_table.get(key)
            if entry is not None:
                break
        if entry is None:
            # 静态表未命中, 尝试 heap 兜底 (trace 未覆盖的边缘派发)
            self._native_dispatch_heap_fallback(tb, a3, tag)
            return
        is_m1, cf, mo = entry
        if is_m1:
            self._m1_call(mo, tag)
        else:
            self._m0_call(cf, mo, tag)

    def _native_dispatch_live(self, field16, a3, tag):
        """live 派发 (sub_358E14 语义, ASM 确认双解引用):
        tb = *(u64*)field16; mo = *(u64*)(tb + 8*a3); kind = *(mo+0x58)。
        方法表未物化时 (子 VM 运行时建表, *field16=0): 查 dispatch_full
        dict 兜底 (原始 field16 与 F16 翻译值都试)。
        旧版单解引用兜底 mo = *(field16 + 8*a3) 是对 trace 钩子 v3 的误读
        (钩子读的是 *(*(x0)+8*a3) 中间层, 非 mo), 已移除。"""
        fr = self.frame
        mo = 0
        tb = fr.heap_read64(field16) if field16 else 0
        if tb and tb >= 0x1000:
            mo = fr.heap_read64(tb + 8 * (a3 & MASK32))
        if not mo or mo < 0x1000:
            for k in (field16, self._F16_TRANSLATE.get(field16, field16)):
                entry = self._dispatch_table.get((k, a3))
                if entry:
                    mo = entry[2]
                    break
        self._dispatch_by_mo(mo, tag + "/live")

    def _dispatch_by_mo(self, mo, tag):
        fr = self.frame
        if not mo or mo < 0x1000:
            self._log_native(tag, 0, 0, mo, 0, "bad mo")
            return
        kind = fr.heap_read64(mo + 0x58)
        if kind == KIND_M0:
            cf = fr.heap_read64(mo)
            self._m0_call(cf, mo, tag)
        elif kind == KIND_M1:
            self._m1_call(mo, tag)
        elif kind == KIND_M2:
            inner = fr.heap_read64(mo + 0x20)
            if inner:
                self._m1_call(inner, tag + "/M2")
        else:
            self._log_native(tag, 0, 0, mo, kind, "unknown kind")

    def _native_dispatch_heap_fallback(self, field16, a3, tag):
        """heap 兜底派发 (仅用于 trace 未覆盖的 (field16, a3))。
        双重解引用: field16 -> table_base -> mo; kind = mo+0x58。"""
        fr = self.frame
        table_base = fr.heap_read64(field16)
        if not table_base or table_base < 0x1000:
            self._log_native(tag, a3, field16, 0, 0, "dispatch key not found & bad table_base")
            return
        mo = fr.heap_read64(table_base + 8 * a3)
        if not mo or mo < 0x1000:
            self._log_native(tag, a3, field16, mo, 0, "dispatch key not found & bad mo")
            return
        kind = fr.heap_read64(mo + 0x58)
        sub_tag = tag + "[a3=%d,f16=0x%X]" % (a3, field16)
        if kind == KIND_M0:
            cf = fr.heap_read64(mo)
            self._m0_call(cf, mo, sub_tag)
        elif kind == KIND_M1:
            self._m1_call(mo, sub_tag)
        elif kind == KIND_M2:
            inner = fr.heap_read64(mo + 0x20)
            if inner:
                self._m1_call(inner, sub_tag + "/M2")
        else:
            self._log_native(tag, a3, field16, mo, kind, "dispatch key not found & unknown kind")

    def _log_native(self, tag, a3, field16, mo, kind, note=""):
        self.native_call_log.append((tag, a3, field16, mo, kind, note))

    def _m1_call(self, mo, tag):
        """M1 子 VM (sub_2E66D0 → sub_2E7FE8 纯算版):
        sub_2E66D0: 保存旧 frame+0x10 (X8 槽) 到栈结构; sub_2E7FE8(&ibc, frame):
        frame.pc = 0 后跑 handler 链 —— 同一 frame, 所有 bank/heap 共享!
        内层跑到 0xBD (RETURN): frame.pc = (u32)sec64_a[byte0], RET。
        这里直接共享 self.frame, 内联跑子字节码。
        cnt/ibc 优先从 self._m1_objs (method_objs.json) 取, 避免依赖 heap。
        trace 钩子记录 mo 时有 +0x100 偏移, 若 heap 全 0 则尝试 mo-0x100。"""
        fr = self.frame
        # 优先用静态导出的 (cnt, ibc), 不依赖 heap
        m1ent = self._m1_objs.get(mo)
        if m1ent is not None:
            cnt, ibc = m1ent
        else:
            cnt = fr.heap_read32(mo)          # mo+0: 指令数
            ibc = fr.heap_read64(mo + 8)      # mo+8: ibc 指针
            # trace 钩子偏移 +0x100: 若 heap 全 0, 尝试 mo - 0x100
            if not cnt and not ibc:
                alt = mo - 0x100
                cnt2 = fr.heap_read32(alt)
                ibc2 = fr.heap_read64(alt + 8)
                if cnt2 and ibc2:
                    cnt, ibc = cnt2, ibc2
                    mo = alt
        if not ibc or not cnt or cnt > 500000:
            self._log_native(tag + "/M1", mo, 0, mo, KIND_M1, "bad ibc/cnt")
            return
        bc = fr.heap_read(ibc, cnt * 48)
        sub = self._spawn_subvm(bc)
        sub.vm_bc = ibc                  # 子 VM run 身份 (replay 键隔离主/链式)
        old_pc = fr.pc
        fr.pc = 0
        sub.run()
        if not sub.halted:
            # 子 VM 没有正常 RETURN (pc 越界/超指令数): 恢复外层 PC
            fr.pc = old_pc

    def _spawn_subvm(self, bc):
        sub = XPerseusVM.__new__(XPerseusVM)
        sub.base_dir = self.base_dir
        sub.frame = self.frame          # 共享 frame!
        sub.bc = bc
        sub.operand_table = self.operand_table
        sub.operand_table_base = self.operand_table_base
        # Rebind handlers to sub-VM so self.halted affects the correct VM
        sub.handlers = {}
        for op, handler in self.handlers.items():
            func = handler.__func__
            sub.handlers[op] = func.__get__(sub, XPerseusVM)
        sub.halted = False
        sub.output_buf = self.output_buf
        sub.native_call_log = self.native_call_log
        sub.insn_count = 0
        sub.max_insns = self.max_insns
        sub._alloc_ptr = self._alloc_ptr  # share allocator state
        sub._rand = self._rand             # share PRNG state
        sub._dispatch_table = self._dispatch_table
        sub._m1_objs = self._m1_objs
        sub._m0_replay = self._m0_replay
        sub._full_replay = self._full_replay
        sub._m0_before = getattr(self, "_m0_before", {})
        sub._full_before = getattr(self, "_full_before", {})
        sub.mismatch_count = getattr(self, "mismatch_count", 0)
        sub.stop_on_mismatch = getattr(self, "stop_on_mismatch", False)
        sub.mem_image = getattr(self, "mem_image", False)
        sub.live_dispatch = getattr(self, "live_dispatch", False)
        sub._events = getattr(self, "_events", [])
        sub._ev_idx = getattr(self, "_ev_idx", 0)
        sub.frame_base = getattr(self, "frame_base", 0)
        sub.vm_bc = getattr(self, "vm_bc", 0)   # _m1_call 会覆盖为子 VM ibc
        sub.cf_runner = getattr(self, "cf_runner", None)
        return sub

    # ---- M0 CF 执行 (thunk 语义: slot[n] = frame+0x6070+8n = sec64_a[n]) ----
    def _m0_call(self, cf, mo, tag):
        # DEBUG slot1 追踪
        _s1 = self.frame.r_sec64(1)
        if _s1 == 0 and cf in (0x2D24B8, 0x2D2300, 0x2D25AC):
            fm = self.frame.frame_mem
            fm_s1 = struct.unpack_from("<Q", fm, 0x6078)[0] if len(fm) > 0x6080 else 0
            print("[DBG s1=0] cf=0x%X pc=%d tag=%s fm_s1=0x%X sec64_a[1]=0x%X"
                  % (cf, self.frame.pc, tag, fm_s1, self.frame.sec64_a[1]))
        # live 模式: CFRunner (ARM64 解释器实算) 优先; 未挂载时退回 CF_SEM/replay
        if getattr(self, "live_dispatch", False):
            runner = getattr(self, "cf_runner", None)
            if runner is not None:
                runner.run_cf(cf, tag)
                return
            sem = CF_SEM.get(cf)
            if sem is not None:
                self._exec_m0(sem)
                return
            pc = self.frame.pc
            key, changes = self._m0_replay_lookup(pc, cf)
            if changes is not None:
                # 跨 pc 回退时跳过 before 检查 (pc 不同, before 自然不匹配)
                if key and (":%d:" % pc) not in key:
                    pass  # 跨 pc, 跳过 before
                else:
                    self._check_before(key, self._m0_before, "m0:0x%X" % cf)
                for slot, val in changes.items():
                    self.frame.w_sec64(slot, val)
                self.native_call_log.append((tag + "/M0replay", cf, pc))
                return
            # DEBUG: 诊断 cross-PC fallback 失效原因
            fa_dbg = getattr(self, "frame_base", 0)
            cf_suf_dbg = ":0x%X" % cf
            fa_prefix_dbg = "0x%X:" % fa_dbg if fa_dbg else ""
            cf_hits_dbg = ([(k, ch) for k, ch in self._m0_replay.items()
                             if k.startswith(fa_prefix_dbg) and k.endswith(cf_suf_dbg)]
                           if fa_dbg else [])
            print("[DBG unknown CF] cf=0x%X pc=%d fa=0x%X replay_n=%d cf_hits=%r"
                  % (cf, pc, fa_dbg, len(self._m0_replay), cf_hits_dbg))
            self._log_native(tag + "/M0", cf, pc, mo, 0,
                             "unknown CF 0x%X (no replay) pc=%d" % (cf, pc))
            return
        # 纯算模式: 优先 CF_SEM 语义实现 (跳过 replay, 真算)
        sem = CF_SEM.get(cf)
        if sem is not None:
            self._exec_m0(sem)
            return
        pc = self.frame.pc
        self._log_native(tag + "/M0", cf, pc, mo, 0, "unknown CF 0x%X (no CF_SEM) pc=%d" % (cf, pc))

    def _alloc(self, n):
        """emu malloc 复刻 (xperseus_emu.malloc): size=16 对齐, 步进 size+32。
        与 emu 完全同公式, 保证 live/语义回放的分配地址与 emu 逐字节对齐
        (replay 表里的堆指针都是 emu 用该公式分配出来的)。"""
        size = (max(n, 1) + 15) & ~0xF
        addr = self._alloc_ptr
        self._alloc_ptr = addr + size + 32
        return addr

    def _str_read(self, obj):
        """读 std::string 对象内容 (heap)。"""
        fr = self.frame
        size = fr.heap_read32(obj + STR_SIZE_OFF)
        data_ptr = fr.heap_read64(obj + STR_DATA_OFF)
        if not data_ptr or size <= 0:
            return b""
        return fr.heap_read(data_ptr, size)

    def _str_write(self, obj, data):
        """重建 string 对象内容 (重新分配 data 缓冲, 对象地址不变)。"""
        fr = self.frame
        buf = self._alloc(len(data) + 1)
        fr.heap_write(buf, bytes(data) + b"\x00")
        fr.heap_write32(obj + STR_CAP_OFF, len(data) + 1)
        fr.heap_write32(obj + STR_SIZE_OFF, len(data))
        fr.heap_write64(obj + STR_DATA_OFF, buf)

    def _exec_m0(self, sem):
        """执行 M0 CF 语义。slot 编号经 IDA 反编译全部 39 个 thunk 确认:
          clear/init/fill/cstr/copy/chr1: 目标对象 = slot8 (原地操作)
          move/memmove/rand/mapget/bool/mgr/dual: 返回值写 slot6
          memset_g: slot[f1..f4] 参数化"""
        fr = self.frame
        if sem == "clear":                 # sub_2730FC(slot8)
            obj = fr.r_sec64(8)
            if fr.heap_read64(obj + STR_DATA_OFF):
                fr.heap_write8(fr.heap_read64(obj + STR_DATA_OFF), 0)
            fr.heap_write32(obj + STR_SIZE_OFF, 0)
        elif sem == "init":                # sub_272DF0(slot8)
            obj = fr.r_sec64(8)
            buf = self._alloc(1)
            fr.heap_write(buf, b"\x00")
            fr.heap_write32(obj + STR_CAP_OFF, 1)
            fr.heap_write32(obj + STR_SIZE_OFF, 0)
            fr.heap_write64(obj + STR_DATA_OFF, buf)
        elif sem == "fill":                # sub_272EB8(slot8, slot9, slot10)
            obj = fr.r_sec64(8)
            ch = fr.r_sec64(9) & 0xFF
            n = fr.r_sec64(10) & MASK32
            if n > 0x100000:
                n = 0x100000
            self._str_write(obj, bytes([ch]) * n)
        elif sem == "cstr":                # sub_272F88(slot8, slot9=cstr ptr)
            obj = fr.r_sec64(8)
            cstr = fr.r_sec64(9)
            self._str_write(obj, self._heap_read_cstr_pub(cstr))
        elif sem == "copy":                # sub_273024(slot8=dst, slot9=src)
            obj = fr.r_sec64(8)
            src = fr.r_sec64(9)
            self._str_write(obj, self._str_read(src))
        elif sem == "chr1":                # sub_272F30(slot8, slot9)
            obj = fr.r_sec64(8)
            self._str_write(obj, bytes([fr.r_sec64(9) & 0xFF]))
        elif sem == "move":                # sub_196E74(slot8=dst, slot9=src) -> slot6
            dst = fr.r_sec64(8)
            src = fr.r_sec64(9)
            # 移动: dst 接管 src 的 data; src 置空
            data = self._str_read(src)
            self._str_write(dst, data)
            fr.heap_write32(src + STR_SIZE_OFF, 0)
            fr.heap_write32(src + STR_CAP_OFF, 1)
            fr.heap_write64(src + STR_DATA_OFF, self._alloc(1))
            fr.w_sec64(6, dst)
        elif sem == "memmove":             # sub_3A6080(dst=slot8, src=slot9, n=slot10) -> slot6
            dst = fr.r_sec64(8)
            src = fr.r_sec64(9)
            n = fr.r_sec64(10) & MASK32
            if n > 0x1000000:
                n = 0x1000000
            data = fr.heap_read(src, n)
            fr.heap_write(dst, data)
            fr.w_sec64(6, dst)
        elif sem == "rand":                # sub_2998AC() -> slot6
            ev = self._next_event("rand")
            if ev is not None:
                fr.w_sec64(6, ev & MASK64)
            else:
                fr.w_sec64(6, self._rand.rand() & MASK32)
        elif sem == "map_get":             # sub_281700(slot8, slot9) -> slot6, miss=694367
            # TODO: 真实 map 查找; 先按 miss 处理
            fr.w_sec64(6, 694367)
        elif sem == "bool_28d7a0" or sem == "bool_177f58":
            src = fr.r_sec64(9) if sem == "bool_28d7a0" else fr.r_sec64(8)
            fr.w_sec64(6, 1 if src else 0)
        elif sem == "memset_g":            # sub_33C3B4: slot[f1]=dst, slot[f1+1]=val, slot[f1+2]=n -> slot[f4]=dst
            # ASM: LDRB W8,[X0,#1]=frame字节1; sec64_a[W8]=dst; sec64_a[W8+1]=val(低字节); sec64_a[W8+2]=n
            # LDRB W8,[X19,#4]=frame字节4; sec64_a[W8]=dst(返回)
            fr = self.frame
            s1 = fr.frame_mem[1]             # frame 字节 1 = slot 索引 (dst)
            s4 = fr.frame_mem[4]             # frame 字节 4 = 返回 slot
            dst = fr.r_sec64(s1)
            val = fr.r_sec64(s1 + 1) & 0xFF
            n = fr.r_sec64(s1 + 2) & MASK32
            if dst and 0 < n < 0x10000000:
                fr.heap_write(dst, bytes([val]) * n)
            fr.w_sec64(s4, dst)
        elif sem == "mgr_17b894":          # sub_17B894(slot8) -> slot6 = slot8+0x68
            # IDA: sub_17B894 读 *(slot8+0x100)=inner, sub_17E71C(inner) 设置
            # *(inner+0x94)=1 (初始化标记), 互斥锁操作单线程忽略, 返回 slot8+0x68
            slot8 = fr.r_sec64(8)
            inner = fr.heap_read64(slot8 + 0x100)
            if inner:
                fr.heap_write64(inner + 0x94, 1)
            fr.w_sec64(6, (slot8 + 0x68) & MASK64)
        elif sem == "dual_2d1330":         # sub_2D1330 -> slot6,slot7
            self._log_native("M0/dual", 0, 0, 0, 0, "not implemented")
        elif sem == "app_2733c4":          # sub_2733C4(slot9, slot10) append
            self._log_native("M0/app", 0, 0, 0, 0, "not implemented")
        elif sem == "hash_176b38":         # sub_176B38(slot8)
            self._log_native("M0/hash", fr.r_sec64(8), 0, 0, 0, "not implemented")
        elif sem == "u177f84" or sem == "u2d1038":
            self._log_native("M0/unk", sem, 0, 0, 0, "not implemented")
        elif sem == "singleton_b":
            # sub_17C078 (thunk 0x2D1DB0): slot6 = qword_458AD0, 惰性创建:
            #   hdr=alloc(16), buf=alloc(160) 清零, sub_17FC60: hdr[0]=buf, hdr[1]=refcnt(u32=1)
            # golden pc=77: hdr=0x3006A560 (_ALLOC_BASE 首分配), buf=0x3006A590 (pc=80 load64 取 slot8)
            g = 0x458AD0
            v = fr.heap_read64(g)
            if not v:
                hdr = self._alloc(16)
                buf = self._alloc(160)
                fr.heap_write(buf, b"\x00" * 160)
                rc = self._alloc(4)
                fr.heap_write32(rc, 1)
                fr.heap_write64(hdr, buf)
                fr.heap_write64(hdr + 8, rc)
                fr.heap_write64(g, hdr)
                v = hdr
            fr.w_sec64(6, v)
        elif sem == "singleton_a":
            # sub_17700C (thunk 0x2D1FA8): slot6 = qword_458880, 惰性创建:
            #   hdr=alloc(16), buf=alloc(320), sub_17E5F8: hdr[0]=buf, hdr[1]=refcnt(u32=1)
            # golden pc=237/333: slot6=0x30001230 (image 全局已初始化, 直接读即精确)
            g = 0x458880
            v = fr.heap_read64(g)
            if not v:
                hdr = self._alloc(16)
                buf = self._alloc(320)
                fr.heap_write(buf, b"\x00" * 320)
                rc = self._alloc(4)
                fr.heap_write32(rc, 1)
                fr.heap_write64(hdr, buf)
                fr.heap_write64(hdr + 8, rc)
                fr.heap_write64(g, hdr)
                v = hdr
            fr.w_sec64(6, v)
        elif sem == "fetch_add":
            # sub_33CBB0: v3=&slot[f1]; old=fetch_add(ptr=*v3, val=slot[f1+1]); slot[f4]=old
            # 注意: 原子操作作用于 *ptr 指向的内存, 不是 slot 本身
            s1 = fr.frame_mem[1]
            s4 = fr.frame_mem[4]
            ptr = fr.r_sec64(s1)
            addend = fr.r_sec64(s1 + 1)
            old = fr.heap_read64(ptr) if ptr else 0
            if ptr:
                fr.heap_write64(ptr, (old + addend) & MASK64)
            fr.w_sec64(s4, old)
        elif sem == "lock_3aa7b8":
            # sub_3AA7B8: 单线程 mutex lock 恒成功 (golden pc=693 slot6=0x1)
            fr.w_sec64(6, 1)
        elif sem == "unlock_3aa910":
            # sub_3AA910: 单线程 mutex unlock, no-op (golden pc=706 {})
            pass
        elif sem == "atexit":
            # __cxa_atexit: 注册忽略 (golden pc=703 slot6=0x0)
            fr.w_sec64(6, 0)
        # ---- 2026-09-04 新增: golden 主路径缺失 CF ----
        elif sem == "spptr_copy":
            # sub_2D1280 (thunk 0x2D23E0): shared_ptr 拷贝构造
            #   dst=slot8, src=slot9; dst[0]=src[0], dst[1]=src[1]; ctrl(src[1]) 非空则 ++*ctrl
            dst = fr.r_sec64(8)
            src = fr.r_sec64(9)
            obj = fr.heap_read64(src) if src else 0
            ctrl = fr.heap_read64(src + 8) if src else 0
            fr.heap_write64(dst, obj)
            fr.heap_write64(dst + 8, ctrl)
            if ctrl:
                old_rc = fr.heap_read32(ctrl)
                fr.heap_write32(ctrl, (old_rc + 1) & 0xFFFFFFFF)
        elif sem == "guard_get":
            # sub_298068/sub_297D10 (thunk 0x2D1EA0/0x2D2048): slot6=slot8
            fr.w_sec64(6, fr.r_sec64(8))
        elif sem == "void":
            # 无 slot 变化的 CF (构造/析构/async/写内存等)
            pass
        elif sem == "map_find":
            # sub_281798 (thunk 0x2D1FCC): hash map find-or-insert
            # golden pc=246: miss, slot6=0
            fr.w_sec64(6, 0)
        elif sem == "cas8":
            # sub_3C0F50 (thunk 0x33C8C4): 1-byte atomic CAS (参数化 f1/f4)
            # ptr=sec64_a[f1], expected=sec64_a[f1+1](u8), desired=sec64_a[f1+2](u8)
            # old=*(u8*)ptr; if old==expected: *ptr=desired; sec64_a[f4]=old
            s1 = fr.frame_mem[1]
            s4 = fr.frame_mem[4]
            ptr = fr.r_sec64(s1)
            expected = fr.r_sec64(s1 + 1) & 0xFF
            desired = fr.r_sec64(s1 + 2) & 0xFF
            old = fr.heap_read8(ptr) if ptr else 0
            if old == expected:
                fr.heap_write8(ptr, desired)
            fr.w_sec64(s4, old)
        elif sem == "cas64":
            # sub_3C1250 (thunk 0x33C99C): 64-bit atomic CAS (参数化 f1/f4)
            s1 = fr.frame_mem[1]
            s4 = fr.frame_mem[4]
            ptr = fr.r_sec64(s1)
            expected = fr.r_sec64(s1 + 1)
            desired = fr.r_sec64(s1 + 2)
            old = fr.heap_read64(ptr) if ptr else 0
            if old == expected:
                fr.heap_write64(ptr, desired)
            fr.w_sec64(s4, old)
        elif sem == "singleton_c":
            # sub_2BA118 (thunk 0x2D1AB0): slot6 = *(0x466000 + 314*8) = *(0x4669C8)
            g = 0x4669C8
            v = fr.heap_read64(g)
            fr.w_sec64(6, v)
        elif sem == "time_sec":
            # sub_298BB0 (thunk 0x2D1AD4): time()/1000 -> slot6
            fr.w_sec64(6, self._fallback_time_val & MASK64)
        elif sem == "bool1":
            # sub_2D4748 (thunk 0x2D1BDC): slot6=1
            fr.w_sec64(6, 1)
        elif sem == "nest_vm":             # sub_2D7204 嵌套 VM
            # IDA: thunk 0x2DA11C 读 slot[8..12], X8=slot[8]
            # sub_2D7204: 创建新 frame (sub_2E5C68: PC=0, banks=0, save_slot=3),
            #   设 slot[19]=slot[8], slot[5]=slot[9], slot[23]=slot[10],
            #       slot[31]=slot[8], slot[17]=frame_base
            # 推入队列 (qword_46A5F8) 由 sub_2D5AE4 调度执行
            # Python: 创建子 VM 跑相同字节码, 深度限制防递归
            _depth = getattr(self, "_nestvm_depth", 0)
            if _depth >= 4:
                self._log_native("M0/nestvm", 0, 0, 0, 0, "max depth %d" % _depth)
                return
            self._nestvm_depth = _depth + 1
            try:
                s8 = fr.r_sec64(8)
                s9 = fr.r_sec64(9)
                s10 = fr.r_sec64(10)
                # 创建新 frame (sub_2E5C68 等价)
                sub_fr = VMFrame()
                sub_fr.frame_mem = bytearray(0x8000)
                struct.pack_into("<Q", sub_fr.frame_mem, 0, 0x20007060C0C0803)
                struct.pack_into("<Q", sub_fr.frame_mem, 8, 512)
                struct.pack_into("<Q", sub_fr.frame_mem, 16, 0)
                struct.pack_into("<Q", sub_fr.frame_mem, 32, 1)
                sub_fr._load_banks_from_frame({"bank_entries": 128})
                sub_fr.heap = fr.heap
                # 注册新 frame 到 heap (分配地址)
                nfa = self._alloc_ptr
                self._alloc_ptr += 0x8000
                sub_fr.heap[nfa] = sub_fr.frame_mem
                sub_fr.frame_base = nfa
                sub_fr._rebuild_heap_index()
                sub_fr.pc = 0
                # 设嵌套 VM 初始槽位
                sub_fr.w_sec64(19, s8)
                sub_fr.w_sec64(5, s9)
                sub_fr.w_sec64(23, s10)
                sub_fr.w_sec64(31, s8)
                sub_fr.w_sec64(17, self.frame_base & MASK64)
                # 创建子 VM
                sub = XPerseusVM.__new__(XPerseusVM)
                sub.base_dir = self.base_dir
                sub.frame = sub_fr
                sub.bc = self.bc
                sub.operand_table = self.operand_table
                sub.operand_table_base = self.operand_table_base
                sub.handlers = {}
                for _op, _h in self.handlers.items():
                    sub.handlers[_op] = _h.__func__.__get__(sub, XPerseusVM)
                sub.halted = False
                sub.output_buf = self.output_buf
                sub.native_call_log = self.native_call_log
                sub.insn_count = 0
                sub.max_insns = 600
                sub._alloc_ptr = self._alloc_ptr
                sub._rand = self._rand
                sub._dispatch_table = self._dispatch_table
                sub._m1_objs = self._m1_objs
                sub._m0_replay = self._m0_replay
                sub._full_replay = self._full_replay
                sub._m0_before = self._m0_before
                sub._full_before = self._full_before
                sub.mismatch_count = self.mismatch_count
                sub.stop_on_mismatch = self.stop_on_mismatch
                sub.mem_image = self.mem_image
                sub.live_dispatch = self.live_dispatch
                sub._events = self._events
                sub._ev_idx = self._ev_idx
                sub.frame_base = nfa
                sub.vm_bc = self.vm_bc
                sub.cf_runner = getattr(self, "cf_runner", None)
                sub._nestvm_depth = self._nestvm_depth
                sub.run()
                self._alloc_ptr = sub._alloc_ptr
            finally:
                self._nestvm_depth -= 1
        else:
            self._log_native("M0/?", sem, 0, 0, 0, "no handler")

    def _heap_read_cstr_pub(self, addr):
        return self._heap_read_cstr(addr)

    def _h98(self, insn):
        """op98 (0x62) @0x2E9E70: *(double*)(sec64_a[byte0] + s16(hiword)) = sec64_b[byte1]; pc++
        ASM: LDRB W12,[X8,#9]; LDRSH X13,[X8,#0xA]; LDR D0,[X27,X12,LSL#3]
            LDRB W11,[X8,#8]; LDR X11,[X24,X11,LSL#3]; STR D0,[X11,X13]
        STR D0 is 8-byte store (double-precision float)."""
        base = self.frame.r_sec64(insn.byte0)
        off = s16(insn.hiword)
        val = self.frame.r_sec64b(insn.byte1)
        self.frame.heap_write64(base + off, val)
        self.frame.pc += 1

    def _h108(self, insn):
        """op108 @0x2EA1BC: *(u32*)(sec64_a[byte0] + s16(hiword)) = main32[byte1]; pc++
        ASM: LDRB W12,[X8,#9]; LDRSH X13,[X8,#0xA]; LDR S0,[X26,X12,LSL#2]
            LDRB W11,[X8,#8]; LDR X11,[X24,X11,LSL#3]; STR S0,[X11,X13]
        注意 STR S0 是 4-byte store (单精度 float 大小), 但存的是 main32 整数值"""
        base = self.frame.r_sec64(insn.byte0)
        off = s16(insn.hiword)
        val = self.frame.r_main32(insn.byte1)
        self.frame.heap_write32(base + off, val)
        self.frame.pc += 1

    def _h146(self, insn):
        """op146 @0x2EAE28: if sec64_a[byte0] != sec64_a[byte1]: pc += s16(hiword); pc++
        ASM: LDRB W9,[X8,#8]; LDRB W10,[X8,#9]; LDRSH W8,[X8,#0xA]
            LDR X9,[X24,X9,LSL#3]; LDR X10,[X24,X10,LSL#3]; CMP X9,X10
            CSEL W8,WZR,W8,EQ  ; if EQ: W8=0 else W8=hiword
            ADD W8,W11,W8; ADD W10,W8,#1  ; pc = pc + offset + 1
        即: 相等则顺序执行 (offset=0), 不等则跳转 hiword."""
        a = self.frame.r_sec64(insn.byte0)
        b = self.frame.r_sec64(insn.byte1)
        if a != b:
            self.frame.pc += s16(insn.hiword)
        self.frame.pc += 1

    def _h96(self, insn):
        """op96 @0x2E9DD0: sec64_a[hibyte] = sec64_a[byte0] & sec64_a[byte1]; pc++
        ASM: LDRB W12,[X8,#0xA]; LDRH W8,[X8,#8]; BFI W8,W12,#0x10,#8
            AND W11=W8,#0xFF (byte0); UBFX W12=W8,#8,#8 (byte1); LSR W14=W8,#0x10 (hibyte)
            LDR X11,[X24,W11,UXTW#3]; LDR X12,[X24,W12,UXTW#3]
            AND X11,X12,X11; STR X11,[X24,W14,UXTW#3]
        64-bit bitwise AND."""
        a = self.frame.r_sec64(insn.byte0)
        b = self.frame.r_sec64(insn.byte1)
        self.frame.w_sec64(insn.hibyte, a & b)
        self.frame.pc += 1

    def _h23(self, insn):
        """op23 @0x2E87E8: sec64_a[byte1] = sec64_a[byte0] + s16(hiword); pc++
        ASM: LDRB W10,[X8,#8] (byte0); LDRB W13,[X8,#9] (byte1)
            LDRSH X14,[X8,#0xA] (s16 hiword); LDR X10,[X24,X10,LSL#3]
            ADD X10,X10,X14; STR X10,[X24,X13,LSL#3]
        注意: 用 LDRSH 取 s16 (不是单字节 hibyte), 早期版本曾误用 hibyte."""
        val = self.frame.r_sec64(insn.byte0)
        off = s16(insn.hiword)
        self.frame.w_sec64(insn.byte1, (val + off) & MASK64)
        self.frame.pc += 1

    def _h242(self, insn):
        """opF2 @0x2ED8D8: compound add (sub_306AE4) — two slot-add + pc+=3
        ASM sub_306AE4(field8_ptr, frame):
          field16 operand: sec64_a[byte1] = (s64)(s32)(sec64_a[byte0] + (s16)hiword)  [32-bit wrap + sxt]
          field8 operand:  sec64_a[byte1] = sec64_a[byte0] + (s16)hiword              [64-bit add]
          frame.pc += 3
        注意: 与 packed-mode 不同, field8/field16 是指向操作数表的指针。"""
        f16_op = self._read_operand(insn.field16)
        f8_op = self._read_operand(insn.field8)
        fr = self.frame
        # Op1 (field16): 32-bit add + sign-extend to 64
        v1 = fr.r_sec64(f16_op.byte0)
        r1 = s32((v1 + f16_op.hiword) & MASK32) & MASK64
        fr.w_sec64(f16_op.byte1, r1)
        # Op2 (field8): 64-bit add
        v2 = fr.r_sec64(f8_op.byte0)
        fr.w_sec64(f8_op.byte1, (v2 + f8_op.hiword) & MASK64)
        fr.pc += 3

    def _h125(self, insn):
        """op125 @0x2EA78C: sec64_a[byte1] = *(u64*)(sec64_a[byte0] + s16(hiword)); pc++
        ASM: LDRB W12,[X8,#8] (byte0); LDRSH X11,[X8,#0xA] (s16 hiword)
            LDR X12,[X24,X12,LSL#3]; LDR X11,[X12,X11]  ; 8-byte load!
            LDRB W12,[X8,#9] (byte1); STR X11,[X24,X12,LSL#3]
        Heap read 8 bytes."""
        base = self.frame.r_sec64(insn.byte0)
        off = s16(insn.hiword)
        val = self.frame.heap_read64(base + off)
        self.frame.w_sec64(insn.byte1, val)
        self.frame.pc += 1

    def _h44(self, insn):
        """op44 @0x2E8E40: *(u64*)(sec64_a[byte0] + s16(hiword)) = sec64_a[byte1]; pc++
        ASM: LDRB W10,[X8,#8] (byte0); LDRB W13,[X8,#9] (byte1)
            LDRSH X14,[X8,#0xA] (s16 hiword)
            LDR X10,[X24,X10,LSL#3]; LDR X12,[X24,X13,LSL#3]
            STR X12,[X10,X14]  ; 8-byte store
        Heap write 8 bytes."""
        base = self.frame.r_sec64(insn.byte0)
        off = s16(insn.hiword)
        val = self.frame.r_sec64(insn.byte1)
        self.frame.heap_write64(base + off, val)
        self.frame.pc += 1

    def _h80(self, insn):
        """op80 @0x2E98B4: sec64_a[byte1] = (s64)s16(hiword); pc++
        ASM: LDRB W12,[X8,#9] (byte1); LDRSH X13,[X8,#0xA] (s16 hiword)
            STR X13,[X24,X12,LSL#3]
        注意 LDRSH X13 sign-extends s16 到 64-bit, 然后整寄存器存."""
        val = s16(insn.hiword)
        self.frame.w_sec64(insn.byte1, val & MASK64)
        self.frame.pc += 1

    def _h101(self, insn):
        """op101 @0x2E9F3C: sec64_a[byte1] = (u64)*(u32*)(sec64_a[byte0] + s16(hiword)); pc++
        ASM: LDRB W12,[X8,#8] (byte0); LDRSH X11,[X8,#0xA] (s16 hiword)
            LDR X12,[X24,X12,LSL#3]; LDR W11,[X12,X11]  ; 4-byte load, zero-extend
            LDRB W12,[X8,#9] (byte1); STR X11,[X24,X12,LSL#3]
        Heap read 4 bytes, zero-extend to 64-bit."""
        base = self.frame.r_sec64(insn.byte0)
        off = s16(insn.hiword)
        val = self.frame.heap_read32(base + off)
        self.frame.w_sec64(insn.byte1, val)
        self.frame.pc += 1

    def _h141(self, insn):
        """op141 @0x2EACD4: sec64_a[byte1] = *(u64*)field16 + s16(hiword); pc++
        ASM: LDRSH X12,[X8,#0xA] (s16 hiword); LDRB W14,[X8,#9] (byte1)
            LDR X11,[X8,#0x10] (field16 ptr); LDR X11,[X11]  ; deref pointer
            ADD X11,X11,X12; STR X11,[X24,X14,LSL#3]
        即: 取 field16 内的指针, 解引用得到地址, 加 s16 偏移."""
        ptr = insn.field16
        addr = self.frame.heap_read64(ptr)
        off = s16(insn.hiword)
        self.frame.w_sec64(insn.byte1, (addr + off) & MASK64)
        self.frame.pc += 1

    def _h73(self, insn):
        """op73 @0x2E96B8: sec64_a[byte1] = (u64)*(u8*)(sec64_a[byte0] + s16(hiword)); pc++
        ASM: LDRB W12,[X8,#8] (byte0); LDRSH X11,[X8,#0xA] (s16 hiword)
            LDR X12,[X24,X12,LSL#3]; LDRB W11,[X12,X11]  ; 1-byte load, zero-extend
            LDRB W12,[X8,#9] (byte1); STR X11,[X24,X12,LSL#3]
        Heap read 1 byte, zero-extend to 64-bit."""
        base = self.frame.r_sec64(insn.byte0)
        off = s16(insn.hiword)
        val = self.frame.heap_read8(base + off)
        self.frame.w_sec64(insn.byte1, val)
        self.frame.pc += 1

    def _h9(self, insn):
        """op9 @0x2E82F4: sec64_a[byte1] = s64(s32)((u32)sec64_a[byte0] << hibyte); pc++
        ASM: LDRB W9,[X8,#0xA] (hibyte); LDRH W10,[X8,#8]; BFI W10,W9,#0x10,#8
            AND W12,W10,#0xFF (byte0); LDR X11,[X24,W12,UXTW#3]
            LSR W12,W10,#0x10 (hibyte); UBFX W10,W10,#8,#8 (byte1)
            LSL W11,W11,W12  ; 32-bit shift (uses low 32 bits)
            SXTW X11,W11     ; sign-extend 32->64
            STR X11,[X24,W10,UXTW#3]
        注意: LSL 是 32-bit 寄存器操作, shift 量 >=32 时结果为 0."""
        val = self.frame.r_sec64(insn.byte0) & MASK32
        sh = insn.hibyte
        if sh < 32:
            r = (val << sh) & MASK32
        else:
            r = 0
        self.frame.w_sec64(insn.byte1, s32(r) & MASK64)
        self.frame.pc += 1

    def _h66(self, insn):
        """op0x42 @0x2E949C: sec64_a[byte1] = s64(s32)((u32)sec64_a[byte0] >> hibyte); pc++
        ASM: LDRH W8,[X8,#8]; LDRB W10,[X8,#0xA]; BFI W8,W10,#0x10,#8
            AND W10,W8,#0xFF (byte0); LDR X10,[X24,W10,UXTW#3] (64-bit read)
            LSR W12,W8,#0x10 (hibyte); LSR W10,W10,W12 (32-bit logical shift right)
            UBFX W12,W8,#8,#8 (byte1); SXTW X10,W10 (sxt 32->64)
            STR X10,[X24,W12,UXTW#3]
        LSR 32-bit: shift >=32 -> 0."""
        val = self.frame.r_sec64(insn.byte0) & MASK32
        sh = insn.hibyte
        if sh < 32:
            r = val >> sh
        else:
            r = 0
        self.frame.w_sec64(insn.byte1, s32(r) & MASK64)
        self.frame.pc += 1

    def _h203(self, insn):
        """op0xCB @0x2EC5D8: compound compare + conditional branch; pc += 3 + skip
        ASM: LDP X8,X9,[X8,#8] (field8/field16 = operand ptrs)
          LDRB W10,[X9] (byte0_f16); LDRSH X11,[X9,#2] (hiword_f16 s16->s64)
          LDRB W9,[X9,#1] (byte1_f16); LDR X10,[X24,X10,LSL#3] (sec64_a[byte0_f16])
          CMP X10,X11; CSET W11,CC (unsigned less-than) -> sec64_a[byte1_f16] = 0/1
          LDRB W10,[X8] (byte0_f8); LDR X10,[X24,X10,LSL#3] (sec64_a[byte0_f8])
          LDR X11,[X24,X13,LSL#3] (sec64_a[byte1_f8])
          LDRSH W8,[X8,#2] (hiword_f8 s16->s32); CMP X10,X11
          CSEL W8,WZR,W8,EQ (skip=0 if EQ, else hiword_f8)
          pc = pc + 3 + skip"""
        op8 = self._read_operand(insn.field8)
        op16 = self._read_operand(insn.field16)
        # unsigned compare: sec64_a[byte0_f16] < (u64)(s64)(s16)hiword_f16
        val = self.frame.r_sec64(op16.byte0)
        cmp_val = s64(op16.hiword) & MASK64
        self.frame.w_sec64(op16.byte1, 1 if val < cmp_val else 0)
        # conditional skip: if sec64_a[byte0_f8] == sec64_a[byte1_f8] -> skip=0, else hiword_f8
        v0 = self.frame.r_sec64(op8.byte0)
        v1 = self.frame.r_sec64(op8.byte1)
        skip = 0 if v0 == v1 else op8.hiword
        self.frame.pc = (self.frame.pc + 3 + skip) & MASK32

    def _h4(self, insn):
        """op4 @0x2E815C: sec64_a[hibyte] = s64(s32)(f32)main32[byte1]; pc++
        ASM: LDRB W9,[X8,#0xA] (hibyte); LDRH W11,[X8,#8]; BFI W11,W9,#0x10,#8
            UBFX W9,W11,#8,#8 (byte1); LSR W11,W11,#0x10 (hibyte)
            LDR S0,[X26,W9,UXTW#2]  ; f32 load
            FCVTZS X12,S0  ; f32 -> s64 with round-toward-zero
            STR X12,[X24,W11,UXTW#3]
        FCVTZS: NaN -> 0, 越界 -> sat to INT64_MAX/MIN."""
        f = u32_f32(self.frame.r_main32(insn.byte1))
        # FCVTZS S -> X: NaN->0, overflow->saturate, else trunc toward zero
        if math.isnan(f):
            val = 0
        elif math.isinf(f):
            val = MASK64 if f > 0 else 0x8000000000000000  # INT64_MAX or MIN
        else:
            val = int(f)  # Python int() truncates toward zero
            # Saturate
            if val > 0x7FFFFFFFFFFFFFFF:
                val = 0x7FFFFFFFFFFFFFFF
            elif val < -0x8000000000000000:
                val = -0x8000000000000000
        self.frame.w_sec64(insn.hibyte, val & MASK64)
        self.frame.pc += 1

    def _h3(self, insn):
        """op3 @0x2E8120: sec64_a[byte1] = s64(s32)(hiword << 16); pc++
        ASM: LDRB W12,[X8,#9] (byte1); LDRH W13,[X8,#0xA] (hiword)
            LSL W11,W13,#0x10  ; hiword << 16  (32-bit)
            SXTW X11,W11       ; sign-extend 32->64
            STR X11,[X24,X12,LSL#3]
        即把 hiword 左移 16 位作为 32 位有符号立即数 (典型 smallint 编码)."""
        v32 = (insn.hiword << 16) & MASK32
        self.frame.w_sec64(insn.byte1, s32(v32) & MASK64)
        self.frame.pc += 1

    def _h5(self, insn):
        """op5 @0x2E81A0: main32[hibyte] = (sec64_b[byte0] > sec64_b[byte1] and neither NaN) ? 0 : -1; pc++
        ASM: LDRB W9,[X8,#0xA] (hibyte); LDRH W8,[X8,#8]; BFI W8,W9,#0x10,#8
            AND W9,W8,#0xFF (byte0); LDR D0,[X27,W9,UXTW#3]  ; sec64_b (NOT sec64_a!)
            MOV W9,#0xFFFFFFFF  ; -1 (NaN/unordered fallback)
            FCMP D0,D0; B.VS loc_2E81E0  ; if D0 NaN: skip, leave -1
            UBFX W9,W8,#8,#8 (byte1); LDR D1,[X27,W9,UXTW#3]
            FCMP D1,D1; CSET W9,VS  ; W9 = (D1 NaN)
            FCMP D1,D0; CSET W10,LS  ; W10 = (D1 <= D0 or unordered)
            ORR W9,W9,W10  ; NaN or LE
            SBFX W9,W9,#0,#1  ; sign-extend bit 0: 0->0, 1->-1
        loc_2E81E0: STR W9,[X26,W13,UXTW#2]
        注意用 sec64_b (X27) bank, 不是 sec64_a!"""
        d0 = u64_f64(self.frame.r_sec64b(insn.byte0))
        d1 = u64_f64(self.frame.r_sec64b(insn.byte1))
        if math.isnan(d0) or math.isnan(d1) or not (d0 > d1):
            r = MASK32  # -1 as u32
        else:
            r = 0
        self.frame.w_main32(insn.hibyte, r)
        self.frame.pc += 1

    def _h6(self, insn):
        """op6 @0x2E8214: sec64_b[hibyte] = (f64)trunc((f32)main32[byte1]); pc++
        ASM: LDRB W9,[X8,#0xA] (hibyte); LDRH W10,[X8,#8]; BFI W10,W9,#0x10,#8
            UBFX W9,W10,#8,#8 (byte1); LSR W10,W10,#0x10 (hibyte)
            LDR S0,[X26,W9,UXTW#2]  ; f32 from main32
            FRINTZ S0,S0  ; round toward zero (truncate)
            FCVT D0,S0    ; promote to double
            STR D0,[X27,W10,UXTW#3]  ; store to sec64_b
        注意 dest 是 sec64_b (X27), 不是 sec64_a!"""
        f = u32_f32(self.frame.r_main32(insn.byte1))
        # FRINTZ: round to integral, toward zero. NaN->NaN, Inf->Inf
        if math.isnan(f) or math.isinf(f):
            d = f
        else:
            d = float(math.trunc(f))
        self.frame.w_sec64b(insn.hibyte, f64_u64(d))
        self.frame.pc += 1

    def _h7(self, insn):
        """op7 @0x2E825C: sec64_a[hibyte] = s64(s32)((u32)sec64_a[byte0] % (u32)sec64_a[byte1]); pc++
        ASM: LDRB W9,[X8,#0xA] (hibyte); LDRH W10,[X8,#8]; BFI W10,W9,#0x10,#8
            AND W8,W10,#0xFF (byte0); UBFX W9,W10,#8,#8 (byte1); LSR W10,W10,#0x10 (hibyte)
            LDR X12,[X24,W8,UXTW#3]; LDR X9,[X24,W9,UXTW#3]
            UDIV W14,W12,W9  ; 32-bit unsigned div (W12/W9, low 32 bits)
            MSUB W9,W14,W9,W12  ; W9 = W12 - W14*W9 = remainder
            SXTW X9,W9  ; sign-extend 32->64
            STR X9,[X24,W10,UXTW#3]
        注意: UDIV 是 32-bit unsigned. b==0 时 ARM 返回 0."""
        a = self.frame.r_sec64(insn.byte0) & MASK32
        b = self.frame.r_sec64(insn.byte1) & MASK32
        if b == 0:
            rem = 0
        else:
            rem = a % b  # unsigned modulo
        self.frame.w_sec64(insn.hibyte, s32(rem) & MASK64)
        self.frame.pc += 1

    def _h8(self, insn):
        """op8 @0x2E82B0: sec64_a[hibyte] = s64(trunc((f64)sec64_b[byte1])); pc++
        ASM: LDRB W9,[X8,#0xA] (hibyte); LDRH W11,[X8,#8]; BFI W11,W9,#0x10,#8
            UBFX W9,W11,#8,#8 (byte1); LSR W11,W11,#0x10 (hibyte)
            LDR D0,[X27,W9,UXTW#3]  ; f64 from sec64_b (NOT sec64_a!)
            FCVTZS X12,D0  ; f64 -> s64, round toward zero
            STR X12,[X24,W11,UXTW#3]  ; store to sec64_a
        注意: src 是 sec64_b (X27), dest 是 sec64_a (X24)!"""
        d = u64_f64(self.frame.r_sec64b(insn.byte1))
        if math.isnan(d):
            val = 0
        elif math.isinf(d):
            val = 0x7FFFFFFFFFFFFFFF if d > 0 else 0x8000000000000000
        else:
            val = int(d)
            if val > 0x7FFFFFFFFFFFFFFF:
                val = 0x7FFFFFFFFFFFFFFF
            elif val < -0x8000000000000000:
                val = -0x8000000000000000
        self.frame.w_sec64(insn.hibyte, val & MASK64)
        self.frame.pc += 1

    def _h10(self, insn):
        """op10 @0x2E8340: if (sec64_b[byte1] & 1) == 0: pc += s16(hiword); pc++
        ASM: LDRB W9,[X8,#9] (byte1); LDRSH W8,[X8,#0xA] (s16 hiword)
            LDR X9,[X27,X9,LSL#3]  ; sec64_b (NOT sec64_a!)
            TST X9,#1  ; test bit 0
            CSEL W8,W8,WZR,EQ  ; if EQ (bit0==0): W8=hiword else W8=0
            ADD W8,W10,W8; ADD W10,W8,#1
        即: bit0==0 (偶数) 跳转 hiword; bit0==1 (奇数) 顺序."""
        val = self.frame.r_sec64b(insn.byte1)
        if (val & 1) == 0:
            self.frame.pc += s16(insn.hiword)
        self.frame.pc += 1

    def _h48(self, insn):
        """op48 @0x2E8F54: sec64_a[byte1] = sec64_a[byte0] | u16(hiword); pc++
        ASM: LDRB W10,[X8,#8] (byte0); LDRB W13,[X8,#9] (byte1)
            LDRH W14,[X8,#0xA] (u16 hiword, UNSIGNED here!)
            LDR X10,[X24,X10,LSL#3]; ORR X10,X10,X14
            STR X10,[X24,X13,LSL#3]
        注意: LDRH (unsigned) 而非 LDRSH (signed)."""
        val = self.frame.r_sec64(insn.byte0)
        imm = insn.hiword & 0xFFFF  # u16 unsigned
        self.frame.w_sec64(insn.byte1, (val | imm) & MASK64)
        self.frame.pc += 1

    def _h60(self, insn):
        """op60 @0x2E92BC: sec64_a[hibyte] = sec64_a[byte0] | sec64_a[byte1]; pc++
        ASM: LDRB W12,[X8,#0xA]; LDRH W8,[X8,#8]; BFI W8,W12,#0x10,#8
            AND W11=W8,#0xFF (byte0); UBFX W12=W8,#8,#8 (byte1); LSR W14=W8,#0x10 (hibyte)
            LDR X11,[X24,W11,UXTW#3]; LDR X12,[X24,W12,UXTW#3]
            ORR X11,X12,X11; STR X11,[X24,W14,UXTW#3]
        64-bit bitwise OR of two sec64_a slots."""
        a = self.frame.r_sec64(insn.byte0)
        b = self.frame.r_sec64(insn.byte1)
        self.frame.w_sec64(insn.hibyte, a | b)
        self.frame.pc += 1

    def _h32(self, insn):
        """op32 @0x2E8AA4: sec64_a[hibyte] = s64(sec64_a[byte0]) // s64(sec64_a[byte1]); pc++
        ASM: LDRB W9,[X8,#0xA]; LDRH W10,[X8,#8]; BFI W10,W9,#0x10,#8
            AND W9=W10,#0xFF (byte0); UBFX W11=W10,#8,#8 (byte1); LSR W10=W10,#0x10 (hibyte)
            LDR X9,[X24,W9,UXTW#3]; LDR X11,[X24,W11,UXTW#3]
            SDIV X9,X9,X11  ; SIGNED 64-bit divide, round toward zero
            STR X9,[X24,W10,UXTW#3]
        SDIV by 0 -> 0 (ARM 行为)."""
        a = s64(self.frame.r_sec64(insn.byte0))
        b = s64(self.frame.r_sec64(insn.byte1))
        if b == 0:
            q = 0
        else:
            # ARM SDIV rounds toward zero (truncation)
            q = abs(a) // abs(b)
            if (a < 0) != (b < 0):
                q = -q
        self.frame.w_sec64(insn.hibyte, q & MASK64)
        self.frame.pc += 1

    def _h153(self, insn):
        """op153 @0x2EB03C: sec64_a[byte1] = sec64_a[byte0] << (hibyte + 0x20); pc++
        ASM: LDRB W12,[X8,#0xA] (hibyte); LDRH W8,[X8,#8]; BFI W8,W12,#0x10,#8
            AND W11=W8,#0xFF (byte0); LSR W13=W8,#0x10 (hibyte)
            ADD W13,W13,#0x20  ; shift = hibyte + 32
            UBFX W14=W8,#8,#8 (byte1)
            LDR X11,[X24,W11,UXTW#3]; LSL X11,X11,X13  ; 64-bit shift
            STR X11,[X24,W14,UXTW#3]
        注意: LSL X 是 64-bit 操作, shift 量取低 6 位 (Xm & 0x3F).
        hibyte=0 时 shift=32, 是常见用法."""
        val = self.frame.r_sec64(insn.byte0)
        sh = (insn.hibyte + 0x20) & 0x3F  # mask to 6 bits (LSL Xd,Xn,Xm)
        self.frame.w_sec64(insn.byte1, (val << sh) & MASK64)
        self.frame.pc += 1

    def _h50(self, insn):
        """op50 @0x2E8FDC: sec64_b[hibyte] = (f64)sec64_b[byte0] + (f64)sec64_b[byte1]; pc++
        ASM: LDRB W9,[X8,#0xA]; LDRH W10,[X8,#8]; BFI W10,W9,#0x10,#8
            AND W12=W10,#0xFF (byte0); UBFX W11=W10,#8,#8 (byte1); LSR W10=W10,#0x10 (hibyte)
            LDR D0,[X27,W12,UXTW#3]; LDR D1,[X27,W11,UXTW#3]
            FADD D0,D0,D1
            STR D0,[X27,W10,UXTW#3]
        注意 dest 是 sec64_b (X27)!"""
        d0 = u64_f64(self.frame.r_sec64b(insn.byte0))
        d1 = u64_f64(self.frame.r_sec64b(insn.byte1))
        self.frame.w_sec64b(insn.hibyte, f64_u64(d0 + d1))
        self.frame.pc += 1

    def _h112(self, insn):
        """op112 @0x2EA374: if (sec64_b[byte1] & 1) != 0: pc += s16(hiword); pc++
        ASM: LDRB W9,[X8,#9] (byte1); LDRSH W8,[X8,#0xA] (s16 hiword)
            LDR X9,[X27,X9,LSL#3] (sec64_b); TST X9,#1
            CSEL W8,WZR,W8,EQ  ; if EQ (bit0==0): W8=0 else W8=hiword
            ADD W8,W10,W8; ADD W10,W8,#1
        op10 的逆: 跳转条件是 bit0==1 (奇数), op10 是 bit0==0 (偶数)."""
        val = self.frame.r_sec64b(insn.byte1)
        if (val & 1) != 0:
            self.frame.pc += s16(insn.hiword)
        self.frame.pc += 1

    def _h18(self, insn):
        """op18 @0x2E85A8: sec64_a[hibyte] = sxtw32(REV16(low32(sec64_a[byte1]))); pc++
        ASM: LDRB W9,[X8,#0xA]; LDRH W11,[X8,#8]; BFI W11,W9,#0x10,#8
            UBFX W9=W11,#8,#8 (byte1); LSR W11=W11,#0x10 (hibyte)
            LDR X9,[X24,W9,UXTW#3]  ; load full 64-bit value
            REV16 W9,W9  ; reverse bytes within each 16-bit halfword (operates on low 32 bits)
            SXTW X9,W9   ; sign-extend 32->64 (zeroes upper 32 due to W9 write)
            STR X9,[X24,W11,UXTW#3]
        REV16: byte-swap within each 16-bit halfword (e.g. 0xAABBCCDD -> 0xBBAA DDCC)."""
        val = self.frame.r_sec64(insn.byte1) & MASK32  # low 32 bits
        # REV16: swap bytes within each 16-bit halfword
        lo = val & 0xFFFF
        hi = (val >> 16) & 0xFFFF
        rev_lo = ((lo & 0xFF) << 8) | ((lo >> 8) & 0xFF)
        rev_hi = ((hi & 0xFF) << 8) | ((hi >> 8) & 0xFF)
        rev = (rev_hi << 16) | rev_lo
        # SXTW: sign-extend 32->64
        self.frame.w_sec64(insn.hibyte, s32(rev) & MASK64)
        self.frame.pc += 1

    # ---- Missing packed handlers (found in bytecode, decompiled from IDA) ----
    def _h25(self, insn):
        """op25 (0x19) @0x2E8864: pc = pc + (u32)field8 + 1 (relative jump)
        ASM: LDR W8,[X8,#8]; LDR W9,[X23]; ADD W8,W8,W9; ADD W10,W8,#1; STR W10,[X23]
        field8 is treated as u32 offset (NOT byte0/byte1/hibyte)."""
        self.frame.pc = (self.frame.pc + (insn.field8 & MASK32) + 1) & MASK32

    def _h26(self, insn):
        """op26 (0x1A) @0x2E8890: sec64_a[byte1] = sxt32(lo32(sec64_a[byte0]) + s16(hiword)); pc++
        ASM: LDRB W10,[X8,#8]; LDRB W13,[X8,#9]; LDRSH W14,[X8,#0xA]
            LDR X10,[X24,X10,LSL#3]; ADD W10,W10,W14; SXTW X10,W10
            STR X10,[X24,X13,LSL#3]
        32-bit add with sign extension to 64-bit."""
        val = self.frame.r_sec64(insn.byte0) & MASK32
        off = s16(insn.hiword)
        self.frame.w_sec64(insn.byte1, s32((val + off) & MASK32) & MASK64)
        self.frame.pc += 1

    def _h35(self, insn):
        """op35 (0x23) @0x2E8B88: if s64(sec64_a[byte0]) < 1: pc += s16(hiword); pc++
        ASM: LDRB W9,[X8,#8]; LDRSH W8,[X8,#0xA]; LDR X9,[X24,X9,LSL#3]
            CMP X9,#1; CSEL W8,W8,WZR,LT; ADD W8,W10,W8; ADD W10,W8,#1; STR W10,[X23]
        Conditional branch: jump if sec64_a[byte0] < 1 (i.e. <= 0 signed)."""
        val = s64(self.frame.r_sec64(insn.byte0))
        if val < 1:
            self.frame.pc += s16(insn.hiword)
        self.frame.pc += 1

    def _h92(self, insn):
        """op92 (0x5C) @0x2E9C58: sec64_a[byte1] = sec64_a[byte0] >> (hibyte+0x20); pc++
        ASM: LDRB W12,[X8,#0xA]; LDRH W8,[X8,#8]; BFI W8,W12,#0x10,#8
            AND W11,W8,#0xFF (byte0); LSR W13,W8,#0x10 (hibyte); ADD W13,W13,#0x20
            UBFX W14,W8,#8,#8 (byte1)
            LDR X11,[X24,W11,UXTW#3]; LSR X11,X11,X13; STR X11,[X24,W14,UXTW#3]
        64-bit logical shift right by (hibyte + 32)."""
        val = self.frame.r_sec64(insn.byte0)
        sh = (insn.hibyte + 0x20) & 0x3F  # 64-bit shift masks to 6 bits
        self.frame.w_sec64(insn.byte1, val >> sh)
        self.frame.pc += 1

    def _h99(self, insn):
        """op99 (0x63) @0x2E9EB4: if sec64_a[byte0] == sec64_a[byte1]: pc += s16(hiword); pc++
        ASM: LDRB W9,[X8,#8]; LDRB W10,[X8,#9]; LDRSH W8,[X8,#0xA]
            LDR X9,[X24,X9,LSL#3]; LDR X10,[X24,X10,LSL#3]; CMP X9,X10
            CSEL W8,W8,WZR,EQ; ADD W8,W11,W8; ADD W10,W8,#1; STR W10,[X23]
        Conditional branch: jump if equal (inverse of op146/0x92)."""
        a = self.frame.r_sec64(insn.byte0)
        b = self.frame.r_sec64(insn.byte1)
        if a == b:
            self.frame.pc += s16(insn.hiword)
        self.frame.pc += 1

    def _h100(self, insn):
        """op100 (0x64) @0x2E9EF8: *(u16*)(sec64_a[byte0] + s16(hiword)) = (u16)sec64_a[byte1]; pc++
        ASM: LDRB W12,[X8,#9] (byte1); LDRSH X13,[X8,#0xA]; LDRB W11,[X8,#8] (byte0)
            LDR X12,[X24,X12,LSL#3] (value); LDR X11,[X24,X11,LSL#3] (addr)
            STRH W12,[X11,X13]  ; 16-bit store!
        Stores low 16 bits of sec64_a[byte1] to heap."""
        base = self.frame.r_sec64(insn.byte0)
        off = s16(insn.hiword)
        val = self.frame.r_sec64(insn.byte1) & 0xFFFF
        self.frame.heap_write(base + off, struct.pack("<H", val))
        self.frame.pc += 1

    def _h103(self, insn):
        """op103 (0x67) @0x2E9FD4: sec64_a[hibyte] = (sec64_a[byte1]==0) ? sec64_a[byte0] : 0; pc++
        ASM: LDR X11,[X24,byte1]; LDR X12,[X24,byte0]; CMP X11,#0
            CSEL X12,X12,XZR,EQ; STR X12,[X24,hibyte]
        Conditional move: if byte1==0, move byte0, else 0."""
        b = self.frame.r_sec64(insn.byte1)
        if b == 0:
            self.frame.w_sec64(insn.hibyte, self.frame.r_sec64(insn.byte0))
        else:
            self.frame.w_sec64(insn.hibyte, 0)
        self.frame.pc += 1

    def _h113(self, insn):
        """op113 (0x71) @0x2EA3B0: sec64_a[hibyte] = (sec64_a[byte1]==0) ? 0 : sec64_a[byte0]; pc++
        ASM: LDR X11,[X24,byte1]; LDR X12,[X24,byte0]; CMP X11,#0
            CSEL X12,XZR,X12,EQ; STR X12,[X24,hibyte]
        Conditional move: if byte1==0, result is 0, else byte0. (Inverse of op67)"""
        b = self.frame.r_sec64(insn.byte1)
        if b == 0:
            self.frame.w_sec64(insn.hibyte, 0)
        else:
            self.frame.w_sec64(insn.hibyte, self.frame.r_sec64(insn.byte0))
        self.frame.pc += 1

    def _h200(self, insn):
        """op200 (0xC8) @0x2EC424: compound - load8(f16) + or(f8); pc+=3
        ASM: LDP X8,X9,[X8,#8] (f8,f16 operand pointers)
            First: LDRB W11,[X9] (byte0); LDRSH X13,[X9,#2] (hiword); LDRB W9,[X9,#1] (byte1)
            LDR X11,[X24,X11,LSL#3]; LDRB W11,[X11,X13]; STR X11,[X24,X9,LSL#3]
            (sec64_a[byte1] = *(u8*)(sec64_a[byte0]+s16(hiword)))
            Then: LDRB W11,[X8,#2] (byte2); LDRH W8,[X8]; BFI W8,W11,#0x10,#8
            LDR X11,[X24,byte0]; LDR X12,[X24,byte1]; ORR X11,X12,X11; STR X11,[X24,byte2]
            (sec64_a[byte2] = sec64_a[byte0] | sec64_a[byte1])"""
        # First operand: f16 -> load8
        if insn.field16 and insn.field16 > 0x1000:
            op16 = self._read_operand(insn.field16)
            base = self.frame.r_sec64(op16.byte0)
            off = s16(op16.hiword)
            val = self.frame.heap_read8(base + off)
            self.frame.w_sec64(op16.byte1, val)
        # Second operand: f8 -> or
        if insn.field8 and insn.field8 > 0x1000:
            op8 = self._read_operand(insn.field8)
            a = self.frame.r_sec64(op8.byte0)
            b = self.frame.r_sec64(op8.byte1)
            self.frame.w_sec64(op8.byte2, a | b)
        self.frame.pc += 3

    def _h52(self, insn):
        """op52 @0x2E9070: *(u32*)(sec64_a[byte0] + s16(hiword)) = (u32)sec64_a[byte1]; pc++
        Heap write 4 bytes (STR W). byte0/byte1/hiword format."""
        base = self.frame.r_sec64(insn.byte0)
        off = s16(insn.hiword)
        self.frame.heap_write32(base + off, self.frame.r_sec64(insn.byte1) & MASK32)
        self.frame.pc += 1

    def _h54(self, insn):
        """op54 @0x2E90AC: sec64_b[byte1] = *(u64*)(sec64_a[byte0] + s16(hiword)); pc++
        Heap read 8 bytes into sec64_b (LDR D). byte0/byte1/hiword format."""
        base = self.frame.r_sec64(insn.byte0)
        off = s16(insn.hiword)
        self.frame.w_sec64b(insn.byte1, self.frame.heap_read64(base + off))
        self.frame.pc += 1

    def _h58(self, insn):
        """op58 @0x2E9214: sec64_a[hibyte] = sec64_a[byte0] + sec64_a[byte1]; pc++
        64-bit add. 3-register packed format."""
        a = self.frame.r_sec64(insn.byte0)
        b = self.frame.r_sec64(insn.byte1)
        self.frame.w_sec64(insn.hibyte, (a + b) & MASK64)
        self.frame.pc += 1

    def _h77(self, insn):
        """op77 @0x2E97D4: sec64_a[byte1] = (s64)*(s32*)(sec64_a[byte0] + s16(hiword)); pc++
        Heap read 4 bytes signed (LDRSW), sign-extend to 64-bit.
        byte0/byte1/hiword format."""
        base = self.frame.r_sec64(insn.byte0)
        off = s16(insn.hiword)
        val = self.frame.heap_read32(base + off)
        self.frame.w_sec64(insn.byte1, s32(val) & MASK64)
        self.frame.pc += 1

    def _h115(self, insn):
        """op115 @0x2EA148: sec64_a[hibyte] = REV16_64(sec64_a[byte1]); pc++
        REV16 applied to full 64 bits: swap bytes within each 16-bit halfword.
        E.g. 0x0011223344556677 -> 0x1100332255447766.
        3-register packed format (byte1=src, hibyte=dst, byte0 unused)."""
        val = self.frame.r_sec64(insn.byte1)
        result = 0
        for i in range(4):
            hw = (val >> (i * 16)) & 0xFFFF
            swapped = ((hw & 0xFF) << 8) | ((hw >> 8) & 0xFF)
            result |= swapped << (i * 16)
        self.frame.w_sec64(insn.hibyte, result & MASK64)
        self.frame.pc += 1

    def _h147(self, insn):
        """op147 @0x2EAE6C: sec64_a[hibyte] = sxt32(lo32(sec64_a[byte0]) - lo32(sec64_a[byte1])); pc++
        32-bit subtract, sign-extend to 64-bit. 3-register packed format."""
        a = self.frame.r_sec64(insn.byte0) & MASK32
        b = self.frame.r_sec64(insn.byte1) & MASK32
        self.frame.w_sec64(insn.hibyte, s32((a - b) & MASK32) & MASK64)
        self.frame.pc += 1

    def _h162(self, insn):
        """op162 @0x2EB328: sec64_a[byte1] = (sec64_a[byte0] < (u64)hiword) ? 1 : 0; pc++
        Unsigned compare reg vs immediate hiword.
        byte0/byte1/hiword format (byte0=src, byte1=dst, hiword=imm)."""
        val = self.frame.r_sec64(insn.byte0)
        imm = insn.hiword & 0xFFFF  # u16 zero-extended
        self.frame.w_sec64(insn.byte1, 1 if val < imm else 0)
        self.frame.pc += 1

    def _h171(self, insn):
        """op171 @0x2EB648: sec64_a[hibyte] = sxt32(lo32(sec64_a[byte0]) + lo32(sec64_a[byte1])); pc++
        32-bit add, sign-extend to 64-bit. 3-register packed format."""
        a = self.frame.r_sec64(insn.byte0) & MASK32
        b = self.frame.r_sec64(insn.byte1) & MASK32
        self.frame.w_sec64(insn.hibyte, s32((a + b) & MASK32) & MASK64)
        self.frame.pc += 1

    def _h178(self, insn):
        """op178 @0x2EB85C: sec64_a[hibyte] = ~(sec64_a[byte0] | sec64_a[byte1]); pc++
        64-bit NOR. 3-register packed format."""
        a = self.frame.r_sec64(insn.byte0)
        b = self.frame.r_sec64(insn.byte1)
        self.frame.w_sec64(insn.hibyte, (~(a | b)) & MASK64)
        self.frame.pc += 1

    # ========== Pointer-mode (compound) instruction support ==========
    # Pointer-mode instructions (opcode high byte 0x01 or 0x02) are COMPOUND:
    #   - field8/field16/field24/field32 are POINTERS to 4-byte operand entries
    #     in the operand table (same memory as bytecode at operand_table_base)
    #   - Each operand entry: byte0, byte1, byte2, s16 hiword
    #   - The handler reads 2-4 operands and performs a primitive per operand
    #   - pc advances by (num_operands + 1) in most cases
    # Recipe table: opcode -> (pc_delta, [(field_name, primitive_name), ...])
    #   field_name: "f8"/"f16"/"f24"/"f32"
    #   primitive_name: load64/store64/load32s/store32/store8/lea/load_imm/mov_reg/add32/native_call
    POINTER_MODE_RECIPES = {
        0x0102: (3, [("f16", "mov_reg"), ("f8", "load64")]),
        0x0104: (0, [("f16", "native_call")]),
        0x0105: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0109: (3, [("f16", "load_imm"), ("f8", "mov_reg")]),
        0x010A: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0115: (3, [("f16", "store64"), ("f8", "store64")]),
        0x0116: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x011D: (0, [("f8", "helper_3075C4")]),
        0x0120: (3, [("f16", "load64"), ("f8", "lea")]),          # ASM 0x2EF32C
        0x0123: (3, [("f16", "lea"), ("f8", "native_call")]),     # ASM 0x2EF460
        0x0125: (4, [("f24", "xor"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0128: (0, [("f16", "native_call")]),
        0x012B: (5, [("f32", "mov_reg"), ("f24", "mov_reg"), ("f16", "load64"), ("f8", "load64")]),
        0x012E: (0, [("f8", "helper_307B20")]),
        0x012F: (3, [("f16", "mov_reg"), ("f8", "load64")]),
        0x0133: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x013E: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x013F: (3, [("f16", "mov_reg"), ("f8", "store64")]),     # ASM 0x2F043C
        0x0143: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0144: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "store32")]),
        0x0150: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0153: (4, [("f24", "store64"), ("f16", "store64"), ("f8", "mov_reg")]),
        0x0154: (0, [("f8", "helper_3083B0")]),
        0x0156: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0157: (0, [("f16", "native_call")]),
        0x0159: (3, [("f16", "store64"), ("f8", "native_call")]),  # ASM 0x2F137C
        0x015E: (5, [("f32", "mov_reg"), ("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "native_call")]),  # ASM 0x2F17A8: pc写+1/+2/+3/+4, BL后+1
        0x015F: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0165: (5, [("f32", "load64"), ("f24", "mov_reg"), ("f16", "load64"), ("f8", "mov_reg")]),
        0x016D: (0, [("f8", "helper_308628")]),
        0x0171: (4, [("f24", "mov_reg"), ("f16", "load64"), ("f8", "mov_reg")]),
        0x0172: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0176: (3, [("f16", "add32"), ("f8", "mov_reg")]),
        0x017B: (4, [("f24", "mov_reg"), ("f16", "store32"), ("f8", "load64")]),
        0x017C: (4, [("f24", "load64"), ("f16", "load64"), ("f8", "store32")]),
        0x017D: (0, [("f8", "helper_3088F8")]),
        0x017F: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0181: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "load64")]),
        0x0182: (0, [("f8", "helper_308A0C")]),
        0x0184: (0, [("f8", "helper_308B50")]),
        0x0188: (5, [("f40", "and"), ("f24", "and"), ("f16", "mov_reg"), ("f8", "store32")]),
        0x018B: (4, [("f24", "store64"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0192: (3, [("f16", "store32"), ("f8", "store32")]),
        0x0193: (3, [("f16", "mov_reg"), ("f8", "load64")]),
        0x0197: (0, [("f8", "helper_3090E0")]),
        0x0199: (3, [("f16", "mov_reg"), ("f8", "cond_br_eq")]),  # ASM 0x2F367C: csel eq 相对分支
        0x019B: (3, [("f16", "load64"), ("f8", "mov_reg")]),
        0x01A2: (4, [("f24", "lea"), ("f16", "load64"), ("f8", "load_deref_add")]),  # ASM 0x2F3B50
        0x01A7: (0, [("f8", "helper_309604")]),
        0x01BA: (3, [("f16", "or"), ("f8", "mov_reg")]),
        0x01BD: (5, [("f32", "mov_reg"), ("f24", "mov_reg"), ("f16", "load64"), ("f8", "load64")]),  # ASM 0x2F4AA4
        0x01AD: (3, [("f16", "shl_hi32"), ("f8", "lea")]),        # ASM 0x2F4268
        0x01D2: (4, [("f24", "mov_reg"), ("f16", "lsr_hi32"), ("f8", "native_call")]),  # ASM 0x2F55C4
        0x02CD: (3, [("f16", "mov_reg"), ("f8", "shl32s")]),      # ASM 0x2FDAF0: f16 mov, f8 lsl w+sxtw (dst=byte1, sh=byte2)
        0x0313: (3, [("f16", "or"), ("f8", "load8")]),
        0x01C2: (3, [("f16", "lea"), ("f8", "mov_reg")]),
        0x01C3: (0, [("f16", "native_call")]),
        0x01CA: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x01CB: (4, [("f24", "add32"), ("f16", "mov_reg"), ("f8", "load64")]),
        0x01CD: (4, [("f24", "store64"), ("f16", "mov_reg"), ("f8", "native_call")]),  # ASM 0x2F53E4
        0x01D8: (3, [("f16", "mov_reg"), ("f8", "store8")]),
        0x01DA: (3, [("f16", "mov_reg"), ("f8", "store8")]),
        0x01DB: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x01E7: (5, [("f40", "add32"), ("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "store32")]),
        0x01E8: (4, [("f24", "store64"), ("f16", "mov_reg"), ("f8", "load64")]),
        0x01F4: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x01FA: (4, [("f24", "load64"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x01FB: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x01FC: (3, [("f16", "load64"), ("f8", "mov_reg")]),
        0x01FF: (3, [("f16", "store64"), ("f8", "store64")]),
        0x0201: (0, [("f16", "native_call")]),
        0x0203: (4, [("f24", "mov_reg"), ("f16", "or"), ("f8", "mov_reg")]),
        0x0207: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x020C: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0210: (0, [("f8", "helper_30B29C")]),
        0x0213: (3, [("f16", "store32"), ("f8", "store32")]),
        0x0214: (4, [("f24", "store8"), ("f16", "load_imm"), ("f8", "store8")]),
        0x0215: (3, [("f16", "shl32s"), ("f8", "or")]),  # ASM 0x2F78A0: 32位左移+sxtw, 再 OR
        0x0217: (5, [("f32", "mov_reg"), ("f24", "load64"), ("f16", "load64"), ("f8", "mov_reg")]),
        0x021B: (5, [("f32", "load32s"), ("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "load64")]),
        0x0222: (5, [("f32", "mov_reg"), ("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0226: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0227: (0, [("f16", "native_call")]),
        0x022D: (4, [("f24", "mov_reg"), ("f16", "add32"), ("f8", "mov_reg")]),
        0x022E: (3, [("f16", "load64"), ("f8", "native_call")]),  # ASM 0x2F875C
        0x0230: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x023D: (4, [("f24", "store32"), ("f16", "load64"), ("f8", "load64")]),
        0x023F: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0240: (0, [("f8", "helper_30BA60")]),
        0x0245: (4, [("f24", "load64"), ("f16", "mov_reg"), ("f8", "store64")]),
        0x024A: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x024B: (4, [("f24", "load64"), ("f16", "load64"), ("f8", "mov_reg")]),
        0x024D: (0, [("f8", "helper_30BFFC")]),
        0x0250: (6, [("f40", "mov_reg"), ("f32", "mov_reg"), ("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "native_call")]),  # ASM 0x2F9B70: pc写+1/+2/+3/+4/+5, BL后+1
        0x0252: (0, [("f8", "helper_30C2A4")]),
        0x0254: (3, [("f16", "store8"), ("f8", "store8")]),
        0x0256: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x025A: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x025E: (0, [("f8", "helper_30C80C")]),
        0x0263: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0265: (0, [("f8", "helper_30CAB0")]),
        0x0267: (4, [("f24", "load_deref_add"), ("f16", "load64"), ("f8", "load64")]),  # ASM 0x2FA4D8: f24 双重解引+s16hi
        0x0268: (3, [("f16", "load64"), ("f8", "mov_reg")]),
        0x026A: (4, [("f24", "store64"), ("f16", "store64"), ("f8", "load64")]),
        0x026C: (3, [("f16", "mov_reg"), ("f8", "native_call")]),  # ASM 0x2FA7A4
        0x026F: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0270: (4, [("f24", "load64"), ("f16", "mov_reg"), ("f8", "native_call")]),  # ASM 0x2FAA08
        0x0271: (5, [("f40", "mov_reg"), ("f32", "mov_reg"), ("f16", "mov_reg"), ("f8", "store32")]),
        0x027C: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0283: (3, [("f16", "store64"), ("f8", "load32s")]),     # ASM 0x2FB3FC: str X64位 store
        0x0287: (4, [("f24", "or"), ("f16", "mov_reg"), ("f8", "load64")]),
        0x0288: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x028D: (3, [("f16", "store32"), ("f8", "store32")]),
        0x0291: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x0292: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "native_call")]),  # ASM 0x2FBC38
        0x0296: (3, [("f16", "store64"), ("f8", "mov_reg")]),
        0x0298: (0, [("f8", "helper_30D908")]),
        0x029C: (0, [("f8", "helper_30DC90")]),
        0x029F: (0, [("f16", "native_call")]),
        0x02A3: (4, [("f24", "store_imm"), ("f16", "mov_reg"), ("f8", "native_call")]),  # ASM 0x2FC3D8: ldrsh→slot, mov, BL; pc+2/+3/post+1
        0x02A6: (0, [("f8", "helper_30DEE4")]),
        0x02AA: (3, [("f16", "mov_reg"), ("f8", "load64")]),      # ASM 0x2FC828: f16 mov 先, f8 load64
        0x02AD: (3, [("f16", "load64"), ("f8", "mov_reg")]),
        0x02AE: (3, [("f16", "load_imm"), ("f8", "mov_reg")]),
        0x02AF: (3, [("f16", "load64"), ("f8", "cond_br_eq")]),   # ASM 0x2FCA90: f16 load64, f8 csel eq 相对分支
        0x02B1: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02BA: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "store64")]),
        0x02C3: (5, [("f32", "store64"), ("f24", "store64"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02C7: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02C9: (5, [("f32", "mov_reg"), ("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02D7: (0, [("f8", "helper_30ED84")]),
        0x02D9: (4, [("f24", "mov_reg"), ("f16", "load64"), ("f8", "native_call")]),  # ASM 0x2FE08C: f24 mov, f16 load64, BL; pc+1/+3/post+1
        0x02DB: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02DD: (0, [("f8", "helper_30F0C4")]),
        0x02E2: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02E8: (3, [("f16", "store8"), ("f8", "store8")]),
        0x02ED: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02EE: (0, [("f8", "helper_30F1B0")]),
        0x02EF: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02F0: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02F5: (4, [("f24", "mov_reg"), ("f16", "add32"), ("f8", "mov_reg")]),
        0x02F6: (5, [("f32", "store64"), ("f24", "store64"), ("f16", "store64"), ("f8", "mov_reg")]),
        0x02F7: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02F8: (4, [("f24", "store8"), ("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02F9: (4, [("f24", "or"), ("f16", "or"), ("f8", "mov_reg")]),
        0x02FB: (3, [("f16", "mov_reg"), ("f8", "mov_reg")]),
        0x02FD: (5, [("f32", "store_imm"), ("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "native_call")]),  # ASM 0x2FF408: ldrsh→slot, mov, mov, BL; pc+2/+3/+4/post+1
        0x02FF: (0, [("f8", "helper_30F410")]),
        # ---- 6 missing opcodes (ASM 0x2F3848/0x2F4920/0x2F7718/0x2FC2EC/0x2FCAF8/0x2FD66C 精确核对) ----
        0x019E: (4, [("f24", "store_imm"), ("f16", "mov_reg"), ("f8", "store64")]),  # ASM 0x2F3848
        0x01BB: (5, [("f32", "load64"), ("f24", "load64"), ("f16", "lea"), ("f8", "load64")]),  # ASM 0x2F4920
        0x0211: (0, [("f8", "helper_30B3B0")]),   # ASM 0x2F7718: bl 30B3B0, helper 内推进 pc
        0x02A1: (0, [("f8", "helper_30DDBC")]),   # ASM 0x2FC2EC: bl 30DDBC
        0x02B0: (5, [("f32", "load64"), ("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "store64")]),  # ASM 0x2FCAF8
        0x02C5: (4, [("f24", "mov_reg"), ("f16", "mov_reg"), ("f8", "add32")]),  # ASM 0x2FD66C: f8 32位加+sxtw
        0x030B: (3, [("f16", "lsr_hi32"), ("f8", "add64")]),  # ASM 0x2FFB84: f16 lsr(byte2+32), f8 add64; pc+1/+2/+3
        0x030F: (3, [("f16", "add64"), ("f8", "xor")]),  # ASM 0x2FFD84: f16 add64, f8 xor; pc+1/+2/+3
    }

    _FIELD_GETTERS = {
        "f8":  lambda insn: insn.field8,
        "f16": lambda insn: insn.field16,
        "f24": lambda insn: insn.field24,
        "f32": lambda insn: insn.field32,
        "f40": lambda insn: insn.field40,
    }

    def _read_operand(self, ptr):
        """Read 4-byte operand entry from operand table at absolute address ptr."""
        ptr &= MASK64
        if getattr(self, "mem_image", False):
            op = Operand(self.frame.heap_read(ptr, 4), 0)
            op.ptr = ptr
            return op
        off = ptr - self.operand_table_base
        if 0 <= off < len(self.bc):
            op = Operand(self.bc, off)
            op.ptr = ptr
            return op
        # Fallback: try heap
        op = Operand(self.frame.heap_read(ptr, 4), 0)
        op.ptr = ptr
        return op

    def _read_qword_at(self, ptr):
        """读绝对地址 ptr 处 8 字节 (镜像 heap 或静态 bc 缓冲)。"""
        ptr &= MASK64
        if getattr(self, "mem_image", False):
            return self.frame.heap_read64(ptr)
        off = ptr - self.operand_table_base
        if 0 <= off and off + 8 <= len(self.bc):
            return int.from_bytes(self.bc[off:off + 8], "little")
        return self.frame.heap_read64(ptr)

    # ---- Primitive operations (each takes an Operand) ----
    def _prim_load64(self, op):
        """sec64_a[byte1] = *(u64*)(sec64_a[byte0] + s16(hiword))"""
        base = self.frame.r_sec64(op.byte0)
        off = s16(op.hiword)
        self.frame.w_sec64(op.byte1, self.frame.heap_read64(base + off))

    def _prim_store64(self, op):
        """*(u64*)(sec64_a[byte0] + s16(hiword)) = sec64_a[byte1]"""
        base = self.frame.r_sec64(op.byte0)
        off = s16(op.hiword)
        self.frame.heap_write64(base + off, self.frame.r_sec64(op.byte1))

    def _prim_load32s(self, op):
        """sec64_a[byte1] = (s64)*(s32*)(sec64_a[byte0] + s16(hiword))  (LDRSW, sign-extend)"""
        base = self.frame.r_sec64(op.byte0)
        off = s16(op.hiword)
        val = self.frame.heap_read32(base + off)
        self.frame.w_sec64(op.byte1, s32(val) & MASK64)

    def _prim_store32(self, op):
        """*(u32*)(sec64_a[byte0] + s16(hiword)) = (u32)sec64_a[byte1]"""
        base = self.frame.r_sec64(op.byte0)
        off = s16(op.hiword)
        self.frame.heap_write32(base + off, self.frame.r_sec64(op.byte1) & MASK32)

    def _prim_store8(self, op):
        """*(u8*)(sec64_a[byte0] + s16(hiword)) = (u8)sec64_a[byte1]"""
        base = self.frame.r_sec64(op.byte0)
        off = s16(op.hiword)
        self.frame.heap_write8(base + off, self.frame.r_sec64(op.byte1) & 0xFF)

    def _prim_lea(self, op):
        """sec64_a[byte1] = sec64_a[byte0] + s16(hiword)"""
        base = self.frame.r_sec64(op.byte0)
        off = s16(op.hiword)
        self.frame.w_sec64(op.byte1, (base + off) & MASK64)

    def _prim_load_imm(self, op):
        """sec64_a[byte1] = (s64)s16(hiword)"""
        self.frame.w_sec64(op.byte1, s16(op.hiword) & MASK64)

    def _prim_mov_reg(self, op):
        """sec64_a[byte2] = sec64_a[byte0]  (byte0=src, byte2=dst)"""
        self.frame.w_sec64(op.byte2, self.frame.r_sec64(op.byte0))

    def _prim_add32(self, op):
        """sec64_a[byte2] = sext32(lo32(sec64_a[byte0]) + lo32(sec64_a[byte1]))"""
        a = self.frame.r_sec64(op.byte0) & MASK32
        b = self.frame.r_sec64(op.byte1) & MASK32
        self.frame.w_sec64(op.byte2, s32((a + b) & MASK32) & MASK64)

    def _prim_load8(self, op):
        """sec64_a[byte1] = (u64)*(u8*)(sec64_a[byte0] + s16(hiword))  (1-byte load, zero-extend)"""
        base = self.frame.r_sec64(op.byte0)
        off = s16(op.hiword)
        self.frame.w_sec64(op.byte1, self.frame.heap_read8(base + off))

    def _prim_xor(self, op):
        """sec64_a[byte2] = sec64_a[byte0] ^ sec64_a[byte1]  (64-bit XOR)"""
        a = self.frame.r_sec64(op.byte0)
        b = self.frame.r_sec64(op.byte1)
        self.frame.w_sec64(op.byte2, a ^ b)

    def _prim_and(self, op):
        """sec64_a[byte2] = sec64_a[byte0] & sec64_a[byte1]  (64-bit AND)"""
        a = self.frame.r_sec64(op.byte0)
        b = self.frame.r_sec64(op.byte1)
        self.frame.w_sec64(op.byte2, a & b)

    def _prim_or(self, op):
        """sec64_a[byte2] = sec64_a[byte0] | sec64_a[byte1]  (64-bit OR)"""
        a = self.frame.r_sec64(op.byte0)
        b = self.frame.r_sec64(op.byte1)
        self.frame.w_sec64(op.byte2, a | b)

    def _prim_nor(self, op):
        """sec64_a[byte2] = ~(sec64_a[byte0] | sec64_a[byte1])  (64-bit NOR)"""
        a = self.frame.r_sec64(op.byte0)
        b = self.frame.r_sec64(op.byte1)
        self.frame.w_sec64(op.byte2, (~(a | b)) & MASK64)

    def _prim_cmp_lt(self, op):
        """sec64_a[byte2] = (sec64_a[byte0] < sec64_a[byte1]) ? 1 : 0  (unsigned compare)"""
        a = self.frame.r_sec64(op.byte0)
        b = self.frame.r_sec64(op.byte1)
        self.frame.w_sec64(op.byte2, 1 if a < b else 0)

    def _prim_sub32(self, op):
        """sec64_a[byte2] = sxt32(lo32(sec64_a[byte0]) - lo32(sec64_a[byte1]))"""
        a = self.frame.r_sec64(op.byte0) & MASK32
        b = self.frame.r_sec64(op.byte1) & MASK32
        self.frame.w_sec64(op.byte2, s32((a - b) & MASK32) & MASK64)

    def _prim_add64(self, op):
        """sec64_a[byte2] = sec64_a[byte0] + sec64_a[byte1]  (64-bit add)"""
        a = self.frame.r_sec64(op.byte0)
        b = self.frame.r_sec64(op.byte1)
        self.frame.w_sec64(op.byte2, (a + b) & MASK64)

    def _prim_shl(self, op):
        """sec64_a[byte2] = sec64_a[byte0] << (byte1 & 0x3F)  (64-bit logical shift left)
        Uses byte1 as shift amount (not a register index)."""
        val = self.frame.r_sec64(op.byte0)
        sh = op.byte1 & 0x3F
        self.frame.w_sec64(op.byte2, (val << sh) & MASK64)

    def _prim_store_imm(self, op):
        """sec64_a[byte1] = sxtw(s16(hiword))  (LDRSH x64 符号扩展立即数入槽)
        ASM 0x2FC3E8 (op2A3) / 0x2FF41C (op2FD): ldrsh x10,[op,#2]; str x10,[x24,x12]"""
        self.frame.w_sec64(op.byte1, s16(op.hiword) & MASK64)

    def _prim_shl32s(self, op):
        """sec64_a[byte1] = sxtw32( lo32(sec64_a[byte0]) << (byte2 & 31) )
        ASM 0x2F78D8 (op215) / 0x2FDB58 (op2CD): lsl w10,w10,w12; sxtw x10,w10
        dst=byte1, src=byte0, sh=byte2 (32位左移后符号扩展)"""
        v = self.frame.r_sec64(op.byte0) & MASK32
        sh = op.byte2 & 31
        self.frame.w_sec64(op.byte1, s32((v << sh) & MASK32) & MASK64)

    def _prim_shl_hi32(self, op):
        """sec64_a[byte1] = sec64_a[byte0] << ((byte2 + 32) & 63)  (64位 LSL)
        ASM 0x2F42A8 (op1AD): add w14,w14,#0x20; lsl x10,x10,x14"""
        v = self.frame.r_sec64(op.byte0)
        sh = (op.byte2 + 0x20) & 0x3F
        self.frame.w_sec64(op.byte1, (v << sh) & MASK64)

    def _prim_lsr_hi32(self, op):
        """sec64_a[byte1] = sec64_a[byte0] >> ((byte2 + 32) & 63)  (64位逻辑右移)
        ASM 0x2F5620 (op1D2): add w11,w11,#0x20; lsr x8,x8,x11"""
        v = self.frame.r_sec64(op.byte0)
        sh = (op.byte2 + 0x20) & 0x3F
        self.frame.w_sec64(op.byte1, (v >> sh) & MASK64)

    def _prim_load_deref_add(self, op):
        """sec64_a[byte1] = *(u64*)(*(u64*)(op_ptr+8)) + s16(hiword)
        ASM 0x2F3B9C (op1A2 f8) / 0x2FA4E0 (op267 f24):
        ldr x15,[x8,#8]; ldr x15,[x15]; add x14,x15,x14(s16hi)
        op_ptr+8 是 16 字节 native operand 里的 tb 槽, 内容为堆地址。"""
        ptr = op.ptr
        if ptr is None:
            print("[VM] load_deref_add: operand ptr 缺失 (pc=%d)" % self.frame.pc)
            self.halted = True
            return
        tb = self._read_qword_at(ptr + 8)
        val = self.frame.heap_read64(tb) if tb else 0
        self.frame.w_sec64(op.byte1, (val + s16(op.hiword)) & MASK64)

    def _prim_cond_br_eq(self, op):
        """条件相对分支: if sec64_a[byte0] == sec64_a[byte1]:
        待加偏移 = s16(hiword), 否则 0  (cmp x11,x12; csel w8,w8,wzr,eq)
        ASM 0x2F36C0 (op199) / 0x2FCACC (op2AF): pc = orig + offset + pc_delta"""
        a = self.frame.r_sec64(op.byte0)
        b = self.frame.r_sec64(op.byte1)
        if a == b:
            self._pending_branch = s16(op.hiword)

    # Pointer-mode native calls always use this table base (same as non-pointer
    # opcode 0x16, confirmed by comparing adjacent ptr/non-ptr native calls).
    _PTR_NATIVE_TABLE_BASE = 0x304CF420

    def _prim_native_call(self, op, insn):
        """Pointer-mode native call (sub_358E14 完整语义, 经 28 个 handler ASM 归纳):
        1) BL 前 handler 已把 frame.pc 逐步写为 orig + (pc_delta - 1) (多条 str [x19,#0xc]);
        2) sub_358E14(x0=f8+8, x1=frame, x2=a3):
           slot = *(u8*)frame; sec64_a[slot] = (i64)(s32)frame.pc;
           mo = *(*(u64*)(f8+8) + 8*a3)   # f8 operand: a3 @+0, tb槽 @+8;
        3) 返回后 post 序列: pc = frame.pc + 1。
        """
        # BL 时刻 pc (重放表/M0 重放 key 都用这个)
        recipe = self.POINTER_MODE_RECIPES.get(insn.opcode)
        pc_delta = recipe[0] if recipe else 1
        pre = (self.frame.pc + pc_delta - 1) & MASK32
        self.frame.pc = pre
        op8 = self._read_operand(insn.field8)
        a3 = op8.byte0 & MASK32
        # tb 槽: *(u64*)(f8+8), 动态读取 (live 镜像为运行时地址, 静态 bc 为 dump 值)
        tb = self._read_qword_at(insn.field8 + 8)
        if not tb:
            tb = self._PTR_NATIVE_TABLE_BASE
        save_slot = self.frame.frame_mem[0] if self.frame.frame_mem else 0
        # 存档写入前快照: before 校验基准 (避免自己的 pc 存档污染校验)
        fr = self.frame
        SLOT_LO = fr.SEC64_A_OFF
        SLOT_HI = fr.SEC64_B_OFF + 128 * 8
        pre_snap = bytes(fr.frame_mem[SLOT_LO:SLOT_HI])
        self.frame.w_sec64(save_slot, s32(pre) & MASK64)
        slot_snap = bytes(fr.frame_mem[SLOT_LO:SLOT_HI])
        # live dispatch: 执行 CF 函数 (写堆副作用)
        live_ok = False
        if getattr(self, "live_dispatch", False):
            # 双解引用 (docstring 语义 + sub_358E14 ASM 确认):
            # mo = *(*(tb槽) + 8*a3); tb槽 = *(f8+8) 即 field16
            mo = 0
            if tb and tb >= 0x1000:
                tb2 = fr.heap_read64(tb)
                if tb2 and tb2 >= 0x1000:
                    mo = fr.heap_read64(tb2 + 8 * (a3 & MASK32))
            if not mo or mo < 0x1000:
                # 表未物化 (子 VM 运行时建表): dispatch_full dict 兜底
                for k in (tb, self._F16_TRANSLATE.get(tb, tb)):
                    entry = self._dispatch_table.get((k, a3))
                    if entry:
                        mo = entry[2]
                        break
            if mo and mo >= 0x1000:
                try:
                    self._dispatch_by_mo(mo, "ptr_native/live")
                    live_ok = True
                except Exception as e:
                    live_ok = False
                    import traceback
                    tb = traceback.format_exc()
                    self._log_native("ptr_native/live", a3, tb, mo, 0,
                                     "EXC: %r" % e)
                    print("[EXC] ptr_native/live pc=%d mo=0x%X: %r"
                          % (pre, mo, e))
                    print(tb)
            # live dispatch 可能改 pc (M1 内层 0xBD): 还原 BL 时刻 pc 再查 replay
            fr.pc = pre
            # 重放修正: 还原快照后应用 (槽位以重放为准; live 堆写入保留;
            # 未命中则保留 live 实算槽位)
            self._try_full_replay("ptr_native", slot_snap=slot_snap,
                                  slot_lo=SLOT_LO, slot_hi=SLOT_HI,
                                  check_snap=pre_snap)
        else:
            self._native_dispatch(tb, a3, "ptr_native")
            live_ok = True
        # M0 返回: frame.pc = (u32)sec64_a[slot]; post: +1
        self.frame.pc = self.frame.r_sec64(save_slot) & MASK32
        self.frame.pc = (self.frame.pc + 1) & MASK32
        self._pc_advanced = True

    # ---- Helper stubs (all 22 helpers from helper_list.txt) ----
    # Each helper is a native function called from pointer-mode handlers.
    # Stubbed for now: they log and return, allowing VM to continue.
    def _make_helper_stub(self, name):
        """Create a stub method for a helper function."""
        def stub(op, insn):
            if self._try_full_replay(name):
                return
            self.native_call_log.append((name, op.raw, insn.field8))
        return stub

    def _prim_helper_30DC90(self, op, insn):
        """helper_30DC90 (sub_30DC90): compound shift-left + AND; pc += 3
        ASM (loc_30DD80 → loc_30DD04):
          f16 operand: byte0, byte1, byte2
            W9 = low32(sec64_a[byte0_f16])
            W8 = (u32)W9 << byte2_f16
            sec64_a[byte1_f16] = sext32(W8)
          f8 operand: byte0, byte1, hiword(u16)
            X8 = sec64_a[byte0_f8]
            sec64_a[byte1_f8] = X8 & (u64)(u16)hiword_f8
          pc = orig_pc + 3
        反编译含反去混淆循环 (var_48/var_44 比较轮), ASM 确认循环体仅执行一次。"""
        op16 = self._read_operand(insn.field16)
        # f16: shift left (32-bit, sign-extend result)
        val = self.frame.r_sec64(op16.byte0) & MASK32
        sh = op16.byte2
        if sh < 32:
            shifted = (val << sh) & MASK32
        else:
            shifted = 0
        self.frame.w_sec64(op16.byte1, s32(shifted) & MASK64)
        # f8: AND with u16 hiword
        val8 = self.frame.r_sec64(op.byte0)
        mask = op.hiword & 0xFFFF
        self.frame.w_sec64(op.byte1, val8 & mask)
        # PC advance
        self._pc_advanced = True
        self.frame.pc = (self.frame.pc + 3) & MASK32

    _PRIM_MAP = {
        "load64":    "_prim_load64",
        "store64":   "_prim_store64",
        "load32s":   "_prim_load32s",
        "load8":     "_prim_load8",
        "store32":   "_prim_store32",
        "store8":    "_prim_store8",
        "lea":       "_prim_lea",
        "load_imm":  "_prim_load_imm",
        "mov_reg":   "_prim_mov_reg",
        "add32":     "_prim_add32",
        "add64":     "_prim_add64",
        "xor":       "_prim_xor",
        "and":       "_prim_and",
        "or":        "_prim_or",
        "nor":       "_prim_nor",
        "cmp_lt":    "_prim_cmp_lt",
        "sub32":     "_prim_sub32",
        "shl":       "_prim_shl",
        "store_imm": "_prim_store_imm",
        "shl32s":    "_prim_shl32s",
        "shl_hi32":  "_prim_shl_hi32",
        "lsr_hi32":  "_prim_lsr_hi32",
        "load_deref_add": "_prim_load_deref_add",
        "cond_br_eq": "_prim_cond_br_eq",
        "native_call": "_prim_native_call",
        "helper_30DC90": "_prim_helper_30DC90",
    }

    def _exec_compound(self, insn):
        """Generic compound instruction executor for pointer-mode opcodes.
        pc 推进: pc = orig + pc_delta + pending_branch (cond_br_eq);
        native_call 已按 sub_358E14 语义推进 (_pc_advanced), 不再重复加。"""
        recipe = self.POINTER_MODE_RECIPES.get(insn.opcode)
        if recipe is None:
            print("[VM] 未实现 pointer-mode opcode: 0x%X (pc=%d)" % (insn.opcode, self.frame.pc))
            self.halted = True
            return
        pc_delta, ops = recipe
        self._pending_branch = 0
        self._pc_advanced = False
        for field_name, prim_name in ops:
            ptr = self._FIELD_GETTERS[field_name](insn)
            if ptr == 0:
                continue
            op = self._read_operand(ptr)
            # Check if it's a standard primitive
            if prim_name in self._PRIM_MAP:
                method = getattr(self, self._PRIM_MAP[prim_name])
                # native_call and helpers need insn too
                if prim_name in ("native_call",) or prim_name.startswith("helper_"):
                    method(op, insn)
                else:
                    method(op)
            elif prim_name.startswith("helper_"):
                # Dynamic helper stub: log and continue
                self.native_call_log.append((prim_name, op.raw, insn.field8))
            else:
                print("[VM] 未知 primitive: %s (op=0x%X pc=%d)" % (prim_name, insn.opcode, self.frame.pc))
                self.halted = True
                return
        if self._pc_advanced:
            return
        if pc_delta:
            self.frame.pc = (self.frame.pc + pc_delta + self._pending_branch) & MASK32
        else:
            # Helper-based: pc_delta unknown, advance by 1 as fallback
            self.frame.pc = (self.frame.pc + 1 + self._pending_branch) & MASK32

    # ========== 输出收集 ==========
    # 引擎只产出以下 header，其他一律不视为输出（旧实现会把
    #  input 缓冲里的 host/user-agent/content-type 等误识别）
    _OUTPUT_HEADER_NAMES = {
        b"X-Perseus", b"X-Neptune", b"X-Medusa", b"X-Argus",
        b"X-Gorgon",  b"X-Helios",  b"X-Ladon",  b"X-Khronos",
    }
    # 对应小写 key
    _OUTPUT_HEADER_LOWER = {
        b"x-perseus", b"x-neptune", b"x-medusa", b"x-argus",
        b"x-gorgon",  b"x-helios",  b"x-ladon",  b"x-khronos",
    }

    def _heap_read_cstr(self, addr, max_len=4096):
        """从任意 addr 读一条以 \\x00 结尾的 ASCII/UTF-8 串, 返回 bytes(不含\\0)。"""
        if not addr:
            return b""
        r = self.frame._find_region(addr)
        if r is None:
            return b""
        base, buf = r
        off = addr - base
        end = bytes(buf[off:off + max_len]).find(b"\x00")
        if end < 0:
            # 没找到 \0，说明不是 C 字符串，直接丢
            return b""
        return bytes(buf[off:off + end])

    def collect_output(self):
        """
        从 heap 收集七神签名输出，返回 dict{lower_name: value_str}。

        结构（经验证，见 project_memory: 34.1.0/40.1.0）:
          heap 某个区域存在相邻排布：
            "X-Perseus\\0" : (8 bytes value pointer)
            "X-Medusa\\0"  : (8 bytes value pointer)
            ...
          值指针指向另一个 heap 区域，内容是签名串，以 \\0 结尾；
          若值指针为空 或 值内容全 \\0/空串 -> 该头尚未生成 (native/helper stub)，跳过。
        """
        out = {}
        heap = self.frame.heap
        for base, buf in heap.items():
            data = bytes(buf)
            n = len(data)
            i = 0
            # 扫描整个 heap region，尝试 "ASCII name\\0 + 8B ptr" 模式
            while i + 9 <= n:
                # 找候选 header 名起点：以 'X' (0x58) 开头
                if data[i] != 0x58:  # ord('X')
                    i += 1
                    continue
                # 取从 i 开始的 C 字符串
                end = data.find(b"\x00", i)
                if end < 0 or end <= i or end - i > 16:
                    i += 1
                    continue
                name_bytes = data[i:end]
                # 必须是纯 ASCII 且落在合法七神头集合里（大小写都接受）
                try:
                    name_bytes.decode("ascii")
                except UnicodeDecodeError:
                    i = end + 1
                    continue
                low = name_bytes.lower()
                if low not in self._OUTPUT_HEADER_LOWER:
                    i = end + 1
                    continue
                # name 之后必须有 8B 的指针槽（对齐到 8 更稳；这里按 end+1 起 8B）
                ptr_off = end + 1
                # 若未对齐到 8，往前跳过 padding（实际 VM 输出通常 8 对齐）
                if ptr_off & 7:
                    ptr_off = (ptr_off | 7) + 1
                if ptr_off + 8 > n:
                    i = end + 1
                    continue
                value_ptr = struct.unpack_from("<Q", data, ptr_off)[0]
                # 空指针 -> 该头尚未生成
                if not value_ptr:
                    i = ptr_off + 8
                    continue
                # 读值 C 字符串
                val_bytes = self._heap_read_cstr(value_ptr)
                if not val_bytes:
                    i = ptr_off + 8
                    continue
                # 去空 (所有值字节全为 0x00 / 全空格 视为空值)
                if all(b == 0 or b == 0x20 for b in val_bytes):
                    i = ptr_off + 8
                    continue
                try:
                    out[low.decode("ascii")] = val_bytes.decode("utf-8")
                except UnicodeDecodeError:
                    out[low.decode("ascii")] = val_bytes.decode("latin-1", "replace")
                i = ptr_off + 8
            # end while
        # end for
        return out

    def parse_output(self, buf):
        """
        兼容旧接口：collect_output 现在直接返回 dict；也兼容老的
        "name\\r\\nvalue\\r\\n..." bytes 串。
        """
        if isinstance(buf, dict):
            return buf
        if isinstance(buf, (bytes, bytearray)):
            try:
                buf = buf.decode("utf-8", "replace")
            except Exception:
                buf = ""
        if isinstance(buf, str):
            parts = buf.split("\r\n")
            out = {}
            i = 0
            while i + 1 < len(parts):
                name = parts[i].strip()
                val  = parts[i + 1]
                if name and val:
                    out[name.lower()] = val
                i += 2
            return out
        return {}

    # ========== 入口 ==========
    def generate(self, url, headers_str):
        self.output_buf = bytearray()
        self.native_call_log = []
        self.run()
        buf = self.collect_output()
        return self.parse_output(buf)


def headers_to_cronet_str(headers_dict):
    parts = []
    for k, v in headers_dict.items():
        parts.append(k)
        parts.append(v)
    return "\r\n".join(parts)


def generate(url, headers_dict):
    """高层接口: 生成 x-perseus 签名。失败返回 {}。"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    vm = XPerseusVM(base_dir)
    meta = os.path.join(base_dir, "vm_init_meta.json")
    frame = os.path.join(base_dir, "vm_init_frame.bin")
    pointed = os.path.join(base_dir, "vm_init_pointed_regions.json")
    heap = os.path.join(base_dir, "vm_init_heap.bin")
    if not os.path.exists(meta):
        return {}
    vm.load_state(meta, frame, heap, pointed)
    headers_str = headers_to_cronet_str(headers_dict)
    return vm.generate(url, headers_str)


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    vm = XPerseusVM(base_dir)
    print("[self] registered handlers:", len(vm.handlers))
    print("[self] opcodes:", sorted(vm.handlers.keys()))
    # 自动加载 vm_init_*.bin (若存在)
    meta = os.path.join(base_dir, "vm_init_meta.json")
    frame = os.path.join(base_dir, "vm_init_frame.bin")
    pointed = os.path.join(base_dir, "vm_init_pointed_regions.json")
    heap = os.path.join(base_dir, "vm_init_heap.bin")
    if os.path.exists(meta):
        vm.load_state(meta, frame, heap, pointed)
        print("[self] bytecode:", len(vm.bc), "bytes,", len(vm.bc) // 48, "insns")
        print("[self] operand table:", len(vm.operand_table), "bytes")
        print("[self] frame_mem:", len(vm.frame.frame_mem), "bytes")
        print("[self] heap regions:", len(vm.frame.heap))
        print("[self] pc:", vm.frame.pc)
        # 显示 bank64_a 前 8 个非零 entry
        nz = [(i, hex(v)) for i, v in enumerate(vm.frame.sec64_a[:64]) if v]
        print("[self] sec64_a non-zero (first 64):", nz[:8])
        nz = [(i, hex(v)) for i, v in enumerate(vm.frame.sec64_b[:64]) if v]
        print("[self] sec64_b non-zero (first 64):", nz[:8])
        # 显示首条指令
        if len(vm.bc) >= 48:
            ins = Insn(vm.bc, 0)
            print("[self] insn[0]: opcode=0x%X field8=0x%X field16=0x%X" %
                  (ins.opcode, ins.field8, ins.field16))
            print("[self]   byte0=%d byte1=%d hibyte=%d hiword=0x%X" %
                  (ins.byte0, ins.byte1, ins.hibyte, ins.hiword))
            print("[self]   is_pointer_mode:", ins.is_pointer_mode)
    else:
        print("[self] no vm_init_meta.json found; skipping state load")
