# -*- coding: utf-8 -*-
"""
xperseus_emu.py — 基于 Unicorn 的 libmetasec_ml.so (ARM64) 模拟运行时

以接口方法直接模拟执行 sub_2E01B8（cronet HTTP 签名回调），
返回 "\\r\\n" 交替连接的 name/value 头部缓冲（x-perseus 在其中）。

    emu = MetasecEmu(SO_PATH)
    buf = emu.call_http_callback(b"https://...")

设计说明:
  - ELF PT_LOAD 段按首选基址(0)映射; .bss 补零
  - .rela.dyn / .rela.plt 重定位: RELATIVE 写基址; 内部符号直写;
    外部导入: 函数挂魔数跳板(shim), 数据对象给独立缓冲
  - shim 通过 UC_HOOK_CODE 区段钩子分发, 返回后 PC=LR
  - pthread_once 等需要"调用 so 内部函数"的场景用 PC 重定向实现
  - 虚拟文件系统提供 /proc 基本信息; 设备指纹相关属性可按需注入
"""

import struct
import re
import time
import random
import collections

from unicorn import (
    Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_INVALID,
    UC_HOOK_INTR, UC_PROT_ALL, UcError, UC_HOOK_BLOCK, UC_HOOK_MEM_WRITE,
)
from unicorn.arm64_const import (
    UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3,
    UC_ARM64_REG_X4, UC_ARM64_REG_X5, UC_ARM64_REG_X6, UC_ARM64_REG_X7,
    UC_ARM64_REG_X8, UC_ARM64_REG_X9, UC_ARM64_REG_X10, UC_ARM64_REG_X11,
    UC_ARM64_REG_X12, UC_ARM64_REG_X13, UC_ARM64_REG_X14, UC_ARM64_REG_X15,
    UC_ARM64_REG_X16, UC_ARM64_REG_X17, UC_ARM64_REG_X18, UC_ARM64_REG_X19,
    UC_ARM64_REG_X20, UC_ARM64_REG_X21, UC_ARM64_REG_X22, UC_ARM64_REG_X23,
    UC_ARM64_REG_X24, UC_ARM64_REG_X25, UC_ARM64_REG_X26, UC_ARM64_REG_X27,
    UC_ARM64_REG_X28, UC_ARM64_REG_X29, UC_ARM64_REG_X30, UC_ARM64_REG_SP,
    UC_ARM64_REG_PC, UC_ARM64_REG_TPIDR_EL0,
)
from elftools.elf.elffile import ELFFile

PAGE = 0x1000

STACK_BASE = 0x1000_0000
STACK_SIZE = 0x800_000
TLS_BASE   = 0x2000_0000
TLS_SIZE   = 0x1_0000
HEAP_BASE  = 0x3000_0000
HEAP_SIZE  = 0x1000_0000
SHIM_BASE  = 0x7000_0000
SHIM_SIZE  = 0x1_0000
RET_MAGIC  = SHIM_BASE + SHIM_SIZE - 0x10   # 顶层调用返回地址
DATA_BASE  = 0x7100_0000                    # 导入数据对象区
DATA_SIZE  = 0x10_0000
VFS_BASE   = 0x7200_0000                    # FILE/DIR 对象区
VFS_SIZE   = 0x1_0000
SHIM_STRIDE = 8

THREAD_BASE = 0x4000_0000                   # 每线程独立栈
THREAD_STACK_SIZE = 0x1_0000
JNI_BASE   = 0x5000_0000                    # 伪 JavaVM / JNIEnv

REDIRECT = object()   # shim 返回该对象表示已重定向 PC

_GP_REGS = [UC_ARM64_REG_X0 + i for i in range(31)]


def _up(x, a=PAGE):
    return (x + a - 1) & ~(a - 1)


def _dn(x, a=PAGE):
    return x & ~(a - 1)


class MetasecEmu:
    def __init__(self, so_path, verbose=True, max_instr=2_000_000_000, timeout_s=1200,
                 debug_trace=False):
        self.so_path = so_path
        self.verbose = verbose
        self.max_instr = max_instr
        self.timeout_s = timeout_s
        self.freeze_ts = None                # 非 None 时冻结墙钟 (与 URL ts 同步)

        self.uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        self.shims = {}
        self.next_shim = SHIM_BASE
        self.next_data = DATA_BASE
        self.next_vfs = VFS_BASE + 0x100
        self.heap_ptr = HEAP_BASE + 0x1000
        self.trace = []                       # 最近 PC 环形记录
        self.trace_on = False
        self.watch = {}                       # addr -> name, 命中时打印参数
        self.shim_hist = collections.deque(maxlen=512)   # 最近 shim 调用名
        self.tls_slots = {}                   # pthread key -> value
        self.pending_threads = []             # (routine, arg) 待运行线程
        self.ctx_stack = []                   # 阻塞等待者上下文
        self.ready_ctxs = collections.deque() # 被 signal 唤醒、待恢复的上下文
        self.cond_waiters = {}                # cond -> [ctx, ...]
        self.cond_signals = {}                # cond -> 预先 signal 计数
        self._stall = 0                       # timedwait 空转计数
        self._tw_total = 0                    # timedwait 全局调用计数 (熔断用)
        self.thread_count = 0
        self.last_thread_ret = 0
        self.jni_str_pool = {}                # fake jstring -> utf8 bytes
        self.env_vars = {
            b"PATH": b"/system/bin",
            b"ANDROID_DATA": b"/data",
            b"ANDROID_ROOT": b"/system",
        }
        self.virtual_files = self._default_virtual_files()

        self._load_elf()
        self._patch_pac()
        self._setup_memory()
        self._apply_relocations()
        self._install_hooks()
        if debug_trace:
            self.set_trace(True)
        self.add_block_sampler(4000000)     # 全程 BLOCK 采样 (诊断)
        self._run_init_array()
        self._setup_java_vm()
        self._call_jni_onload()
        self._init_vm_globals()

    # ==================================================================
    # ELF 加载
    # ==================================================================
    def _load_elf(self):
        self.raw = open(self.so_path, "rb").read() 
        self.elf = ELFFile(open(self.so_path, "rb"))
        assert self.elf.header.e_machine == "EM_AARCH64"
        self.dynsym = self.elf.get_section_by_name(".dynsym")
        self.dynstr = self.elf.get_section_by_name(".dynstr")

        uc = self.uc
        for seg in self.elf.iter_segments():
            if seg["p_type"] != "PT_LOAD":
                continue
            va, memsz, filesz = seg["p_vaddr"], seg["p_memsz"], seg["p_filesz"]
            s, e = _dn(va), _up(va + memsz)
            try:
                uc.mem_map(s, e - s, UC_PROT_ALL)
            except Exception:
                pass
            if filesz:
                uc.mem_write(va, seg.data()[:filesz])

        dyn = {}
        for tag in self.elf.get_section_by_name(".dynamic").iter_tags():
            dyn[tag.entry.d_tag] = tag.entry.d_val
        self.dyn = dyn
        self.load_done = True

    def _patch_pac(self):
        """Unicorn 无法正确执行 ARMv8.3 PAC: AUTIASP 会把 LR 解密成垃圾地址。
        扫描可执行段, 把 PAC/XPAC HINT 指令全部替换为 NOP。"""
        targets = {
            0xD503233F: "PACIASP",
            0xD503237F: "PACIBSP",
            0xD50323BF: "AUTIASP",
            0xD50323FF: "AUTIBSP",
            0xD503247F: "XPACLRI",
        }
        nop = struct.pack("<I", 0xD503201F)
        counts = collections.Counter()
        for seg in self.elf.iter_segments():
            if seg["p_type"] != "PT_LOAD" or not (seg["p_flags"] & 0x1):
                continue
            va, data = seg["p_vaddr"], seg.data()
            for enc, nm in targets.items():
                pat = enc.to_bytes(4, "little")
                for m in re.finditer(re.escape(pat), data):
                    if m.start() % 4 == 0:
                        self.uc.mem_write(va + m.start(), nop)
                        counts[nm] += 1
        if self.verbose:
            print()

    def _setup_memory(self):
        uc = self.uc
        for base, size in ((STACK_BASE, STACK_SIZE), (TLS_BASE, TLS_SIZE),
                           (HEAP_BASE, HEAP_SIZE), (SHIM_BASE, SHIM_SIZE),
                           (DATA_BASE, DATA_SIZE), (VFS_BASE, VFS_SIZE),
                           (THREAD_BASE, 0x100_0000), (JNI_BASE, 0x10_0000)):
            try:
                uc.mem_map(base, size, UC_PROT_ALL)
            except Exception:
                pass
        # TLS: TPIDR_EL0 -> TLS_BASE; TLS+0x28 为栈哨兵
        uc.reg_write(UC_ARM64_REG_TPIDR_EL0, TLS_BASE)
        uc.mem_write(TLS_BASE + 0x28, struct.pack("<Q", 0xDEADBEEFCAFEB001))

    # ==================================================================
    # 重定位与导入
    # ==================================================================
    def _apply_relocations(self):
        uc = self.uc
        entries = []
        rela, relasz = self.dyn.get("DT_RELA", 0), self.dyn.get("DT_RELASZ", 0)
        jmprel, pltrelsz = self.dyn.get("DT_JMPREL", 0), self.dyn.get("DT_PLTRELSZ", 0)
        for base, size in ((rela, relasz), (jmprel, pltrelsz)):
            if base and size:
                for off in range(0, size, 24):
                    entries.append(base + off)

        self.func_shims = {}
        self.obj_ptrs = {}
        unknown_types = set()
        for ent in entries:
            r_offset, r_info, r_addend = struct.unpack(
                "<QQq", bytes(uc.mem_read(ent, 24)))
            rtype = r_info & 0xFFFFFFFF
            rsym = r_info >> 32

            if rtype == 1027:                      # RELATIVE
                uc.mem_write(r_offset, struct.pack("<Q", r_addend & 0xFFFFFFFFFFFFFFFF))
                continue
            if rtype in (1025, 1026, 257):         # GLOB_DAT / JUMP_SLOT / ABS64
                sym = self.dynsym.get_symbol(rsym)
                name = sym.name
                if sym["st_shndx"] != "SHN_UNDEF" and sym["st_value"]:
                    uc.mem_write(r_offset, struct.pack(
                        "<Q", (sym["st_value"] + r_addend) & 0xFFFFFFFFFFFFFFFF))
                    continue
                if sym["st_info"]["type"] == "STT_OBJECT":      # 数据指针
                    p = self._data_object(name)
                    uc.mem_write(r_offset, struct.pack("<Q", p))
                else:                              # 函数 -> shim
                    p = self._make_shim(name)
                    uc.mem_write(r_offset, struct.pack("<Q", p))
                continue
            unknown_types.add(rtype)
        if self.verbose:
            print("[emu] reloc done: %d shims" % len(self.shims))
            if unknown_types:
                print("[emu] unhandled reloc types: %s" % sorted(unknown_types))

    def _data_object(self, name):
        if name not in self.obj_ptrs:
            p = self.next_data
            self.next_data += 0x1000
            self.obj_ptrs[name] = p
            if name == "environ":
                arr = p + 0x100
                self.uc.mem_write(arr, struct.pack("<Q", 0))
                self.uc.mem_write(p, struct.pack("<Q", arr))
            if name == "__sF":
                # bionic stdio 内部结构; 给一块可用缓冲, stderr/stdout 偏移固定
                self.uc.mem_write(p + 0x40, struct.pack("<Q", 1))
        return self.obj_ptrs[name]

    def _make_shim(self, name):
        if name in self.func_shims:
            return self.func_shims[name]
        impl = getattr(self, "_imp_" + name, None)
        if impl is None:
            impl = self._imp_unknown
        addr = self.next_shim
        self.next_shim += SHIM_STRIDE
        self.shims[addr] = (name, impl)
        self.func_shims[name] = addr
        return addr

    # ==================================================================
    # 钩子
    # ==================================================================
    def _install_hooks(self):
        uc = self.uc

        # shim 分发钩子: 只在 SHIM 区间触发, 正常指令零 Python 开销
        self._spin_count = 0
        self._shim_calls = 0
        blockers = ("pthread_cond_wait", "pthread_cond_timedwait")

        def hook_shim(uc_, address, size, ud):
            shim = self.shims.get(address)
            if shim is not None:
                name, impl = shim
                self.shim_hist.append(name)
                self._shim_calls += 1
                if self._shim_calls % 2000000 == 0:
                    self._print_heartbeat()
                try:
                    ret = impl(self, uc_)
                except EmuStop:
                    uc_.emu_stop()
                    return
                except Exception as e:
                    print("[shim] %s raised %r at lr=0x%X" %
                          (name, e, uc_.reg_read(UC_ARM64_REG_X30)))
                    ret = 0
                if ret is REDIRECT:
                    self._spin_count = 0
                    return
                if name in blockers:
                    self._spin_count += 1
                    if self._spin_count == 300000:
                        print("[emu] idle-spin warn: %d x %s, lr=0x%X" % (
                            self._spin_count, name,
                            uc_.reg_read(UC_ARM64_REG_X30)))
                    elif self._spin_count > 300000:
                        print("[emu] idle-spin stop after %d x %s" % (
                            self._spin_count, name))
                        uc_.emu_stop()
                        return
                else:
                    self._spin_count = 0
                uc_.reg_write(UC_ARM64_REG_X0, ret & 0xFFFFFFFFFFFFFFFF)
                uc_.reg_write(UC_ARM64_REG_PC, uc_.reg_read(UC_ARM64_REG_X30))
            elif address == RET_MAGIC:
                # 协作式调度: 线程返回后 pending → ready → ctx_stack
                if self.pending_threads:
                    routine, arg = self.pending_threads.pop(0)
                    self._switch_to_thread(uc_, routine, arg, push_ctx=False)
                elif self.ready_ctxs:
                    ctx, ret0 = self.ready_ctxs.popleft()
                    uc_.context_restore(ctx)
                    uc_.reg_write(UC_ARM64_REG_X0, ret0)
                elif self.ctx_stack:
                    self.last_thread_ret = uc_.reg_read(UC_ARM64_REG_X0)
                    ctx = self.ctx_stack.pop()
                    uc_.context_restore(ctx)
                    uc_.reg_write(UC_ARM64_REG_X0, 0)   # futex/join 成功
                else:
                    uc_.emu_stop()
            elif SHIM_BASE <= address < SHIM_BASE + SHIM_SIZE:
                print("[emu] WILD exec in shim region pc=0x%X lr=0x%X sp=0x%X" % (
                    address, uc_.reg_read(UC_ARM64_REG_X30),
                    uc_.reg_read(UC_ARM64_REG_SP)))
                uc_.emu_stop()

        uc.hook_add(UC_HOOK_CODE, hook_shim,
                    begin=SHIM_BASE, end=SHIM_BASE + SHIM_SIZE - 1)

        # ---- SVC (syscall) 支持 ----
        def hook_intr(uc_, intno, ud):
            nr = uc_.reg_read(UC_ARM64_REG_X8)
            self._pc_advanced = False
            ret = self._do_syscall(nr, uc_)
            uc_.reg_write(UC_ARM64_REG_X0, ret & 0xFFFFFFFFFFFFFFFF)
            if not self._pc_advanced:
                uc_.reg_write(UC_ARM64_REG_PC,
                              uc_.reg_read(UC_ARM64_REG_PC) + 4)

        uc.hook_add(UC_HOOK_INTR, hook_intr)

        def hook_mem_invalid(uc_, access, address, size, value, ud):
            pc = uc_.reg_read(UC_ARM64_REG_PC)
            lr = uc_.reg_read(UC_ARM64_REG_X30)
            print("[emu] INVALID MEM addr=0x%X size=%d pc=0x%X lr=0x%X" %
                  (address, size, pc, lr))
            self._dump_recent()
            return False

        uc.hook_add(UC_HOOK_MEM_INVALID, hook_mem_invalid)

        self._trace_hook = None
        self._watch_hooks = {}     # addr -> (name, hook)

        def hook_trace(uc_, address, size, ud):
            if not (SHIM_BASE <= address < SHIM_BASE + SHIM_SIZE):
                self.trace.append(address)
                if len(self.trace) > 65536:
                    del self.trace[:32768]

        self._hook_trace = hook_trace

    def add_watch(self, addr, name):
        """给 so 内部某地址挂参数观察钩子 (可多次调用)"""
        if addr in self._watch_hooks:
            return
        uc = self.uc

        def cb(uc_, address, size, ud):
            print("[watch] %-10s pc=0x%X x0=0x%X x1=0x%X x2=0x%X x3=0x%X" % (
                self._watch_hooks[address][0], address,
                uc_.reg_read(UC_ARM64_REG_X0), uc_.reg_read(UC_ARM64_REG_X1),
                uc_.reg_read(UC_ARM64_REG_X2), uc_.reg_read(UC_ARM64_REG_X3)))

        h = uc.hook_add(UC_HOOK_CODE, cb, begin=addr, end=addr)
        self._watch_hooks[addr] = (name, h)

    def add_dump_watch(self, addr, name, length=0x80):
        """入口观察 + x0 指向内存转储 (用于观察 VM 结果容器)"""
        uc = self.uc

        def cb(uc_, address, size, ud):
            a0 = uc_.reg_read(UC_ARM64_REG_X0)
            print("[watch] %-10s pc=0x%X x0=0x%X x1=0x%X x2=0x%X x3=0x%X" % (
                name, address, a0, uc_.reg_read(UC_ARM64_REG_X1),
                uc_.reg_read(UC_ARM64_REG_X2), uc_.reg_read(UC_ARM64_REG_X3)))
            try:
                blob = bytes(uc_.mem_read(a0, length))
                print("[watch] %s mem@x0: %s" % (name, blob.hex()))
            except Exception as e:
                print("[watch] %s mem@x0 read fail: %r" % (name, e))

        h = uc.hook_add(UC_HOOK_CODE, cb, begin=addr, end=addr)
        self._watch_hooks[addr] = (name, h)

    def add_sample_watch(self, addr, name, every=2000000):
        """采样观察: 每 every 次命中打印寄存器, 判断 VM 解释器是否推进"""
        uc = self.uc
        state = {"n": 0}

        def cb(uc_, address, size, ud):
            state["n"] += 1
            if state["n"] % every:
                return
            x28 = uc_.reg_read(UC_ARM64_REG_X28)
            try:
                q = bytes(uc_.mem_read(x28, 8)).hex()
            except Exception:
                q = "??"
            print("[sample] %s n=%d x16=0x%X x17=0x%X x28=0x%X [x28]=%s" % (
                name, state["n"], uc_.reg_read(UC_ARM64_REG_X16),
                uc_.reg_read(UC_ARM64_REG_X17), x28, q))

        h = uc.hook_add(UC_HOOK_CODE, cb, begin=addr, end=addr)
        self._watch_hooks[addr] = (name, h)

    def add_block_sampler(self, every=4000000):
        """BLOCK 钩子采样: 每 every 个基本块打印一次 PC (诊断静默执行段)"""
        uc = self.uc
        state = {"n": 0}

        def cb(uc_, address, size, ud):
            state["n"] += 1
            if state["n"] % every == 0 and self.verbose:
                print()

        self._block_hook = uc.hook_add(UC_HOOK_BLOCK, cb)

    def set_trace(self, on):
        """开关全局指令轨迹记录 (仅调试用, 影响性能)"""
        if on and self._trace_hook is None:
            self._trace_hook = self.uc.hook_add(UC_HOOK_CODE, self._hook_trace)
        elif not on and self._trace_hook is not None:
            self.uc.hook_del(self._trace_hook)
            self._trace_hook = None
        self.trace_on = on

    def _dump_recent(self):
        if self.trace:
            pcs = self.trace[-40:]
            print()

    # ==================================================================
    # 内存工具
    # ==================================================================
    def malloc(self, size, zero=False):
        size = (max(size, 1) + 15) & ~15
        p = self.heap_ptr
        self.heap_ptr += size + 32
        if self.heap_ptr > HEAP_BASE + HEAP_SIZE:
            raise MemoryError("heap exhausted")
        if zero:
            self.uc.mem_write(p, b"\x00" * size)
        return p

    def write_cstr(self, s):
        if isinstance(s, str):
            s = s.encode()
        p = self.malloc(len(s) + 1)
        self.uc.mem_write(p, s + b"\x00")
        return p

    def read_cstr(self, ptr, maxlen=0x100000):
        if not ptr:
            return b""
        out = bytearray()
        while len(out) < maxlen:
            chunk = bytes(self.uc.mem_read(ptr + len(out), 256))
            i = chunk.find(b"\x00")
            if i >= 0:
                out += chunk[:i]
                return bytes(out)
            out += chunk
        return bytes(out)

    # ==================================================================
    # 函数调用
    # ==================================================================
    def call_func(self, addr, args=()):
        uc = self.uc
        uc.reg_write(UC_ARM64_REG_SP, STACK_BASE + STACK_SIZE - 0x20000)
        for i, v in enumerate(args[:8]):
            uc.reg_write(UC_ARM64_REG_X0 + i, v & 0xFFFFFFFFFFFFFFFF)
        uc.reg_write(UC_ARM64_REG_X30, RET_MAGIC)
        uc.reg_write(UC_ARM64_REG_PC, addr)
        self.shim_hist.clear()
        try:
            uc.emu_start(addr, 0, count=self.max_instr,
                         timeout=self.timeout_s * 1_000_000)
        except UcError as e:
            pc = uc.reg_read(UC_ARM64_REG_PC)
            sp = uc.reg_read(UC_ARM64_REG_SP)
            print("[emu] UcError %r in call 0x%X: pc=0x%X lr=0x%X sp=0x%X" % (
                e, addr, pc, uc.reg_read(UC_ARM64_REG_X30), sp))
            print("[emu] regs: x29=0x%X x19=0x%X x20=0x%X x21=0x%X x22=0x%X" % (
                uc.reg_read(UC_ARM64_REG_X29),
                uc.reg_read(UC_ARM64_REG_X19), uc.reg_read(UC_ARM64_REG_X20),
                uc.reg_read(UC_ARM64_REG_X21), uc.reg_read(UC_ARM64_REG_X22)))
            try:
                blob = bytes(uc.mem_read(sp - 0x20, 0x100))
                for off in range(0, len(blob), 32):
                    print("[emu] sp-0x20+0x%02X: %s" % (off, blob[off:off + 32].hex()))
            except Exception as ex:
                print("[emu] stack read fail %r" % ex)
            print("[emu] state %s" % self._emu_state())
            print("[emu] shim tail: %s" % " ".join(
                collections.OrderedDict.fromkeys(self.shim_hist)))
            return 0
        pc = uc.reg_read(UC_ARM64_REG_PC)
        if pc != RET_MAGIC:
            print("[emu] call 0x%X ended abnormally pc=0x%X lr=0x%X sp=0x%X" % (
                addr, pc, uc.reg_read(UC_ARM64_REG_X30),
                uc.reg_read(UC_ARM64_REG_SP)))
            print("[emu] state %s" % self._emu_state())
            print("[emu] shim tail: %s" % " ".join(
                collections.OrderedDict.fromkeys(self.shim_hist)))
        return uc.reg_read(UC_ARM64_REG_X0)

    def _run_init_array(self):
        ia, ie = 0x3EDE10, 0x3EDE98
        raw = bytes(self.uc.mem_read(ia, ie - ia))
        for i in range(0, ie - ia, 8):
            fn = struct.unpack_from("<Q", raw, i)[0]
            if fn:
                if self.verbose:
                    print("[emu] init_array -> 0x%X" % fn)
                self.call_func(fn, (0, 0, 0))

    # ==================================================================
    # 伪 JavaVM / JNIEnv
    # ==================================================================
    def _setup_java_vm(self):
        uc = self.uc
        self.vm_obj = JNI_BASE + 0x100
        self.env_ptr = JNI_BASE + 0x200
        vm_funcs = JNI_BASE + 0x180
        env_funcs = JNI_BASE + 0x1000
        self.jni_methods = {}      # fake methodID -> (cls, name, sig)
        self.jni_fields = {}       # fake fieldID  -> (cls, name, sig)
        self.jni_classes = {}      # fake jclass   -> name
        self.jni_str_pool = {}     # fake jstring  -> utf8 bytes
        self.jni_arrays = {}       # fake jarray   -> length
        self.jni_buffers = {}      # fake direct buffer -> (addr, cap)
        self.java_strategies = {}  # (cls, method) -> 值/回调, 由上层注入
        self._jni_obj_seed = JNI_BASE + 0x4000
        self._jni_seen = set()

        # JavaVM (JNIInvokeInterface): 前 3 项为 reserved,
        # 之后 DestroyJavaVM / AttachCurrentThread / DetachCurrentThread /
        #      GetEnv / AttachCurrentThreadAsDaemon
        uc.mem_write(self.vm_obj, struct.pack("<Q", vm_funcs))
        vm_names = [None, None, None,
                    "DestroyJavaVM", "AttachCurrentThread", "DetachCurrentThread",
                    "GetEnv", "AttachCurrentThreadAsDaemon"]
        for i, nm in enumerate(vm_names):
            if nm is None:
                continue
            addr = self._make_shim("jvm_" + nm)
            uc.mem_write(vm_funcs + i * 8, struct.pack("<Q", addr))

        # JNIEnv 函数表: 233 项
        uc.mem_write(self.env_ptr, struct.pack("<Q", env_funcs))
        for i in range(233):
            addr = self.next_shim
            self.next_shim += SHIM_STRIDE
            idx = i
            self.shims[addr] = ("jni_%d" % i,
                                (lambda ix: (lambda emu, u: emu._jni_dispatch(ix, u)))(idx))
            uc.mem_write(env_funcs + i * 8, struct.pack("<Q", addr))

    def _call_jni_onload(self):
        sym = self.dynsym.get_symbol_by_name("JNI_OnLoad")
        if not sym:
            if self.verbose:
                print("[emu] no JNI_OnLoad export")
            return
        addr = sym[0]["st_value"]
        if not addr:
            return
        if self.verbose:
            print("[emu] calling JNI_OnLoad @0x%X" % addr)
        ret = self.call_func(addr, (self.vm_obj, 0))
        if self.verbose:
            print("[emu] JNI_OnLoad -> 0x%X" % (ret & 0xFFFFFFFF))

    def _fake_obj(self):
        p = self._jni_obj_seed
        self._jni_obj_seed += 0x40
        return p

    def _init_vm_globals(self):
        """真实环境中 JNI_OnLoad(vm) 会把 JavaVM* 存入 qword_466B90。
        OLLVM 块调度使该存储路径在模拟中不可达, 直接写入等价状态。"""
        self.uc.mem_write(0x466B90, struct.pack("<Q", self.vm_obj))

    # ---- JavaVM 实现 ----
    def _imp_jvm_DestroyJavaVM(self, emu, uc):
        return 0

    def _imp_jvm_AttachCurrentThread(self, emu, uc):
        p_env = uc.reg_read(UC_ARM64_REG_X1)
        if p_env:
            uc.mem_write(p_env, struct.pack("<Q", emu.env_ptr))
        return 0                                    # JNI_OK

    def _imp_jvm_DetachCurrentThread(self, emu, uc):
        return 0

    def _imp_jvm_GetEnv(self, emu, uc):
        p_env = uc.reg_read(UC_ARM64_REG_X1)
        if p_env:
            uc.mem_write(p_env, struct.pack("<Q", emu.env_ptr))
        return 0                                    # JNI_OK

    _imp_jvm_AttachCurrentThreadAsDaemon = _imp_jvm_AttachCurrentThread

    # ---- JNIEnv 分发 (标准 JNINativeInterface 0 基索引, 4 个 reserved) ----
    def _jni_dispatch(self, idx, uc):
        a = [uc.reg_read(UC_ARM64_REG_X0 + i) for i in range(8)]
        if idx == 4:                                # GetVersion
            return 0x00010006
        if idx == 6:                                # FindClass
            name = self.read_cstr(a[1])
            cls = self._fake_obj()
            self.jni_classes[cls] = name
            return cls
        if idx in (14, 15, 16, 227):                # ExceptionOccurred/Describe/
            return 0                                # Clear / ExceptionCheck
        if idx == 18:                               # PushLocalFrame
            return 0
        if idx == 19:                               # PopLocalFrame
            return a[1]
        if idx == 20 or idx == 24:                  # NewGlobalRef / NewLocalRef
            return a[1]
        if idx in (21, 22, 226):                    # DeleteGlobalRef/LocalRef/Weak
            return 0
        if idx == 23:                               # IsSameObject
            return 1 if a[1] == a[2] else 0
        if idx == 25:                               # EnsureLocalCapacity
            return 0
        if idx == 31:                               # IsInstanceOf
            return 1
        if idx == 30:                               # GetObjectClass
            cls = self.jni_classes.get(a[1])
            cls2 = self._fake_obj()
            self.jni_classes[cls2] = cls or "<unknown>"
            return cls2
        if idx in (32, 112):                        # GetMethodID / GetStaticMethodID
            name, sig = self.read_cstr(a[2]), self.read_cstr(a[3])
            cls = self.jni_classes.get(a[1], "<cls@0x%X>" % a[1])
            mid = self._fake_obj()
            self.jni_methods[mid] = (cls, name, sig)
            key = (cls, name)
            if key not in self._jni_seen:
                self._jni_seen.add(key)
                print("[jni] GetMethodID %s.%s%s" % (cls, name, sig))
            return mid
        if idx in (33, 34, 35, 113, 114, 115):      # Call(Object)Method/V/A + static
            mid = a[2]
            cls, name, sig = self.jni_methods.get(mid, ("?", "?", "?"))
            strat = self.java_strategies.get((cls, name))
            if strat is not None:
                val = strat(self, uc, a) if callable(strat) else strat
            else:
                key = ("c", cls, name)
                if key not in self._jni_seen:
                    self._jni_seen.add(key)
                    print("[jni] CALL %s.%s%s -> null" % (cls, name, sig))
                val = None
            if val is None:
                return 0
            if isinstance(val, bytes):
                return self._new_jstring(val)
            return self._new_jstring(str(val).encode())
        if 36 <= idx <= 59 or 116 <= idx <= 139:    # 数值 Call*Method 家族
            mid = a[2]
            cls, name, sig = self.jni_methods.get(mid, ("?", "?", "?"))
            strat = self.java_strategies.get((cls, name))
            if strat is None:
                key = ("cn", cls, name)
                if key not in self._jni_seen:
                    self._jni_seen.add(key)
                    print("[jni] CALLNUM %s.%s%s -> 0" % (cls, name, sig))
                return 0
            return int(strat(self, uc, a) if callable(strat) else strat)
        if idx in (60, 61, 62, 140, 141, 142):      # CallVoidMethod/V/A + static
            mid = a[2]
            cls, name, sig = self.jni_methods.get(mid, ("?", "?", "?"))
            key = ("v", cls, name)
            if key not in self._jni_seen:
                self._jni_seen.add(key)
                print("[jni] CALLVOID %s.%s%s" % (cls, name, sig))
            return 0
        if idx in (93, 143):                        # GetFieldID / GetStaticFieldID
            name, sig = self.read_cstr(a[2]), self.read_cstr(a[3])
            cls = self.jni_classes.get(a[1], "<cls@0x%X>" % a[1])
            fid = self._fake_obj()
            self.jni_fields[fid] = (cls, name, sig)
            key = ("f", cls, name)
            if key not in self._jni_seen:
                self._jni_seen.add(key)
                print("[jni] GetFieldID %s.%s : %s" % (cls, name, sig))
            return fid
        if idx in (94, 144):                        # GetObjectField / GetStaticObjectField
            cls, name, sig = self.jni_fields.get(a[2], ("?", "?", "?"))
            strat = self.java_strategies.get((cls, name))
            if strat is None:
                key = ("gf", cls, name)
                if key not in self._jni_seen:
                    self._jni_seen.add(key)
                    print("[jni] GETFIELD %s.%s : %s -> null" % (cls, name, sig))
                return 0
            val = strat(self, uc, a) if callable(strat) else strat
            if isinstance(val, (bytes, str)):
                return self._new_jstring(val if isinstance(val, bytes)
                                         else str(val).encode())
            return 0
        if idx in (99, 100, 149, 150):              # GetInt/LongField (+ static)
            cls, name, sig = self.jni_fields.get(a[2], ("?", "?", "?"))
            strat = self.java_strategies.get((cls, name))
            if strat is None:
                key = ("gf", cls, name)
                if key not in self._jni_seen:
                    self._jni_seen.add(key)
                    print("[jni] GETFIELD %s.%s : %s -> 0" % (cls, name, sig))
                return 0
            return int(strat(self, uc, a) if callable(strat) else strat)
        if idx == 166:                              # NewStringUTF
            return self._new_jstring(self.read_cstr(a[1]))
        if idx == 167:                              # GetStringUTFLength
            return len(self.jni_str_pool.get(a[1], b""))
        if idx == 168:                              # GetStringUTFChars
            jstr = a[1]
            data = self.jni_str_pool.get(jstr)
            if data is None:
                data = self.read_cstr(jstr)
            is_copy = a[2]
            if is_copy:
                uc.mem_write(is_copy, struct.pack("<B", 0))
            return self.write_cstr(data)
        if idx == 169:                              # ReleaseStringUTFChars
            return 0
        if idx == 170:                              # GetArrayLength
            return 0
        if idx == 175:                              # NewByteArray
            n = a[1]
            p = self.malloc(max(n, 16) + 32, zero=True)
            self.jni_arrays[p] = n
            return p
        if idx == 183:                              # GetByteArrayElements
            p = a[1]
            is_copy = a[2]
            if is_copy:
                uc.mem_write(is_copy, struct.pack("<B", 0))
            return p
        if idx == 191:                              # ReleaseByteArrayElements
            return 0
        if idx == 199:                              # GetByteArrayRegion(env, arr, start, len, buf)
            arr, start, ln, buf = a[1], a[2], a[3], a[4]
            if buf and ln:
                uc.mem_write(buf, bytes(uc.mem_read(arr + start, ln)))
            return 0
        if idx == 207:                              # SetByteArrayRegion
            return 0
        if idx == 214:                              # RegisterNatives
            return 0
        if idx == 218:                              # GetJavaVM
            uc.mem_write(a[1], struct.pack("<Q", self.vm_obj))
            return 0
        if idx == 228:                              # NewDirectByteBuffer(env, addr, cap)
            obj = self._fake_obj()
            self.jni_buffers[obj] = (a[1], a[2])
            return obj
        if idx == 229:                              # GetDirectBufferAddress
            return self.jni_buffers.get(a[1], (0, 0))[0]
        if idx == 230:                              # GetDirectBufferCapacity
            return self.jni_buffers.get(a[1], (0, 0))[1]
        key = idx
        if key not in self._jni_seen:
            self._jni_seen.add(key)
            print("[jni] STUB idx=%d -> 0" % idx)
        return 0

    def _new_jstring(self, data: bytes):
        p = self.write_cstr(data)
        self.jni_str_pool[p] = data
        return p

    def _default_virtual_files(self):
        return {
            b"/proc/version": b"Linux version 5.10.157-android13-4-00001-gXXXXXXXX "
                              b"(build@build) (Android (8508608)) #1 SMP PREEMPT\n",
            b"/proc/cpuinfo": b"Processor\t: AArch64 Processor rev 1 (aarch64)\n"
                              b"Hardware\t: Qualcomm Technologies, Inc SM7325\n",
            b"/sys/devices/system/cpu/online": b"0-7\n",
            b"/proc/self/cmdline": b"com.ss.android.ugc.aweme\x00",
            b"/system/build.prop": b"ro.build.version.release=13\n"
                                   b"ro.build.version.sdk=33\n"
                                   b"ro.product.model=SM-G780G\n"
                                   b"ro.product.brand=samsung\n",
        }

    # ==================================================================
    # 可变参数辅助 (aarch64 调用约定: X0-X7 + 栈)
    # ==================================================================
    def _call_args(self, uc, start=0):
        """从 X{start}..X7 + 栈读取前 16 个整型参数"""
        vals = []
        for i in range(start, 8):
            vals.append(uc.reg_read(UC_ARM64_REG_X0 + i))
        sp = uc.reg_read(UC_ARM64_REG_SP)
        for i in range(16 - len(vals)):
            (v,) = struct.unpack("<Q", bytes(uc.mem_read(sp + i * 8, 8)))
            vals.append(v)
        return vals

    def _do_printf(self, fmt, args):
        """简版 printf 格式化 (支持 d/i/u/x/X/s/c/l/ll/z/ld 及 %%)"""
        out = bytearray()
        ai = 0
        i = 0
        while i < len(fmt):
            c = fmt[i]
            if c != 0x25:  # '%'
                out += bytes([c])
                i += 1
                continue
            j = i + 1
            while j < len(fmt) and fmt[j:j + 1] in b"-+ #0123456789.*":
                j += 1
            conv = fmt[j:j + 1]
            spec = fmt[i:j + 1]
            if conv == b"%":
                out += b"%"
            elif ai < len(args):
                a = args[ai]
                ai += 1
                signed = b"d" in conv or b"i" in conv
                if conv in (b"s", b"ls"):
                    s = self.read_cstr(a)
                    out += spec.replace(b"s", b"s") % s if False else s
                elif conv in (b"c", b"lc"):
                    out += bytes([a & 0xFF])
                elif conv in (b"f", b"lf", b"g"):
                    out += (b"%f" % struct.unpack("<d", struct.pack("<Q", a))[0])
                else:
                    v = a & 0xFFFFFFFFFFFFFFFF
                    if signed and v >= (1 << 63):
                        v -= 1 << 64
                    if conv in (b"x", b"lx", b"llx", b"zx"):
                        out += spec % v if False else b"%x" % v
                    elif conv in (b"X", b"lX"):
                        out += b"%X" % v
                    else:
                        out += b"%d" % v
            i = j + 1
        return bytes(out)

    # ==================================================================
    # 导入实现
    # ==================================================================
    def _imp_unknown(self, emu, uc):
        pc = uc.reg_read(UC_ARM64_REG_PC)
        name = emu.shims.get(pc, ("?",))[0]
        if emu.verbose:
            print("[shim] STUB %s -> 0" % name)
        return 0

    # ---- 内存 ----
    def _imp_malloc(self, emu, uc):
        return emu.malloc(uc.reg_read(UC_ARM64_REG_X0))

    def _imp_calloc(self, emu, uc):
        n, sz = uc.reg_read(UC_ARM64_REG_X0), uc.reg_read(UC_ARM64_REG_X1)
        return emu.malloc(n * sz, zero=True)

    def _imp_free(self, emu, uc):
        return 0

    def _imp_realloc(self, emu, uc):
        old, size = uc.reg_read(UC_ARM64_REG_X0), uc.reg_read(UC_ARM64_REG_X1)
        p = emu.malloc(size, zero=True)
        if old:
            n = min(size, struct.unpack("<Q", bytes(uc.mem_read(old - 32, 8)))[0] or size)
            n = min(n, size)
            uc.mem_write(p, bytes(uc.mem_read(old, n)))
        return p

    def _imp_posix_memalign(self, emu, uc):
        pp, align, size = (uc.reg_read(r) for r in
                           (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2))
        p = emu.malloc(size + align)
        p = (p + align - 1) & ~(align - 1)
        uc.mem_write(pp, struct.pack("<Q", p))
        return 0

    def _imp_memalign(self, emu, uc):
        return emu.malloc(uc.reg_read(UC_ARM64_REG_X1) + uc.reg_read(UC_ARM64_REG_X0))

    def _imp_memcpy(self, emu, uc):
        d, s, n = (uc.reg_read(r) for r in
                   (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2))
        if n:
            uc.mem_write(d, bytes(uc.mem_read(s, n)))
        return d

    def _imp_memmove(self, emu, uc):
        return self._imp_memcpy(emu, uc)

    def _imp_memset(self, emu, uc):
        d, c, n = (uc.reg_read(r) for r in
                   (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2))
        if n:
            uc.mem_write(d, bytes([c & 0xFF]) * n)
        return d

    def _imp_memcmp(self, emu, uc):
        a, b, n = (uc.reg_read(r) for r in
                   (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2))
        x = bytes(uc.mem_read(a, n)) if n else b""
        y = bytes(uc.mem_read(b, n)) if n else b""
        return 0 if x == y else (1 if x > y else 0xFFFFFFFFFFFFFFFF)

    def _imp_memchr(self, emu, uc):
        a, c, n = (uc.reg_read(r) for r in
                   (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2))
        x = bytes(uc.mem_read(a, n)) if n else b""
        i = x.find(bytes([c & 0xFF]))
        return a + i if i >= 0 else 0

    def _imp___memcpy_chk(self, emu, uc):
        return self._imp_memcpy(emu, uc)

    def _imp___memmove_chk(self, emu, uc):
        return self._imp_memcpy(emu, uc)

    def _imp___memset_chk(self, emu, uc):
        return self._imp_memset(emu, uc)

    # ---- 字符串 ----
    def _imp_strlen(self, emu, uc):
        return len(emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0)))

    def _imp___strlen_chk(self, emu, uc):
        return self._imp_strlen(emu, uc)

    def _imp_strcmp(self, emu, uc):
        x, y = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0)), \
               emu.read_cstr(uc.reg_read(UC_ARM64_REG_X1))
        return 0 if x == y else (1 if x > y else 0xFFFFFFFFFFFFFFFF)

    def _imp_strncmp(self, emu, uc):
        a, b, n = (uc.reg_read(r) for r in
                   (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2))
        x, y = emu.read_cstr(a)[:n], emu.read_cstr(b)[:n]
        return 0 if x == y else (1 if x > y else 0xFFFFFFFFFFFFFFFF)

    def _imp_strcpy(self, emu, uc):
        d, s = uc.reg_read(UC_ARM64_REG_X0), uc.reg_read(UC_ARM64_REG_X1)
        uc.mem_write(d, emu.read_cstr(s) + b"\x00")
        return d

    def _imp_strncpy(self, emu, uc):
        d, s, n = (uc.reg_read(r) for r in
                   (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2))
        data = emu.read_cstr(s)[:n]
        uc.mem_write(d, data + b"\x00" * (n - len(data)))
        return d

    def _imp_strdup(self, emu, uc):
        s = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0))
        return emu.write_cstr(s)

    def _imp_strndup(self, emu, uc):
        s = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0))[:uc.reg_read(UC_ARM64_REG_X1)]
        return emu.write_cstr(s)

    def _imp_strcat(self, emu, uc):
        d, s = uc.reg_read(UC_ARM64_REG_X0), uc.reg_read(UC_ARM64_REG_X1)
        base = emu.read_cstr(d)
        uc.mem_write(d + len(base), emu.read_cstr(s) + b"\x00")
        return d

    def _imp_strchr(self, emu, uc):
        p, c = uc.reg_read(UC_ARM64_REG_X0), uc.reg_read(UC_ARM64_REG_X1) & 0xFF
        s = emu.read_cstr(p)
        i = s.find(bytes([c]))
        return p + i if i >= 0 else 0

    def _imp_strrchr(self, emu, uc):
        p, c = uc.reg_read(UC_ARM64_REG_X0), uc.reg_read(UC_ARM64_REG_X1) & 0xFF
        s = emu.read_cstr(p)
        i = s.rfind(bytes([c]))
        return p + i if i >= 0 else 0

    def _imp_strstr(self, emu, uc):
        p = uc.reg_read(UC_ARM64_REG_X0)
        s, sub = emu.read_cstr(p), emu.read_cstr(uc.reg_read(UC_ARM64_REG_X1))
        i = s.find(sub)
        return p + i if i >= 0 and sub else (p if sub else 0)

    def _imp_strcasestr(self, emu, uc):
        p = uc.reg_read(UC_ARM64_REG_X0)
        s, sub = emu.read_cstr(p).lower(), emu.read_cstr(uc.reg_read(UC_ARM64_REG_X1)).lower()
        i = s.find(sub)
        return p + i if i >= 0 and sub else (p if sub else 0)

    def _imp_strtok(self, emu, uc):
        # 简化: 仅按分隔符切割一次 (静态状态)
        s, delim = uc.reg_read(UC_ARM64_REG_X0), emu.read_cstr(uc.reg_read(UC_ARM64_REG_X1))
        if s:
            emu._tok = s
        else:
            s = getattr(emu, "_tok", 0)
            if not s:
                return 0
        data = emu.read_cstr(s)
        i = 0
        while i < len(data) and data[i:i + 1] in delim:
            i += 1
        start = s + i
        data = data[i:]
        j = 0
        while j < len(data) and data[j:j + 1] not in delim:
            j += 1
        if j == 0 and not data:
            emu._tok = 0
            return 0
        uc.mem_write(start + j, b"\x00")
        nxt = start + j + 1
        emu._tok = nxt if j < len(data) else 0
        return start

    def _imp_strtok_r(self, emu, uc):
        save = uc.reg_read(UC_ARM64_REG_X2)
        s = uc.reg_read(UC_ARM64_REG_X0) or struct.unpack(
            "<Q", bytes(uc.mem_read(save, 8)))[0]
        if not s:
            return 0
        delim = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X1))
        data = emu.read_cstr(s)
        i = 0
        while i < len(data) and data[i:i + 1] in delim:
            i += 1
        start = s + i
        data = data[i:]
        j = 0
        while j < len(data) and data[j:j + 1] not in delim:
            j += 1
        uc.mem_write(start + j, b"\x00")
        uc.mem_write(save, struct.pack("<Q", start + j + 1 if j < len(data) else 0))
        return start if j or data else 0

    def _imp_strcspn(self, emu, uc):
        s, rej = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0)), \
                 emu.read_cstr(uc.reg_read(UC_ARM64_REG_X1))
        i = 0
        while i < len(s) and s[i:i + 1] not in rej:
            i += 1
        return i

    # ---- 转换 ----
    def _imp_atoi(self, emu, uc):
        try:
            return int(emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0)).split()[0] or 0)
        except Exception:
            return 0

    def _imp_atoll(self, emu, uc):
        try:
            return int(emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0)).split()[0] or 0)
        except Exception:
            return 0

    def _imp_strtol(self, emu, uc):
        return self._imp_atoi(emu, uc)

    def _imp_strtoll(self, emu, uc):
        return self._imp_atoll(emu, uc)

    def _imp_strtoimax(self, emu, uc):
        return self._imp_atoll(emu, uc)

    def _imp_strtoull(self, emu, uc):
        try:
            return int(emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0)).split()[0] or 0)
        except Exception:
            return 0

    def _imp_strtod(self, emu, uc):
        try:
            import io
            v = float(emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0)).split()[0])
            return struct.unpack("<Q", struct.pack("<d", v))[0]
        except Exception:
            return 0

    def _imp_sscanf(self, emu, uc):
        # 简版: 处理 %d %u %x %s %lld %lx %[^"] 等
        s = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0))
        fmt = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X1))
        out_ptrs = self._call_args(uc, start=2)
        import re
        pattern = b""
        convs = []
        i = 0
        while i < len(fmt):
            if fmt[i:i + 1] == b"%":
                j = i + 1
                if fmt[j:j + 1] == b"*":
                    j += 1
                    star = True
                else:
                    star = False
                while j < len(fmt) and fmt[j:j + 1] in b"0123456789lhz":
                    j += 1
                conv = fmt[j:j + 1]
                if conv == b"d" or conv == b"i" or conv == b"u":
                    pattern += br"\s*(-?\d+)"
                    convs.append((conv, star))
                elif conv == b"x":
                    pattern += br"\s*([0-9a-fA-F]+)"
                    convs.append((conv, star))
                elif conv == b"s":
                    pattern += br"\s*(\S+)"
                    convs.append((conv, star))
                elif conv == b"c":
                    pattern += br"(.)"
                    convs.append((conv, star))
                elif conv == b"[":
                    k = fmt.find(b"]", j + 1)
                    pat = fmt[j + 2:k] if fmt[j + 1:j + 2] == b"^" else fmt[j + 1:k]
                    if fmt[j + 1:j + 2] == b"^":
                        pattern += b"([^" + pat + b"]*)"
                    else:
                        pattern += b"([" + pat + b"]*)"
                    convs.append((b"s", star))
                    j = k
                elif conv == b"%":
                    pattern += b"%"
                else:
                    pass
                i = j + 1
            else:
                pattern += re.escape(fmt[i:i + 1])
                i += 1
        m = re.match(pattern, s)
        if not m:
            return 0
        cnt = 0
        gi = 0
        for conv, star in convs:
            gi += 1
            if star:
                continue
            if gi > len(m.groups()):
                break
            val = m.group(gi)
            p = out_ptrs[cnt]
            cnt += 1
            if conv in (b"d", b"i"):
                uc.mem_write(p, struct.pack("<i", int(val)))
            elif conv == b"u":
                uc.mem_write(p, struct.pack("<I", int(val) & 0xFFFFFFFF))
            elif conv == b"x":
                uc.mem_write(p, struct.pack("<I", int(val, 16)))
            elif conv == b"s":
                uc.mem_write(p, val + b"\x00")
            elif conv == b"c":
                uc.mem_write(p, val)
        return cnt

    # ---- stdio ----
    def _imp_fopen(self, emu, uc):
        path = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0))
        mode = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X1))
        data = emu.virtual_files.get(path)
        if data is None:
            return 0
        fp = emu.next_vfs
        emu.next_vfs += 0x100
        uc.mem_write(fp, struct.pack("<QQQQ", VFS_BASE + 0x80, 0, len(data), 0))
        blob = emu.write_cstr(data)
        uc.mem_write(fp, struct.pack("<QQ", blob, len(data)))
        return fp

    def _imp_fread(self, emu, uc):
        buf, sz, n, fp = (uc.reg_read(r) for r in
                          (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2,
                           UC_ARM64_REG_X3))
        if not fp:
            return 0
        blob, total, pos = struct.unpack("<QQQ", bytes(uc.mem_read(fp, 24)))
        want = sz * n
        avail = max(total - pos, 0)
        take = min(want, avail)
        if take:
            uc.mem_write(buf, bytes(uc.mem_read(blob + pos, take)))
            uc.mem_write(fp + 16, struct.pack("<Q", pos + take))
        return take // sz if sz else 0

    def _imp_fwrite(self, emu, uc):
        return uc.reg_read(UC_ARM64_REG_X1) * uc.reg_read(UC_ARM64_REG_X2)

    def _imp_fclose(self, emu, uc):
        return 0

    def _imp_fflush(self, emu, uc):
        return 0

    def _imp_fprintf(self, emu, uc):
        return len(emu.read_cstr(uc.reg_read(UC_ARM64_REG_X1)))

    def _imp_printf(self, emu, uc):
        return len(emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0)))

    def _imp_vfprintf(self, emu, uc):
        return 0

    def _imp_fputc(self, emu, uc):
        return uc.reg_read(UC_ARM64_REG_X0)

    def _imp_vsnprintf(self, emu, uc):
        # bionic va_list: {stack_ptr, gr_top, vr_top, gr_offs, vr_offs}
        buf, size, fmt, va = (uc.reg_read(r) for r in
                              (UC_ARM64_REG_X0, UC_ARM64_REG_X1,
                               UC_ARM64_REG_X2, UC_ARM64_REG_X3))
        args = self._read_va_list(uc, va, max_args=12, fp=False)
        s = self._do_printf(emu.read_cstr(fmt), args)
        if buf and size:
            uc.mem_write(buf, s[:size - 1] + b"\x00")
        return len(s)

    def _imp___vsnprintf_chk(self, emu, uc):
        # (buf, size, flags, slen, fmt, va) -> 调整寄存器布局
        uc.reg_write(UC_ARM64_REG_X0, uc.reg_read(UC_ARM64_REG_X0))
        uc.reg_write(UC_ARM64_REG_X1, uc.reg_read(UC_ARM64_REG_X1))
        uc.reg_write(UC_ARM64_REG_X2, uc.reg_read(UC_ARM64_REG_X4))
        uc.reg_write(UC_ARM64_REG_X3, uc.reg_read(UC_ARM64_REG_X5))
        return self._imp_vsnprintf(emu, uc)

    def _imp___vsprintf_chk(self, emu, uc):
        uc.reg_write(UC_ARM64_REG_X1, 0xFFFFFFFF)
        uc.reg_write(UC_ARM64_REG_X2, uc.reg_read(UC_ARM64_REG_X3))
        uc.reg_write(UC_ARM64_REG_X3, uc.reg_read(UC_ARM64_REG_X4))
        return self._imp_vsnprintf(emu, uc)

    def _imp_asprintf(self, emu, uc):
        pp, fmt = uc.reg_read(UC_ARM64_REG_X0), uc.reg_read(UC_ARM64_REG_X1)
        args = self._call_args(uc, start=2)
        s = self._do_printf(emu.read_cstr(fmt), args)
        p = emu.write_cstr(s)
        uc.mem_write(pp, struct.pack("<Q", p))
        return len(s)

    def _imp_vasprintf(self, emu, uc):
        pp, fmt, va = (uc.reg_read(r) for r in
                       (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2))
        args = self._read_va_list(uc, va, 12, fp=False)
        s = self._do_printf(emu.read_cstr(fmt), args)
        p = emu.write_cstr(s)
        uc.mem_write(pp, struct.pack("<Q", p))
        return len(s)

    def _read_va_list(self, uc, va, max_args=8, fp=False):
        """读取 bionic va_list 结构中的 GP 参数"""
        if not va:
            return []
        sp0, gr_top, vr_top, gr_off, vr_off = struct.unpack(
            "<QQQii", bytes(uc.mem_read(va, 32)))
        args = []
        if gr_off < 0:
            base = gr_top + gr_off
            for i in range(min(max_args, (-gr_off) // 8)):
                (v,) = struct.unpack("<Q", bytes(uc.mem_read(base + i * 8, 8)))
                args.append(v)
        else:
            sp = sp0
            for i in range(max_args):
                (v,) = struct.unpack("<Q", bytes(uc.mem_read(sp + i * 8, 8)))
                args.append(v)
        return args

    # ---- errno / 系统 ----
    def _imp___errno(self, emu, uc):
        if not hasattr(emu, "_errno_ptr"):
            emu._errno_ptr = emu.malloc(8, zero=True)
        return emu._errno_ptr

    def _imp_abort(self, emu, uc):
        print("[emu] abort() at pc=0x%X" % uc.reg_read(UC_ARM64_REG_PC))
        self._dump_recent()
        raise EmuStop()

    def _imp___stack_chk_fail(self, emu, uc):
        print("[emu] __stack_chk_fail at pc=0x%X" % uc.reg_read(UC_ARM64_REG_PC))
        self._dump_recent()
        raise EmuStop()

    def _imp_getenv(self, emu, uc):
        name = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0))
        v = emu.env_vars.get(name)
        return emu.write_cstr(v) if v is not None else 0

    def _imp_sysconf(self, emu, uc):
        name = uc.reg_read(UC_ARM64_REG_X0)
        if name in (96, 97, 84, 85):     # _SC_NPROCESSORS_*
            return 8
        return 4096

    def _imp_getpagesize(self, emu, uc):
        return 4096

    def _imp_getpid(self, emu, uc):
        return 12345

    def _imp_getppid(self, emu, uc):
        return 1

    def _imp_gettid(self, emu, uc):
        return 1235

    def _imp_getuid(self, emu, uc):
        return 10200

    def _imp_uname(self, emu, uc):
        buf = uc.reg_read(UC_ARM64_REG_X0)
        fields = [b"Linux", b"localhost", b"5.10.157-android13",
                  b"#1 SMP PREEMPT", b"aarch64", b""]
        off = 0
        for f in fields:
            uc.mem_write(buf + off, f + b"\x00")
            off += 65 * 6 // 6  # utsname 字段宽 65
        return 0

    def _imp_sysinfo(self, emu, uc):
        return 0

    def _imp_getauxval(self, emu, uc):
        t = uc.reg_read(UC_ARM64_REG_X0)
        return 4096 if t in (6, 17) else 0   # AT_PAGESZ / AT_PAGESZ2

    def _imp_pthread_getspecific(self, emu, uc):
        return emu.tls_slots.get(uc.reg_read(UC_ARM64_REG_X0), 0)

    def _imp_pthread_setspecific(self, emu, uc):
        emu.tls_slots[uc.reg_read(UC_ARM64_REG_X0)] = uc.reg_read(UC_ARM64_REG_X1)
        return 0

    def _imp_pthread_key_create(self, emu, uc):
        if not hasattr(emu, "_next_key"):
            emu._next_key = 1
        k = emu._next_key
        emu._next_key += 1
        emu.tls_slots[k] = 0
        pp = uc.reg_read(UC_ARM64_REG_X0)
        if pp:
            uc.mem_write(pp, struct.pack("<I", k))
        return 0

    def _imp_pthread_once(self, emu, uc):
        ctrl, fn = uc.reg_read(UC_ARM64_REG_X0), uc.reg_read(UC_ARM64_REG_X1)
        if ctrl and bytes(uc.mem_read(ctrl, 4)) == b"\x00\x00\x00\x00" and fn:
            uc.mem_write(ctrl, b"\x01\x00\x00\x00")
            uc.reg_write(UC_ARM64_REG_X0, 0)
            uc.reg_write(UC_ARM64_REG_PC, fn)   # 直接进入 fn, 返回后自然回到调用者
            return REDIRECT
        return 0

    def _imp_dl_iterate_phdr(self, emu, uc):
        return 0

    def _imp_dlopen(self, emu, uc):
        return 0x8888

    def _imp_dlsym(self, emu, uc):
        return 0

    def _imp_dlclose(self, emu, uc):
        return 0

    def _imp___system_property_find(self, emu, uc):
        return 0

    def _imp___system_property_get(self, emu, uc):
        return 0

    def _imp___system_property_read(self, emu, uc):
        return 0

    def _imp_rand(self, emu, uc):
        return random.getrandbits(31)

    def _imp_srand(self, emu, uc):
        return 0

    def _now(self):
        """墙钟时间: freeze_ts 非空时返回冻结时间戳 (与 URL ts 保持一致)"""
        return float(self.freeze_ts) if self.freeze_ts is not None else time.time()

    def _imp_time(self, emu, uc):
        return int(self._now())

    def _imp_clock_gettime(self, emu, uc):
        # CLOCK_MONOTONIC(1)/RAW(4)/COARSE(6)/BOOTTIME(7) 保持真实流逝,
        # 其余 (REALTIME 系) 使用冻结墙钟
        clk = uc.reg_read(UC_ARM64_REG_X0)
        t = time.time() if clk in (1, 4, 6, 7) else self._now()
        uc.mem_write(uc.reg_read(UC_ARM64_REG_X1),
                     struct.pack("<qq", int(t), int((t % 1) * 1e9)))
        return 0

    def _imp_fork(self, emu, uc):
        return 4321   # 让逻辑走父分支

    def _imp_kill(self, emu, uc):
        return 0

    def _imp_prctl(self, emu, uc):
        return 0

    def _imp_sigaction(self, emu, uc):
        return 0

    def _imp_sigprocmask(self, emu, uc):
        return 0

    def _imp_sigemptyset(self, emu, uc):
        return 0

    def _imp_sigaddset(self, emu, uc):
        return 0

    def _imp_syscall(self, emu, uc):
        return 0

    def _imp_openlog(self, emu, uc):
        return 0

    def _imp_closelog(self, emu, uc):
        return 0

    def _imp_syslog(self, emu, uc):
        return 0

    def _imp_android_set_abort_message(self, emu, uc):
        msg = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0))
        print("[emu] ABORT MESSAGE: %r" % msg)
        return 0

    # ---- 网络 / 文件系统: 全部失败返回 ----
    def _imp_socket(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF  # -1

    def _imp_connect(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp_bind(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp_sendto(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp_recvfrom(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp_setsockopt(self, emu, uc):
        return 0

    def _imp_ioctl(self, emu, uc):
        return 0

    def _imp_close(self, emu, uc):
        return 0

    def _imp_read(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp_inet_addr(self, emu, uc):
        return 0x0100007F

    def _imp_access(self, emu, uc):
        path = emu.read_cstr(uc.reg_read(UC_ARM64_REG_X0))
        return 0 if path in emu.virtual_files else 0xFFFFFFFFFFFFFFFF

    def _imp_stat(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp_lstat(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp_fstat(self, emu, uc):
        fp = uc.reg_read(UC_ARM64_REG_X0)
        st = uc.reg_read(UC_ARM64_REG_X1)
        if fp >= VFS_BASE:
            _, _, total, _ = struct.unpack("<QQQQ", bytes(uc.mem_read(fp, 32)))
            uc.mem_write(st + 32, struct.pack("<Q", total))  # st_size 偏移(近似)
            return 0
        return 0xFFFFFFFFFFFFFFFF

    def _imp_fstatat(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp_mkdir(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp_remove(self, emu, uc):
        return 0

    def _imp_unlink(self, emu, uc):
        return 0

    def _imp_readlink(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp_open_2(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp___read_chk(self, emu, uc):
        return 0xFFFFFFFFFFFFFFFF

    def _imp_mmap(self, emu, uc):
        size = uc.reg_read(UC_ARM64_REG_X1)
        return emu.malloc(max(size, PAGE), zero=True)

    def _imp_munmap(self, emu, uc):
        return 0

    def _imp_mprotect(self, emu, uc):
        return 0

    # ---- pthread 其余: 全部空操作 ----
    def _imp_pthread_mutex_init(self, emu, uc):
        return 0

    def _imp_pthread_mutex_lock(self, emu, uc):
        return 0

    def _imp_pthread_mutex_unlock(self, emu, uc):
        return 0

    def _imp_pthread_mutex_trylock(self, emu, uc):
        return 0

    def _imp_pthread_mutex_destroy(self, emu, uc):
        return 0

    def _imp_pthread_mutexattr_init(self, emu, uc):
        return 0

    def _imp_pthread_mutexattr_settype(self, emu, uc):
        return 0

    def _imp_pthread_mutexattr_destroy(self, emu, uc):
        return 0

    def _imp_pthread_rwlock_rdlock(self, emu, uc):
        return 0

    def _imp_pthread_rwlock_wrlock(self, emu, uc):
        return 0

    def _imp_pthread_rwlock_unlock(self, emu, uc):
        return 0

    def _imp_pthread_cond_signal(self, emu, uc):
        cond = uc.reg_read(UC_ARM64_REG_X0)
        q = emu.cond_waiters.get(cond)
        if q:
            emu.ready_ctxs.append((q.pop(0), 0))
        else:
            emu.cond_signals[cond] = emu.cond_signals.get(cond, 0) + 1
        return 0

    def _imp_pthread_cond_broadcast(self, emu, uc):
        cond = uc.reg_read(UC_ARM64_REG_X0)
        for ctx in emu.cond_waiters.pop(cond, []):
            emu.ready_ctxs.append((ctx, 0))
        return 0

    def _imp_pthread_cond_destroy(self, emu, uc):
        return 0

    # ==================================================================
    # 协作式线程调度
    # ==================================================================
    def _switch_to_thread(self, uc, routine, arg, push_ctx=True):
        """保存当前上下文并切换到线程例程 (在 hook 内做上下文切换)"""
        if push_ctx:
            self.ctx_stack.append(uc.context_save())
        base = THREAD_BASE + (self.thread_count % 256) * 0x1_0000
        self.thread_count += 1
        uc.reg_write(UC_ARM64_REG_SP, base + THREAD_STACK_SIZE - 0x1000)
        uc.reg_write(UC_ARM64_REG_X0, arg & 0xFFFFFFFFFFFFFFFF)
        uc.reg_write(UC_ARM64_REG_X30, RET_MAGIC)
        uc.reg_write(UC_ARM64_REG_PC, routine)

    def _schedule_pending(self, uc):
        """在阻塞点 (futex wait / join / cond wait) 同步运行所有待运行线程"""
        if self.pending_threads:
            routine, arg = self.pending_threads.pop(0)
            self._switch_to_thread(uc, routine, arg, push_ctx=True)
            return True
        return False

    def _imp_pthread_create(self, emu, uc):
        # bionic: pthread_create(thread, attr, start_routine, arg)
        routine, arg = uc.reg_read(UC_ARM64_REG_X2), uc.reg_read(UC_ARM64_REG_X3)
        emu.pending_threads.append((routine, arg))
        return 0        # 返回 0 = 成功, 非 0 会让 std::thread 抛 system_error

    def _imp_pthread_join(self, emu, uc):
        ret_ptr = uc.reg_read(UC_ARM64_REG_X1)
        uc.reg_write(UC_ARM64_REG_X0, 0)
        uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
        if emu._schedule_pending(uc):
            return REDIRECT
        if ret_ptr:
            uc.mem_write(ret_ptr, struct.pack("<Q", emu.last_thread_ret))
        return 0

    def _imp_pthread_cond_wait(self, emu, uc):
        return self._cond_block(emu, uc, False)

    def _imp_pthread_cond_timedwait(self, emu, uc):
        # 初始化线程的 timedwait 谓词在模拟环境中永远不满足, 会无限乒乓。
        # 全局计数熔断: 超限后强制当前线程"返回" (PC=RET_MAGIC 走调度器),
        # 让主线程继续推进到自己的收尾路径。
        self._tw_total += 1
        if self._tw_total > 100000:
            print("[emu] timedwait runaway cut x%d (lr=0x%X) -> force thread exit"
                  % (self._tw_total, uc.reg_read(UC_ARM64_REG_X30)))
            self._tw_total = 0
            uc.reg_write(UC_ARM64_REG_PC, RET_MAGIC)
            return REDIRECT
        return self._cond_block(emu, uc, True)

    def _cond_block(self, emu, uc, timed):
        """条件变量等待: 有预 signal 则立即返回; 否则挂起当前上下文并让出 CPU。
        让出前先探测可运行体, 无则不做任何上下文保存 (避免 churn):
        timed 返回 ETIMEDOUT (由自旋检测兜底), plain 判死锁停机。"""
        cond = uc.reg_read(UC_ARM64_REG_X0)
        if emu.cond_signals.get(cond, 0) > 0:
            emu.cond_signals[cond] -= 1
            emu._spin_count = 0
            return 0
        if not (emu.pending_threads or emu.ready_ctxs or emu.ctx_stack):
            if timed:
                emu._stall += 1
                if emu._stall > 150000:
                    # 空转超限: 假装被 signal 打破循环, 让初始化线程继续推进
                    # (后续真正的死锁由 plain wait 的死锁检测兜底)
                    print("[emu] stall cut: %d x timedwait-timeout -> fake signal"
                          % emu._stall)
                    emu._stall = 0
                    return 0
                return 110                            # ETIMEDOUT
            print("[emu] cond deadlock cond=0x%X lr=0x%X" % (
                cond, uc.reg_read(UC_ARM64_REG_X30)))
            print("[emu] state %s" % emu._emu_state())
            raise EmuStop()
        # 挂起: PC 先推进到调用返回点再保存上下文, 恢复时即从 wait 返回 (x0=0)
        uc.reg_write(UC_ARM64_REG_X0, 0)
        uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
        ctx = uc.context_save()
        emu.cond_waiters.setdefault(cond, []).append(ctx)
        if emu.pending_threads:
            routine, arg = emu.pending_threads.pop(0)
            emu._switch_to_thread(uc, routine, arg, push_ctx=False)
        elif emu.ready_ctxs:
            c, r = emu.ready_ctxs.popleft()
            uc.context_restore(c)
            uc.reg_write(UC_ARM64_REG_X0, r)
        else:
            c = emu.ctx_stack.pop()
            uc.context_restore(c)
            uc.reg_write(UC_ARM64_REG_X0, 0)
        return REDIRECT

    def _emu_state(self):
        return ("pending=%d ready=%d stacked=%d waiting={%s} threads=%d "
                "spin=%d shims=%d" % (
                    len(self.pending_threads), len(self.ready_ctxs),
                    len(self.ctx_stack),
                    ",".join("0x%X:%d" % (k, len(v))
                             for k, v in self.cond_waiters.items()),
                    self.thread_count, self._spin_count, self._shim_calls))

    def _print_heartbeat(self):
        print("[emu] heartbeat %s recent=[%s]" % (
            self._emu_state(),
            " ".join(collections.OrderedDict.fromkeys(
                list(self.shim_hist)[-10:]))))

    def _imp_pthread_detach(self, emu, uc):
        return 0

    def _imp_pthread_self(self, emu, uc):
        return 0x1234

    def _imp_pthread_key_delete(self, emu, uc):
        return 0

    # ---- C++ 异常 ----
    def _imp___cxa_atexit(self, emu, uc):
        if not hasattr(emu, "atexit_list"):
            emu.atexit_list = []
        emu.atexit_list.append(uc.reg_read(UC_ARM64_REG_X0))
        return 0

    def _imp___cxa_finalize(self, emu, uc):
        return 0

    def _imp___cxa_thread_atexit_impl(self, emu, uc):
        return 0

    def _imp___cxa_begin_catch(self, emu, uc):
        return uc.reg_read(UC_ARM64_REG_X0)

    def _imp___cxa_end_catch(self, emu, uc):
        return 0

    def _imp___cxa_allocate_exception(self, emu, uc):
        return emu.malloc(uc.reg_read(UC_ARM64_REG_X0) + 64)

    def _imp___cxa_throw(self, emu, uc):
        # 抛异常: 简化为终止当前路径
        print("[emu] __cxa_throw at pc=0x%X" % uc.reg_read(UC_ARM64_REG_PC))
        self._dump_recent()
        raise EmuStop()

    def _imp___gxx_personality_v0(self, emu, uc):
        return 0

    def _imp___cxa_begin_cleanup(self, emu, uc):
        return 0

    def _imp___cxa_type_match(self, emu, uc):
        return 0

    # ==================================================================
    # SVC 系统调用 (arm64 Linux ABI, nr 在 X8)
    # ==================================================================
    def _do_syscall(self, nr, uc):
        a = [uc.reg_read(UC_ARM64_REG_X0 + i) for i in range(6)]
        if nr == 101:                                   # nanosleep
            self._spin_count += 1
            if self._spin_count == 300000:
                print("[emu] idle-spin warn: nanosleep x%d, pc=0x%X" % (
                    self._spin_count, uc.reg_read(UC_ARM64_REG_PC)))
            elif self._spin_count > 300000:
                print("[emu] idle-spin stop: nanosleep x%d" % self._spin_count)
                uc.emu_stop()
            return 0
        self._spin_count = 0
        if nr == 63:                                    # read
            return self._sys_read(uc, a)
        if nr == 64:                                    # write
            return a[2]
        if nr == 66:                                    # writev
            return 0
        if nr == 98:                                    # futex
            op = a[1] & 0x7F
            if op in (0, 9, 6, 12):                     # WAIT / WAIT_BITSET / LOCK_PI / ...
                uc.reg_write(UC_ARM64_REG_X0, 0)
                uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_PC) + 4)
                if self._schedule_pending(uc):
                    self._pc_advanced = True            # PC 已推进
                    return 0
            return 0
        if nr == 113:                                   # clock_gettime
            clk = a[0]
            t = time.time() if clk in (1, 4, 6, 7) else self._now()
            uc.mem_write(a[1], struct.pack("<qq", int(t), int(t % 1 * 1e9)))
            return 0
        if nr == 123:                                   # sched_getaffinity
            if a[2] >= 8:
                uc.mem_write(a[2], b"\xff")
            return 8
        if nr == 129 or nr == 131:                      # kill / tgkill
            return 0
        if nr == 56:                                    # openat
            return self._sys_openat(uc, a)
        if nr == 57:                                    # close
            return 0
        if nr == 48:                                    # faccessat
            path = self.read_cstr(a[1])
            return 0 if path in self.virtual_files else 0xFFFFFFFFFFFFFFFF
        if nr == 78:                                    # readlinkat
            return 0xFFFFFFFFFFFFFFFF
        if nr == 79:                                    # fstatat
            return 0xFFFFFFFFFFFFFFFF
        if nr == 160:                                   # uname
            fields = [b"Linux", b"localhost", b"5.10.157-android13",
                      b"#1 SMP PREEMPT", b"aarch64"]
            for i, f in enumerate(fields):
                uc.mem_write(a[0] + i * 65, f + b"\x00")
            return 0
        if nr == 169:                                   # gettimeofday
            t = self._now()
            uc.mem_write(a[0], struct.pack("<qq", int(t), int(t % 1 * 1e6)))
            return 0
        if nr == 172:                                   # getpid
            return 12345
        if nr == 178:                                   # gettid
            return 1235
        if nr == 96:                                    # set_tid_address
            return 1235
        if nr in (222, 226, 233, 227, 229):             # mmap/mprotect/madvise/...
            if nr == 222:
                return self.malloc(max(a[1], PAGE), zero=True)
            return 0
        if nr == 215:                                   # munmap
            return 0
        if nr == 29:                                    # ioctl
            return 0
        if nr == 278:                                   # getrandom
            n = min(a[1], 256)
            uc.mem_write(a[0], bytes(random.getrandbits(8) for _ in range(n)))
            return n
        if nr == 220:                                   # clone -> 不支持
            print("[emu] SVC clone attempted -> denied")
            return 0xFFFFFFFFFFFFFFFF
        if self.verbose:
            print("[emu] SVC nr=%d -> 0 (default)" % nr)
        return 0

    def _sys_read(self, uc, a):
        fd, buf, n = a
        blob = self.fd_table.get(fd) if hasattr(self, "fd_table") else None
        if blob is None:
            return 0xFFFFFFFFFFFFFFFF
        pos = self.fd_pos.get(fd, 0)
        take = blob[pos:pos + n]
        if take:
            uc.mem_write(buf, take)
        self.fd_pos[fd] = pos + len(take)
        return len(take)

    def _sys_openat(self, uc, a):
        path = self.read_cstr(a[1])
        data = self.virtual_files.get(path)
        if data is None:
            return 0xFFFFFFFFFFFFFFFF
        if not hasattr(self, "fd_table"):
            self.fd_table, self.fd_pos, self._next_fd = {}, {}, 16
        fd = self._next_fd
        self._next_fd += 1
        self.fd_table[fd] = data
        self.fd_pos[fd] = 0
        return fd

    # ==================================================================
    # 高层接口
    # ==================================================================
    def call_http_callback(self, url, ctx=None):
        """调用 sub_2E01B8(url, req_info); 返回原始 "\\r\\n" 缓冲。

        实测数据流 (0x2E01F0 STP X1,X0,[X19,#0x18] + sub_2E3ABC):
          a1 = URL 字符串
          a2 = 请求头描述串, "name\\r\\nvalue\\r\\nname\\r\\nvalue..." 交替格式
               (sub_2DFA10 按 \\r\\n 切分成 name/value 对; 输出同格式)
        """
        SUB_2E01B8 = 0x2E01B8
        uptr = self.write_cstr(url)
        if ctx is None:
            ctx = self.write_cstr(b"")
        elif isinstance(ctx, str):
            ctx = self.write_cstr(ctx.encode())
        elif isinstance(ctx, bytes):
            ctx = self.write_cstr(ctx)
        else:                                   # 数字: 视为已分配指针
            pass
        # 清掉 JNI_OnLoad 阶段遗留的阻塞上下文, 避免主调用返回后误调度
        self.pending_threads.clear()
        self.ready_ctxs.clear()
        self.ctx_stack.clear()
        self.cond_waiters.clear()
        self.cond_signals.clear()
        self._tw_total = 0
        ret = self.call_func(SUB_2E01B8, (uptr, ctx))
        if not ret:
            return b""
        return self.read_cstr(ret)


class EmuStop(Exception):
    pass


def parse_header_buffer(buf: bytes):
    """sub_2DFC80 格式: name "\\r\\n" value "\\r\\n" ... -> dict"""
    parts = buf.split(b"\r\n")
    headers = {}
    i = 0
    while i + 1 < len(parts):
        name = parts[i].decode("utf-8", "replace")
        value = parts[i + 1].decode("utf-8", "replace")
        headers[name] = value
        i += 2
    return headers


if __name__ == "__main__":
    import sys
    import faulthandler
    import traceback
    sys.stdout.reconfigure(line_buffering=True)
    faulthandler.enable()
    so = r"E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so"
    budget = int(sys.argv[1]) if len(sys.argv) > 1 else 2_000_000_000
    try:
        emu = MetasecEmu(so, verbose=True, max_instr=budget)
    except Exception:
        traceback.print_exc()
        sys.exit(1)
    emu.trace_on = False
    # 关键路径观察点: VM 执行 / 输入注入 / 头部序列化
    for a, n in {
        0x2E3904: "VM_EXEC",
        0x2E2B34: "SET_INPUT",
        0x2E39F0: "VM_RESULT",
        0x2E0120: "SUB_2E0120",
        0x2E3ABC: "SUB_2E3ABC",
        0x2E3AC8: "SUB_2E3AC8",
        0x17FF48: "SUB_17FF48",
        0x2DFA10: "SUB_2DFA10",
    }.items():
        emu.add_watch(a, n)
    emu.add_dump_watch(0x2DFC80, "SERIALIZE", 0x80)   # 结果容器内容
    emu.add_sample_watch(0x188428, "VM_LOOP", 2000000)  # VM 解释器推进采样

    # ---- 探针: 双引擎状态诊断 + 按需强制就绪 ----
    import struct as _s
    _probe_state = {"force": True}
    SINGLE = 0x46AC78

    def _rd(uc_, a, n):
        return bytes(uc_.mem_read(a, n))

    def _rq(uc_, a):
        return _s.unpack("<Q", _rd(uc_, a, 8))[0]

    def _dump_engine(uc_, tag, p):
        if not p:
            print("[probe] %s: NULL" % tag)
            return
        try:
            vt = _rq(uc_, p)
            flag48 = _rd(uc_, p + 48, 8).hex()
            print("[probe] %s obj=0x%X vt=0x%X flag48=%s head=%s"
                  % (tag, p, vt, flag48, _rd(uc_, p, 0x40).hex()))
        except Exception as e:
            print("[probe] %s obj=0x%X read fail %r" % (tag, p, e))

    def _probe_2e0188(uc_, address, size, ud):
        # sub_2E0188: v2 = *(single+24); if (v2[48]) vtable+88 else 失败(写1.0f)
        x0 = uc_.reg_read(UC_ARM64_REG_X0)
        try:
            e24 = _rq(uc_, x0 + 24)
            if e24:
                b48 = _rd(uc_, e24 + 48, 1)[0]
                if not _probe_state.get("dumped24"):
                    _probe_state["dumped24"] = True
                    _dump_engine(uc_, "EXEC-ENG(+24)", e24)
                if _probe_state["force"] and b48 == 0:
                    uc_.mem_write(e24 + 48, b"\x01")
                    print("[probe] 2E0188 eng24=0x%X byteflag 0 -> 1 (FORCED)" % e24)
                else:
                    print("[probe] 2E0188 eng24=0x%X byteflag=%d" % (e24, b48))
            else:
                print("[probe] 2E0188 single=0x%X eng24=NULL!!" % x0)
        except Exception as e:
            print("[probe] 2E0188 fail %r" % e)

    def _probe_2dfa10(uc_, address, size, ud):
        # sub_2DFA10(result_obj=x0, str=a2=x1): 按 \r\n 切分成 name/value 对
        x0 = uc_.reg_read(UC_ARM64_REG_X0)
        x1 = uc_.reg_read(UC_ARM64_REG_X1)
        try:
            s = _rd(uc_, x1, 4096).split(b"\x00")[0]
            print("[probe] 2DFA10 out=0x%X parse-input(len=%d)=0x%X %r"
                  % (x0, len(s), x1, s[:400]))
        except Exception as e:
            print("[probe] 2DFA10 fail %r" % e)

    def _probe_2e2b34(uc_, address, size, ud):
        # sub_2E2B34(result@X0, a2@X2, a3@W3, a4@X8) __usercall:
        #   eng=*(result+16); if(eng[48]) { if(*(a2+24)) eng->vt[96](eng,...) else fail }
        #   else { *(a4+32)=1.0f; *a4=0; *(a4+16)=0 }  返回值=result 原样
        x0 = uc_.reg_read(UC_ARM64_REG_X0)
        x2 = uc_.reg_read(UC_ARM64_REG_X2)
        x8 = uc_.reg_read(UC_ARM64_REG_X8)
        try:
            e16 = _rq(uc_, x0 + 16)
        except Exception:
            e16 = 0
        # 引擎指针有效性: 代码/数据段 <0x4800000 或 堆 0x10000000~0x80000000
        valid = (0x1000 < e16 < 0x4800000) or (0x10000000 < e16 < 0x80000000)
        if not valid:
            # 参数错位 (OLLVM 跳板恢复导致): result 是字符串缓冲, 跳过本调用避免崩溃。
            # 反编译确认返回值仅 = result 原样, 后续 2DFC80/2E39F0 不依赖本函数副作用。
            print("[probe] 2E2B34 result=0x%X eng16=0x%X INVALID x2=0x%X x8=0x%X -> SKIP (PC=LR)"
                  % (x0, e16, x2, x8))
            try:
                print("[probe] 2E2B34 result mem: %r" % bytes(uc_.mem_read(x0, 64)))
            except Exception:
                pass
            lr = uc_.reg_read(UC_ARM64_REG_X30)
            uc_.reg_write(UC_ARM64_REG_X0, x0)
            uc_.reg_write(UC_ARM64_REG_PC, lr)
            return
        if not _probe_state.get("dumped16"):
            _probe_state["dumped16"] = True
            _dump_engine(uc_, "INPUT-ENG(+16)", e16)
        if e16:
            f = _rq(uc_, e16 + 48)
            if _probe_state["force"] and f != 1:
                uc_.mem_write(e16 + 48, _s.pack("<Q", 1))
                print("[probe] 2E2B34 eng16=0x%X flag 0x%X -> 1 (FORCED)" % (e16, f))
        if x2:
            try:
                d24 = _rq(uc_, x2 + 24)
                print("[probe] 2E2B34 a2=0x%X dataPtr(a2+24)=0x%X" % (x2, d24))
            except Exception:
                print("[probe] 2E2B34 a2=0x%X (unreadable)" % x2)

    def _probe_2e311c(uc_, address, size, ud):
        print("[probe] 2E311C 命中: 输入为空失败路径 (a2=0x%X)" % uc_.reg_read(UC_ARM64_REG_X2))

    # ---- run18 诊断: VM 程序集构建 + 执行覆盖 + shim 序列 ----
    COV = {"on": False, "pcs": set()}

    def _blk_cov(uc_, address, size, ud):
        if COV["on"]:
            COV["pcs"].add(address)
        # 原地解密检测: 2976E4/297D10 记录的输入缓冲被改写时打印明文
        if COV.get("pend"):
            still = []
            for tag, a, n, old in COV["pend"]:
                try:
                    new = bytes(uc_.mem_read(a, n))
                except Exception:
                    continue
                if new != old:
                    print("[probe] %s decrypt-OUT @0x%X len=%d: %s | %r"
                          % (tag, a, n, new[:96].hex(), new[:80]))
                else:
                    still.append((tag, a, n, old))
            COV["pend"] = still

    emu.uc.hook_add(UC_HOOK_BLOCK, _blk_cov)

    def _probe_2e2c78(uc_, address, size, ud):
        print("[probe] 2E2C78 ctor enter x0=0x%X" % uc_.reg_read(UC_ARM64_REG_X0))

    def _probe_297d10(uc_, address, size, ud):
        x0 = uc_.reg_read(UC_ARM64_REG_X0)
        x1 = uc_.reg_read(UC_ARM64_REG_X1)
        try:
            n = min(x1, 256)
            blob = bytes(uc_.mem_read(x0, n))
            print("[probe] 297D10 decrypt-in len=%d: %s" % (n, blob[:64].hex()))
            COV.setdefault("pend", []).append(("297D10", x0, n, blob))
        except Exception as e:
            print("[probe] 297D10 fail %r" % e)

    def _probe_2976e4(uc_, address, size, ud):
        x0 = uc_.reg_read(UC_ARM64_REG_X0)
        x1 = uc_.reg_read(UC_ARM64_REG_X1)
        try:
            n = min(x1, 32)
            blob = bytes(uc_.mem_read(x0, n))
            print("[probe] 2976E4 decrypt-in len=%d: %s" % (n, blob.hex()))
            COV.setdefault("pend", []).append(("2976E4", x0, n, blob))
        except Exception as e:
            print("[probe] 2976E4 fail %r" % e)

    def _probe_2e3904_cov(uc_, address, size, ud):
        # sub_2E3904 实为寄存器备份垫片 (空转, 无副作用):
        #   SUB SP,#0x40; STP X0..X30 → BL 2E3924(返回 BL 下一条) → BR (X0+0x34)=0x2E3950
        #   → 0x2E3950: BL 2E3924 → BR (X0+8)=0x2E395C 恢复块 → 恢复 X0-X3/X6/X7/X29/X30,
        #   X8=*(X19+0x188), X2=*(X19+0x160), RET。
        # 必须让指令自然执行 (任何 PC/寄存器操纵都会把执行流带飞)。
        # 真正的 VM 执行在 sub_2E39A8: BL 2E0188(single, ctx, 369) → vtable+88 → B 2DFC80。
        if not COV.get("dumped_single"):
            COV["dumped_single"] = True
            try:
                single = bytes(uc_.mem_read(0x46AC78, 0x40))
                print("[probe] SINGLE 46AC78: %s" % single.hex())
            except Exception as e:
                print("[probe] single dump fail %r" % e)

    def _probe_2e39f0_cov(uc_, address, size, ud):
        # VM_RESULT: 关闭覆盖并输出执行覆盖 + shim 序列
        if COV["on"]:
            COV["on"] = False
            pcs = sorted(COV["pcs"])
            print("[probe] VM exec coverage: %d blocks" % len(pcs))
            with open(r".ida-mcp\vm_exec_pcs.txt", "w") as f:
                f.write("\n".join("%X" % p for p in pcs))
            print("[probe] VM exec shim seq (%d): %s" % (
                len(emu.shim_hist), " ".join(emu.shim_hist)))

    # 写入党监控: X-Neptune 输出缓冲写入点回溯
    def _wr_watch(uc_, access, address, size, value, ud):
        pc = uc_.reg_read(UC_ARM64_REG_PC)
        lr = uc_.reg_read(UC_ARM64_REG_X30)
        COV["wr"] = COV.get("wr", 0) + 1
        if COV["wr"] <= 80:
            print("[wr] addr=0x%X sz=%d val=0x%X pc=0x%X lr=0x%X"
                  % (address, size, value, pc, lr))

    emu.uc.hook_add(UC_HOOK_MEM_WRITE, _wr_watch,
                    begin=0x3006B490, end=0x3006B4C0)

    emu.uc.hook_add(UC_HOOK_CODE, _probe_2e0188, begin=0x2E0188, end=0x2E0188)
    emu.uc.hook_add(UC_HOOK_CODE, _probe_2dfa10, begin=0x2DFA10, end=0x2DFA10)
    emu.uc.hook_add(UC_HOOK_CODE, _probe_2e2b34, begin=0x2E2B34, end=0x2E2B34)
    emu.uc.hook_add(UC_HOOK_CODE, _probe_2e311c, begin=0x2E311C, end=0x2E311C)
    emu.uc.hook_add(UC_HOOK_CODE, _probe_2e2c78, begin=0x2E2C78, end=0x2E2C78)
    emu.uc.hook_add(UC_HOOK_CODE, _probe_297d10, begin=0x297D10, end=0x297D10)
    emu.uc.hook_add(UC_HOOK_CODE, _probe_2976e4, begin=0x2976E4, end=0x2976E4)
    emu.uc.hook_add(UC_HOOK_CODE, _probe_2e3904_cov, begin=0x2E3904, end=0x2E3904)
    emu.uc.hook_add(UC_HOOK_CODE, _probe_2e39f0_cov, begin=0x2E39F0, end=0x2E39F0)
    import atexit
    atexit.register(lambda: print("=== PY EXIT ==="))
    t0 = time.time()

    TEST_URL = (b"https://aweme.snssdk.com/aweme/v1/general/search/single/"
                b"?keyword=test&offset=0&count=10&search_source=normal_search"
                b"&device_id=3839455012295091&iid=17978832456789&aid=1128"
                b"&version_code=400900&device_type=LE2110&device_brand=OnePlus"
                b"&ts=1780159735&_rticket=1780159735000&cdid=12345678-1234-1234-1234-123456789012")
    # a2 = 请求头描述串 (name\r\nvalue 交替) — cronet 真实传入的格式 (35 个头名)
    TEST_HEADERS = (
        b"host\r\naweme.snssdk.com\r\n"
        b"user-agent\r\ncom.ss.android.ugc.aweme/400901 (Linux; U; Android 14; zh_CN; LE2110; Build/RKQ1.211119.001;)\r\n"
        b"accept-encoding\r\ngzip\r\n"
        b"cookie\r\ninstall_id=17978832456789; ttreq=1$abc123; odin_tt=abcdef123456\r\n"
        b"sdk-version\r\n2\r\n"
        b"aid\r\n1128\r\n"
        b"x-tt-trace-tag\r\nid=00\r\n"
        b"x-ss-req-ticket\r\n1780159735000\r\n"
        b"accept\r\napplication/json\r\n"
        b"content-type\r\napplication/x-www-form-urlencoded\r\n"
        b"x-ss-dp\r\n1128\r\n"
        b"pass-through\r\nx-gorgon|x-khronos|x-ladon|x-argus|x-gorgon\r\n"
    )
    try:
        emu.trace.clear()
        # emu.set_trace(True)     # 需要轨迹分析时打开 (影响性能)
        buf = emu.call_http_callback(TEST_URL, TEST_HEADERS)
        print("shim seq (%d): %s" % (len(emu.shim_hist),
                                     " ".join(emu.shim_hist)))
        print("elapsed %.2fs" % (time.time() - t0))
        ret = emu.uc.reg_read(UC_ARM64_REG_X0)
        print("ret ptr = 0x%X" % ret)
        if ret:
            print("ret dump: %s" % bytes(emu.uc.mem_read(ret, 96)).hex())
        print("instrs=%d" % len(emu.trace))
        with open(r".ida-mcp\trace_2E01B8.txt", "w") as f:
            f.write(" ".join("%X" % p for p in emu.trace))
        print("tail pcs: " + " ".join("%X" % p for p in emu.trace[-80:]))
        if not buf:
            print("EMPTY result; recent pcs:")
            emu._dump_recent()
        print("RAW (%d bytes): %r" % (len(buf), buf[:2000]))
        for k, v in parse_header_buffer(buf).items():
            print("%s: %s" % (k, v))
        # ---- 第二次调用: 验证引擎热身后能否产出 ----
        print("=== CALL 2 ===")
        buf2 = emu.call_http_callback(TEST_URL, TEST_HEADERS)
        print("RAW2 (%d bytes): %r" % (len(buf2), buf2[:2000]))
        for k, v in parse_header_buffer(buf2).items():
            print("2|%s: %s" % (k, v))
    except Exception as e:
        print("FAILED: %r args=%r" % (e, getattr(e, "args", None)))
        print("pc=0x%X lr=0x%X sp=0x%X" % (
            emu.uc.reg_read(UC_ARM64_REG_PC),
            emu.uc.reg_read(UC_ARM64_REG_X30),
            emu.uc.reg_read(UC_ARM64_REG_SP)))
        emu._dump_recent()

    # ---- 全内存扫描: 定位 VM 输出与头部名字符串 ----
    def _scan_mem(tag):
        pats = [b"perseus", b"Perseus", b"PERSEUS", b"Cylons", b"cylons",
                b"medusa", b"Medusa", b"ladon", b"Ladon", b"argus"]
        regions = [(0x400000, 0xA0000),      # 数据段/bss (单例 0x46AC78)
                   (0x30000000, 0x2000000),  # 堆
                   (0x10700000, 0x100000)]   # 栈
        for base, sz in regions:
            try:
                blob = bytes(emu.uc.mem_read(base, sz))
            except Exception as ex:
                print("[scan] %s region 0x%X skip: %r" % (tag, base, ex))
                continue
            for p in pats:
                off = blob.find(p)
                hits = 0
                while off != -1 and hits < 8:
                    lo = max(0, off - 24)
                    print("[scan] %s %r @0x%X ctx=%r"
                          % (tag, p, base + off, blob[lo:off + len(p) + 56]))
                    hits += 1
                    off = blob.find(p, off + 1)

    print("=== SCAN after CALL1 ===")
    _scan_mem("post1")
