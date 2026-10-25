# -*- coding: utf-8 -*-
"""CF 实算桥: M0 native call -> ARM64 解释器真算 (不再重放)。

架构:
  op22/op1 -> _native_dispatch_live -> mo -> kind0 (CF) -> CFRunner.run_cf(cf)
  CFRunner 用 arm_interp 解释执行 CF 机器码 (机器码读自内存镜像 region,
  镜像即 .so 加载快照, 运行时不依赖 .so 文件):
    - bl/br -> 0x70000000..0x7000FFFF  => libc shim (Python 实现, 操作 VM 堆)
    - 其他目标                       => 继续解释执行 (函数代码都在镜像里)
  frame/sec64 槽位经由 VMFrame 的 frame_mem 直读直写 (单源, 别名一致)。

堆: 新分配走 VM bump allocator (emu 兼容: _ALLOC_BASE=0x3006A560 起, 16 对齐
+ 32 头, 公式同 xperseus_emu.malloc), 分配地址与 emu 逐一对齐以过 replay 校验。

shim 语义全部镜像 xperseus_emu.py 的 _imp_* (含怪癖):
  - fread 恒返 0 (emu FILE 布局 quirk)
  - printf/fprintf 只返回 fmt 长度不写输出
  - 未知 shim -> 记日志返回 0 (emu _imp_unknown)
  - java_strategies 为空: JNI 方法调用/字段读取全返 0/null
"""
import os
import re
import struct
import json
import sys
sys.setrecursionlimit(20000)

import arm_interp
from arm_interp import ARMInterp, InterpError, MASK64, MASK32, RET_MAGIC

SHIM_LO = 0x70000000
SHIM_HI = 0x70010000

# 纯 VM 新分配区 (镜像未占用): 16MB, 同时充当 CF 解释栈
SCRATCH_BASE = 0x48000000
SCRATCH_SIZE = 0x1000000
STACK_TOP = SCRATCH_BASE + 0x1000          # 栈从此向下 (16KB 余量)

SLOT_GET = 0x2E5D1C                        # *(frame + 24688 + 8*idx)
SLOT_SET = 0x2E5D28                        # 同址写

# ---- 伪 JNI / VFS 常量 (镜像 emu) ----
JNI_BASE = 0x50000000
VM_OBJ = JNI_BASE + 0x100                  # 伪 JavaVM*
ENV_PTR = JNI_BASE + 0x200                 # 伪 JNIEnv*
VFS_BASE = 0x72000000                      # FILE 对象区
PAGE = 0x1000

ENV_VARS = {
    b"PATH": b"/system/bin",
    b"ANDROID_DATA": b"/data",
    b"ANDROID_ROOT": b"/system",
}

VIRTUAL_FILES = {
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


def _cstr(mem, ptr, maxlen=0x100000):
    if not ptr:
        return b""
    out = bytearray()
    step = 256
    while len(out) < maxlen:
        chunk = mem.heap_read(ptr + len(out), step)
        i = chunk.find(b"\x00")
        if i >= 0:
            out += chunk[:i]
            break
        out += chunk
    return bytes(out)


def _wstr(r, data):
    """emu write_cstr: malloc + 写入 + NUL, 返回指针。"""
    if isinstance(data, str):
        data = data.encode()
    p = r.vm._alloc(len(data) + 1)
    r.frame.heap_write(p, data + b"\x00")
    return p


def _call_args(r, it, start, count=16):
    """emu _call_args: X{start}..X30 + 栈, 共 count 个。"""
    vals = [it.regs[i] for i in range(start, 31)]
    sp = it.sp
    while len(vals) < count:
        vals.append(struct.unpack("<Q", it.mem.read(sp, 8))[0])
        sp += 8
    return vals


class CFRunner:
    """M0 CF 解释执行器。"""

    def __init__(self, vm, shims_path=None):
        self.vm = vm
        self.frame = vm.frame
        # scratch 区: 新分配 + 解释栈 (先于任何 CF 使用注册)
        fr = self.frame
        if fr._find_region(SCRATCH_BASE) is None:
            fr.heap[SCRATCH_BASE] = bytearray(SCRATCH_SIZE)
            fr._rebuild_heap_index()
        self.mem = CFRunner._FrameMem(fr)
        self.interp = ARMInterp(self.mem, self._dispatch)
        self.interp.max_depth = 2048
        self.interp.svc_hook = self._on_svc
        # TLS: TPIDR_EL0 -> TLS_BASE; TLS+0x28 = 栈哨兵 (镜像 emu)
        self.interp.tpidr = 0x20000000
        # shim 名字表 (build-time 从 emu 导出)
        if shims_path is None:
            shims_path = os.path.join(vm.base_dir, "shims.json")
        with open(shims_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        self.shim_names = {int(a, 16): n for a, n in raw.items()}
        self.missing_shims = {}
        self.fmt_log = []
        self.calls = 0
        self.errno_cell = 0
        # JNI / VFS / 杂项状态 (镜像 emu 字段)
        self.jni_classes = {}
        self.jni_methods = {}
        self.jni_fields = {}
        self.jni_str_pool = {}
        self.jni_buffers = {}
        self._jni_obj_seed = JNI_BASE + 0x4000
        self.next_vfs = VFS_BASE
        self.tls_slots = {}
        self._tok = 0

    # ---------- arm_interp Mem 接口 ----------
    class _FrameMem:
        def __init__(self, frame):
            self.frame = frame

        def read(self, addr, n):
            return self.frame.heap_read(addr, n)

        def write(self, addr, data):
            self.frame.heap_write(addr, data)

    # ---------- 派发 ----------
    def _dispatch(self, tgt, interp, is_tail):
        if tgt == 0:                               # null 函数指针 (JNI/vtable 空槽)
            return lambda it, _r=self: 0
        if SHIM_LO <= tgt < SHIM_HI:
            name = self.shim_names.get(tgt, "sub_%X" % tgt)
            if name.startswith("jni_"):
                idx = int(name[4:])
                return lambda it, _i=idx, _r=self: _jni_dispatch(_r, it, _i)
            impl = _SHIM_IMPLS.get(name)
            if impl is not None:
                return lambda it, _f=impl, _r=self: _f(_r, it)
            # emu _imp_unknown: 记日志, 返回 0
            self.missing_shims[name] = self.missing_shims.get(name, 0) + 1
            return lambda it, _r=self: 0
        return tgt                              # 一律解释执行

    # ---------- SVC (镜像 emu _do_syscall, nr 在 x8) ----------
    def _on_svc(self, it, pc):
        nr = it.regs[8]
        a = it.regs
        if nr == 63:                            # read
            it.regs[0] = 0
        elif nr == 64:                          # write
            it.regs[0] = a[2]
        elif nr == 66 or nr == 98 or nr == 101:  # writev / futex / nanosleep
            it.regs[0] = 0
        elif nr == 113:                         # clock_gettime
            t = _fallback_time(self, it)
            if a[1]:
                self.frame.heap_write(a[1], struct.pack("<qq", t, 0))
            it.regs[0] = 0
        elif nr == 169:                         # gettimeofday
            t = _fallback_time(self, it)
            if a[0]:
                self.frame.heap_write(a[0], struct.pack("<qq", t, 0))
            it.regs[0] = 0
        elif nr == 123:                         # sched_getaffinity
            if a[2] and a[2] >= 8:
                self.frame.heap_write(a[2], b"\xff")
            it.regs[0] = 8
        elif nr == 129 or nr == 131:            # kill / tgkill
            it.regs[0] = 0
        elif nr == 172:                         # getpid
            it.regs[0] = 12345
        elif nr == 178 or nr == 96:             # gettid / set_tid_address
            it.regs[0] = 1235
        elif nr == 222:                         # mmap
            it.regs[0] = self.vm._alloc(max(a[1], 0x1000))
        elif nr in (226, 227, 229, 233):        # mprotect/mbrk/madvise/...
            it.regs[0] = 0
        elif nr == 160:                         # uname
            fields = [b"Linux", b"localhost", b"5.10.157-android13",
                      b"#1 SMP PREEMPT", b"aarch64"]
            for i, f in enumerate(fields):
                self.frame.heap_write(a[0] + i * 65, f + b"\x00")
            it.regs[0] = 0
        elif nr == 56:                          # openat
            path = _cstr(self.frame, a[1])
            data = VIRTUAL_FILES.get(path)
            if data is None:
                it.regs[0] = MASK64
            else:
                if not hasattr(self, "fd_table"):
                    self.fd_table, self.fd_pos, self._next_fd = {}, {}, 16
                fd = self._next_fd
                self._next_fd += 1
                self.fd_table[fd] = data
                self.fd_pos[fd] = 0
                it.regs[0] = fd
        elif nr == 57:                          # close
            it.regs[0] = 0
        elif nr == 48:                          # faccessat
            path = _cstr(self.frame, a[1])
            it.regs[0] = 0 if path in VIRTUAL_FILES else MASK64
        elif nr in (78, 79):                    # readlinkat / fstatat
            it.regs[0] = MASK64
        else:
            it.regs[0] = 0

    # ---------- 顶层 ----------
    def run_cf(self, cf, tag=""):
        """cf(x0=frame_base); 返回值忽略 (协议由 _h22 的槽位恢复完成)。"""
        it = self.interp
        it.sp = STACK_TOP
        it.regs = [0] * 31
        it.regs[0] = self.vm.frame_base
        it.regs[19] = it.tpidr
        it.regs[30] = RET_MAGIC
        self.calls += 1
        it._insn_count = 0
        try:
            return it._run(cf)
        except (InterpError, arm_interp.UnknownFunction) as e:
            raise type(e)("CF 0x%X %s: %s" % (cf, tag, e)) from None


# ======================================================================
# libc shims: f(runner, interp) -> 可选返回值 (写入 x0)
# ======================================================================

def _sh0(r, it):
    return 0


def _sh_neg1(r, it):
    return MASK64


def _sh_malloc(r, it):
    n = it.regs[0]
    p = r.vm._alloc(max(n, 1))
    r.frame.heap_write(p, bytes(max(n, 1)))
    return p


def _sh_calloc(r, it):
    n, sz = it.regs[0], it.regs[1]
    total = max(n * sz, 1)
    p = r.vm._alloc(total)
    r.frame.heap_write(p, bytes(total))
    return p


def _sh_realloc(r, it):
    old, sz = it.regs[0], it.regs[1]
    p = r.vm._alloc(max(sz, 1))
    r.frame.heap_write(p, bytes(sz))
    if old:
        data = r.frame.heap_read(old, sz)
        r.frame.heap_write(p, data)
    return p


def _sh_posix_memalign(r, it):
    pptr, _align, sz = it.regs[0], it.regs[1], it.regs[2]
    p = r.vm._alloc(max(sz, 1))
    r.frame.heap_write(pptr, struct.pack("<Q", p))
    return 0


def _sh_memcpy(r, it):
    d, s, n = it.regs[0], it.regs[1], it.regs[2]
    if n:
        r.frame.heap_write(d, r.frame.heap_read(s, n))
    return d


def _sh_memset(r, it):
    d, c, n = it.regs[0], it.regs[1] & 0xFF, it.regs[2]
    if n:
        r.frame.heap_write(d, bytes([c]) * n)
    return d


def _sh_memcmp(r, it):
    a, b, n = it.regs[0], it.regs[1], it.regs[2]
    ba, bb = r.frame.heap_read(a, n), r.frame.heap_read(b, n)
    return 0 if ba == bb else (1 if ba > bb else -1 if ba < bb else 0)


def _sh_memchr(r, it):
    s, c, n = it.regs[0], it.regs[1] & 0xFF, it.regs[2]
    data = r.frame.heap_read(s, n)
    i = data.find(bytes([c]))
    return (s + i) if i >= 0 else 0


def _sh_strlen(r, it):
    return len(_cstr(r.frame, it.regs[0]))


def _sh_strnlen(r, it):
    return len(_cstr(r.frame, it.regs[0], it.regs[1]))


def _sh_strchr(r, it):
    s, c = it.regs[0], it.regs[1] & 0xFF
    data = _cstr(r.frame, s)
    i = data.find(bytes([c]))
    return (s + i) if i >= 0 else 0


def _sh_strrchr(r, it):
    s, c = it.regs[0], it.regs[1] & 0xFF
    data = _cstr(r.frame, s)
    i = data.rfind(bytes([c]))
    return (s + i) if i >= 0 else 0


def _sh_strcmp(r, it):
    a, b = _cstr(r.frame, it.regs[0]), _cstr(r.frame, it.regs[1])
    return 0 if a == b else (1 if a > b else -1)


def _sh_strncmp(r, it):
    n = it.regs[2]
    a, b = _cstr(r.frame, it.regs[0], n), _cstr(r.frame, it.regs[1], n)
    a, b = a[:n], b[:n]
    return 0 if a == b else (1 if a > b else -1)


def _sh_strcasecmp(r, it):
    a, b = _cstr(r.frame, it.regs[0]).lower(), _cstr(r.frame, it.regs[1]).lower()
    return 0 if a == b else (1 if a > b else -1)


def _sh_strncasecmp(r, it):
    n = it.regs[2]
    a = _cstr(r.frame, it.regs[0], n)[:n].lower()
    b = _cstr(r.frame, it.regs[1], n)[:n].lower()
    return 0 if a == b else (1 if a > b else -1)


def _sh_strcpy(r, it):
    d, s = it.regs[0], it.regs[1]
    data = _cstr(r.frame, s) + b"\x00"
    r.frame.heap_write(d, data)
    return d


def _sh_strncpy(r, it):
    d, s, n = it.regs[0], it.regs[1], it.regs[2]
    data = _cstr(r.frame, s, n)[:n]
    data = data + b"\x00" * (n - len(data))
    r.frame.heap_write(d, data)
    return d


def _sh_strdup(r, it):
    data = _cstr(r.frame, it.regs[0])
    return _wstr(r, data)


def _sh_strndup(r, it):
    return _wstr(r, _cstr(r.frame, it.regs[0])[:it.regs[1]])


def _sh_strstr(r, it):
    h, nd = _cstr(r.frame, it.regs[0]), _cstr(r.frame, it.regs[1])
    i = h.find(nd)
    return (it.regs[0] + i) if i >= 0 else 0


def _sh_strcat(r, it):
    d, s = it.regs[0], it.regs[1]
    base = _cstr(r.frame, d)
    r.frame.heap_write(d + len(base), _cstr(r.frame, s) + b"\x00")
    return d


def _sh_strcspn(r, it):
    s, rej = _cstr(r.frame, it.regs[0]), _cstr(r.frame, it.regs[1])
    i = 0
    while i < len(s) and s[i:i + 1] not in rej:
        i += 1
    return i


def _sh_strcasestr(r, it):
    p = it.regs[0]
    s = _cstr(r.frame, p).lower()
    sub = _cstr(r.frame, it.regs[1]).lower()
    i = s.find(sub)
    return p + i if i >= 0 and sub else (p if sub else 0)


def _sh_strtok(r, it):
    s = it.regs[0]
    delim = _cstr(r.frame, it.regs[1])
    if s:
        r._tok = s
    else:
        s = r._tok
        if not s:
            return 0
    data = _cstr(r.frame, s)
    i = 0
    while i < len(data) and data[i:i + 1] in delim:
        i += 1
    start = s + i
    data = data[i:]
    j = 0
    while j < len(data) and data[j:j + 1] not in delim:
        j += 1
    if j == 0 and not data:
        r._tok = 0
        return 0
    r.frame.heap_write(start + j, b"\x00")
    r._tok = (start + j + 1) if j < len(data) else 0
    return start


def _sh_strtok_r(r, it):
    save = it.regs[2]
    s = it.regs[0] or struct.unpack("<Q", r.frame.heap_read(save, 8))[0]
    if not s:
        return 0
    delim = _cstr(r.frame, it.regs[1])
    data = _cstr(r.frame, s)
    i = 0
    while i < len(data) and data[i:i + 1] in delim:
        i += 1
    start = s + i
    data = data[i:]
    j = 0
    while j < len(data) and data[j:j + 1] not in delim:
        j += 1
    r.frame.heap_write(start + j, b"\x00")
    r.frame.heap_write(save, struct.pack(
        "<Q", (start + j + 1) if j < len(data) else 0))
    return start if (j or data) else 0


def _sh_rand(r, it):
    return r.vm._rand.rand() & 0x7FFFFFFF


def _sh_srand(r, it):
    r.vm._rand.srand(it.regs[0])
    return 0


def _fallback_time(r, it):
    t = getattr(r.vm, "_fallback_time_val", 1788355067)
    return t


def _sh_time(r, it):
    t = _fallback_time(r, it)
    if it.regs[0]:
        r.frame.heap_write(it.regs[0], struct.pack("<q", t))
    return t


def _sh_gettimeofday(r, it):
    ev = r.vm._next_event("svc_gettimeofday")
    if ev is None:
        sec, usec = _fallback_time(r, it), 0
    else:
        sec, usec = ev[0], ev[1]
    if it.regs[0]:
        r.frame.heap_write(it.regs[0], struct.pack("<qq", sec, usec))
    return 0


def _sh_clock_gettime(r, it):
    ev = r.vm._next_event("svc_gettimeofday")
    if ev is None:
        sec, nsec = _fallback_time(r, it), 0
    else:
        sec, nsec = ev[0], ev[1] * 1000
    if it.regs[1]:
        r.frame.heap_write(it.regs[1], struct.pack("<qq", sec, nsec))
    return 0


def _sh_clock(r, it):
    return 0


def _sh_nanosleep(r, it):
    return 0


def _sh_abort(r, it):
    raise InterpError("abort() called")


def _sh_stack_chk_fail(r, it):
    # canary 检查是安全特性, 纯算无关; 静默跳过让函数正常返回
    return 0


def _sh_errno_loc(r, it):
    if not r.errno_cell:
        r.errno_cell = r.vm._alloc(8)
    return r.errno_cell


def _sh_cxa_atexit(r, it):
    return 0


# ---- 转换 (镜像 emu: 简版 int(s.split()[0]), 失败返 0) ----

def _sh_atoi(r, it):
    try:
        t = _cstr(r.frame, it.regs[0]).split()
        return int(t[0]) if t else 0
    except Exception:
        return 0


def _sh_strtod(r, it):
    try:
        v = float(_cstr(r.frame, it.regs[0]).split()[0])
        return struct.unpack("<Q", struct.pack("<d", v))[0]
    except Exception:
        return 0


# ---- 环境 / 系统 ----

def _sh_getenv(r, it):
    v = ENV_VARS.get(_cstr(r.frame, it.regs[0]))
    return _wstr(r, v) if v is not None else 0


def _sh_sysconf(r, it):
    return 8 if it.regs[0] in (96, 97, 84, 85) else 4096


def _sh_getpagesize(r, it):
    return 4096


def _sh_uname(r, it):
    buf = it.regs[0]
    fields = [b"Linux", b"localhost", b"5.10.157-android13",
              b"#1 SMP PREEMPT", b"aarch64", b""]
    off = 0
    for f in fields:
        if buf:
            r.frame.heap_write(buf + off, f + b"\x00")
        off += 65
    return 0


def _sh_getauxval(r, it):
    return 4096 if it.regs[0] in (6, 17) else 0


def _sh_access(r, it):
    path = _cstr(r.frame, it.regs[0])
    return 0 if path in VIRTUAL_FILES else MASK64


def _sh_fstat(r, it):
    fp, st = it.regs[0], it.regs[1]
    if fp >= VFS_BASE:
        total = struct.unpack("<QQQQ", r.frame.heap_read(fp, 32))[2]
        if st:
            r.frame.heap_write(st + 32, struct.pack("<Q", total))
        return 0
    return MASK64


def _sh_mmap(r, it):
    n = max(it.regs[1], PAGE)
    p = r.vm._alloc(n)
    r.frame.heap_write(p, bytes(n))
    return p


def _sh_inet_addr(r, it):
    return 0x0100007F


# ---- stdio (镜像 emu 怪癖) ----

_FMT = None


def _format(r, fmt, args):
    """最小 printf 核心: %d %u %x %X %s %c %p + 宽度。返回 bytes。"""
    global _FMT
    if _FMT is None:
        _FMT = re.compile(rb"%[-+ #0]*[\d*]*(?:ll|l|h)?[diuxXcps%]")
    out = bytearray()
    ai = 0
    pos = 0
    while pos < len(fmt):
        if fmt[pos:pos + 1] != b"%":
            nxt = fmt.find(b"%", pos)
            if nxt < 0:
                out += fmt[pos:]
                break
            out += fmt[pos:nxt]
            pos = nxt
            continue
        m = _FMT.match(fmt, pos)
        if m is None:                       # 不认识的格式: 原样输出
            out += fmt[pos:pos + 2]
            pos += 2
            continue
        spec = m.group(0)
        if spec.endswith(b"%"):
            out += b"%"
        else:
            conv = spec[-1:]
            v = args[ai] if ai < len(args) else 0
            ai += 1
            if conv == b"d":
                sv = v - (1 << 64) if v >> 63 else v
                out += b"%d" % sv
            elif conv == b"u":
                out += b"%u" % v
            elif conv in (b"x", b"X"):
                w = spec[1:-1].lstrip(b"-+ #0")
                w = int(w) if w.isdigit() else 0
                f = ("%0" + str(w) + ("x" if conv == b"x" else "X"))
                out += (f % v).encode()
            elif conv == b"c":
                out += bytes([v & 0xFF])
            elif conv == b"s":
                out += _cstr(r.frame, v)
            elif conv == b"p":
                out += b"0x%x" % v
        pos = m.end()
    return bytes(out)


def _do_printf(r, it, with_size):
    """snprintf/sprintf: 参数来自寄存器。"""
    if with_size:                           # snprintf(buf, size, fmt, ...)
        buf, size, fmt_ptr = it.regs[0], it.regs[1], it.regs[2]
        args = _call_args(r, it, 3)
    else:                                   # sprintf(buf, fmt, ...)
        buf, size, fmt_ptr = it.regs[0], 0x10000, it.regs[1]
        args = _call_args(r, it, 2)
    out = _format(r, _cstr(r.frame, fmt_ptr), args)
    if buf:
        w = out[:size - 1] if size else out
        r.frame.heap_write(buf, w + b"\x00")
        r.fmt_log.append(bytes(_cstr(r.frame, fmt_ptr)))
        return len(w)
    return len(out)


def _read_va_list(r, it, va, max_args=12):
    """bionic va_list {sp0, gr_top, vr_top, gr_off, vr_off}。"""
    if not va:
        return []
    sp0, gr_top, _vr_top, gr_off, _vr_off = struct.unpack(
        "<QQQii", r.frame.heap_read(va, 32))
    args = []
    if gr_off < 0:
        base = gr_top + gr_off
        for i in range(min(max_args, (-gr_off) // 8)):
            args.append(struct.unpack(
                "<Q", r.frame.heap_read(base + i * 8, 8))[0])
    else:
        for i in range(max_args):
            args.append(struct.unpack(
                "<Q", r.frame.heap_read(sp0 + i * 8, 8))[0])
    return args


def _vsnprintf_core(r, it):
    buf, size, fmt_ptr, va = it.regs[0], it.regs[1], it.regs[2], it.regs[3]
    args = _read_va_list(r, it, va)
    s = _format(r, _cstr(r.frame, fmt_ptr), args)
    if buf and size:
        r.frame.heap_write(buf, s[:size - 1] + b"\x00")
    return len(s)


def _sh_vsnprintf(r, it):
    return _vsnprintf_core(r, it)


def _sh_vsnprintf_chk(r, it):
    # (buf, size, flags, slen, fmt, va) -> 重映射成 (buf, size, fmt, va)
    it.regs[2] = it.regs[4]
    it.regs[3] = it.regs[5]
    return _vsnprintf_core(r, it)


def _sh_vsprintf_chk(r, it):
    # (buf, flags, slen, fmt, va) -> (buf, 0xFFFFFFFF, fmt, va)
    it.regs[1] = 0xFFFFFFFF
    it.regs[2] = it.regs[3]
    it.regs[3] = it.regs[4]
    return _vsnprintf_core(r, it)


def _sh_asprintf(r, it):
    pp, fmt_ptr = it.regs[0], it.regs[1]
    args = _call_args(r, it, 2)
    s = _format(r, _cstr(r.frame, fmt_ptr), args)
    p = _wstr(r, s)
    r.frame.heap_write(pp, struct.pack("<Q", p))
    return len(s)


def _sh_vasprintf(r, it):
    pp, fmt_ptr, va = it.regs[0], it.regs[1], it.regs[2]
    args = _read_va_list(r, it, va)
    s = _format(r, _cstr(r.frame, fmt_ptr), args)
    p = _wstr(r, s)
    r.frame.heap_write(pp, struct.pack("<Q", p))
    return len(s)


def _sh_printf(r, it):
    return len(_cstr(r.frame, it.regs[0]))   # emu: 不格式化不写输出


def _sh_fprintf(r, it):
    return len(_cstr(r.frame, it.regs[1]))   # emu: 只返回 fmt 长度


def _sh_fputc(r, it):
    return it.regs[0]


def _sh_fwrite(r, it):
    return it.regs[1] * it.regs[2]


def _sh_fopen(r, it):
    path = _cstr(r.frame, it.regs[0])
    data = VIRTUAL_FILES.get(path)
    if data is None:
        return 0
    fp = r.next_vfs
    r.next_vfs += 0x100
    blob = _wstr(r, data)
    r.frame.heap_write(fp, struct.pack("<QQQQ", blob, len(data), len(data), 0))
    return fp


def _sh_fread(r, it):
    buf, sz, n, fp = it.regs[0], it.regs[1], it.regs[2], it.regs[3]
    if not fp:
        return 0
    blob, total, pos = struct.unpack("<QQQ", r.frame.heap_read(fp, 24))
    want = sz * n
    avail = max(total - pos, 0)
    take = min(want, avail)
    if take:
        r.frame.heap_write(buf, r.frame.heap_read(blob + pos, take))
        r.frame.heap_write(fp + 16, struct.pack("<Q", pos + take))
    return take // sz if sz else 0


# ---- sscanf (镜像 emu 简版) ----

def _sh_sscanf(r, it):
    s = _cstr(r.frame, it.regs[0])
    fmt = _cstr(r.frame, it.regs[1])
    out_ptrs = _call_args(r, it, 2)
    pattern = b""
    convs = []
    i = 0
    while i < len(fmt):
        if fmt[i:i + 1] == b"%":
            j = i + 1
            star = False
            if fmt[j:j + 1] == b"*":
                j += 1
                star = True
            while j < len(fmt) and fmt[j:j + 1] in b"0123456789lhz":
                j += 1
            conv = fmt[j:j + 1]
            if conv in (b"d", b"i", b"u"):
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
            r.frame.heap_write(p, struct.pack("<i", int(val)))
        elif conv == b"u":
            r.frame.heap_write(p, struct.pack("<I", int(val) & 0xFFFFFFFF))
        elif conv == b"x":
            r.frame.heap_write(p, struct.pack("<I", int(val, 16)))
        elif conv == b"s":
            r.frame.heap_write(p, val + b"\x00")
        elif conv == b"c":
            r.frame.heap_write(p, val)
    return cnt


# ---- C++ 异常 ----

def _do_printf_wrap_true(r, it):
    return _do_printf(r, it, True)


def _do_printf_wrap_false(r, it):
    return _do_printf(r, it, False)


def _sh_cxa_alloc_exc(r, it):
    n = it.regs[0] + 64
    p = r.vm._alloc(n)
    r.frame.heap_write(p, bytes(n))
    return p


def _sh_cxa_begin_catch(r, it):
    return it.regs[0]


# ---- pthread TLS ----

def _sh_pthread_getspecific(r, it):
    return r.tls_slots.get(it.regs[0], 0)


def _sh_pthread_setspecific(r, it):
    r.tls_slots[it.regs[0]] = it.regs[1]
    return 0


# ======================================================================
# JNI 分发 (镜像 emu _jni_dispatch; java_strategies 为空 -> 全 0/null)
# ======================================================================

def _jstr_new(r, data):
    p = _wstr(r, data)
    r.jni_str_pool[p] = data
    return p


def _fake_obj(r):
    p = r._jni_obj_seed
    r._jni_obj_seed += 0x40
    return p


def _jni_dispatch(r, it, idx):
    a = it.regs[:8]
    if idx == 4:                                # GetVersion
        return 0x00010006
    if idx == 6:                                # FindClass
        cls = _fake_obj(r)
        r.jni_classes[cls] = _cstr(r.frame, a[1])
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
        cls = r.jni_classes.get(a[1])
        cls2 = _fake_obj(r)
        r.jni_classes[cls2] = cls or b"<unknown>"
        return cls2
    if idx in (32, 112):                        # GetMethodID / GetStaticMethodID
        name, sig = _cstr(r.frame, a[2]), _cstr(r.frame, a[3])
        cls = r.jni_classes.get(a[1], b"<cls@0x%X>" % a[1])
        mid = _fake_obj(r)
        r.jni_methods[mid] = (cls, name, sig)
        return mid
    if (33 <= idx <= 59 or 113 <= idx <= 139):  # Call*Method 家族
        return 0
    if (60 <= idx <= 62 or 140 <= idx <= 142):  # CallVoidMethod 家族
        return 0
    if idx in (93, 143):                        # GetFieldID / GetStaticFieldID
        name, sig = _cstr(r.frame, a[2]), _cstr(r.frame, a[3])
        cls = r.jni_classes.get(a[1], b"<cls@0x%X>" % a[1])
        fid = _fake_obj(r)
        r.jni_fields[fid] = (cls, name, sig)
        return fid
    if idx in (94, 144):                        # Get(Object|Static)Field -> null
        return 0
    if idx in (99, 100, 149, 150):              # Get(Int|Long)Field -> 0
        return 0
    if idx == 166:                              # NewStringUTF
        return _jstr_new(r, _cstr(r.frame, a[1]))
    if idx == 167:                              # GetStringUTFLength
        return len(r.jni_str_pool.get(a[1], b""))
    if idx == 168:                              # GetStringUTFChars
        jstr = a[1]
        data = r.jni_str_pool.get(jstr)
        if data is None:
            data = _cstr(r.frame, jstr)
        if a[2]:
            r.frame.heap_write(a[2], b"\x00")
        return _wstr(r, data)
    if idx == 169:                              # ReleaseStringUTFChars
        return 0
    if idx == 170:                              # GetArrayLength
        return 0
    if idx == 175:                              # NewByteArray
        n = max(a[1], 16) + 32
        p = r.vm._alloc(n)
        r.frame.heap_write(p, bytes(n))
        return p
    if idx == 183:                              # GetByteArrayElements
        if a[2]:
            r.frame.heap_write(a[2], b"\x00")
        return a[1]
    if idx == 191:                              # ReleaseByteArrayElements
        return 0
    if idx == 199:                              # GetByteArrayRegion
        arr, start, ln, buf = a[1], a[2], a[3], a[4]
        if buf and ln:
            r.frame.heap_write(buf, r.frame.heap_read(arr + start, ln))
        return 0
    if idx == 207:                              # SetByteArrayRegion
        return 0
    if idx == 214:                              # RegisterNatives
        return 0
    if idx == 218:                              # GetJavaVM
        r.frame.heap_write(a[1], struct.pack("<Q", VM_OBJ))
        return 0
    if idx == 228:                              # NewDirectByteBuffer
        obj = _fake_obj(r)
        r.jni_buffers[obj] = (a[1], a[2])
        return obj
    if idx == 229:                              # GetDirectBufferAddress
        return r.jni_buffers.get(a[1], (0, 0))[0]
    if idx == 230:                              # GetDirectBufferCapacity
        return r.jni_buffers.get(a[1], (0, 0))[1]
    return 0


def _sh_jvm_getenv(r, it):
    if it.regs[1]:
        r.frame.heap_write(it.regs[1], struct.pack("<Q", ENV_PTR))
    return 0


def _sh_jvm_attach(r, it):
    if it.regs[1]:
        r.frame.heap_write(it.regs[1], struct.pack("<Q", ENV_PTR))
    return 0


_SHIM_IMPLS = {
    "malloc": _sh_malloc, "calloc": _sh_calloc, "realloc": _sh_realloc,
    "free": _sh0,
    "memalign": _sh_malloc, "aligned_alloc": _sh_malloc,
    "posix_memalign": _sh_posix_memalign,
    "memcpy": _sh_memcpy, "memmove": _sh_memcpy, "__memcpy_chk": _sh_memcpy,
    "__memmove_chk": _sh_memcpy,
    "memset": _sh_memset, "__memset_chk": _sh_memset,
    "memcmp": _sh_memcmp, "memchr": _sh_memchr,
    "strlen": _sh_strlen, "strnlen": _sh_strnlen, "__strlen_chk": _sh_strlen,
    "strchr": _sh_strchr, "strrchr": _sh_strrchr, "strchrnul": _sh_strchr,
    "strcmp": _sh_strcmp, "strncmp": _sh_strncmp,
    "strcasecmp": _sh_strcasecmp, "strncasecmp": _sh_strncasecmp,
    "strcpy": _sh_strcpy, "strncpy": _sh_strncpy, "stpcpy": _sh_strcpy,
    "__strcpy_chk": _sh_strcpy,
    "strdup": _sh_strdup, "strndup": _sh_strndup, "strstr": _sh_strstr,
    "strcat": _sh_strcat, "strcspn": _sh_strcspn, "strcasestr": _sh_strcasestr,
    "strtok": _sh_strtok, "strtok_r": _sh_strtok_r,
    "rand": _sh_rand, "srand": _sh_srand,
    "random": _sh_rand, "srandom": _sh_srand,
    "time": _sh_time, "gettimeofday": _sh_gettimeofday,
    "clock_gettime": _sh_clock_gettime, "clock": _sh_clock,
    "nanosleep": _sh_nanosleep, "usleep": _sh_nanosleep,
    "abort": _sh_abort, "__stack_chk_fail": _sh_stack_chk_fail,
    "__errno": _sh_errno_loc, "__errno_location": _sh_errno_loc,
    "__cxa_atexit": _sh_cxa_atexit, "__cxa_finalize": _sh_cxa_atexit,
    "__cxa_thread_atexit_impl": _sh0,
    "__cxa_allocate_exception": _sh_cxa_alloc_exc,
    "__cxa_throw": _sh_abort, "__cxa_begin_catch": _sh_cxa_begin_catch,
    "__cxa_end_catch": _sh0, "__cxa_begin_cleanup": _sh0,
    "__cxa_type_match": _sh0, "__gxx_personality_v0": _sh0,
    "snprintf": _do_printf_wrap_true, "sprintf": _do_printf_wrap_false,
    "__snprintf_chk": _do_printf_wrap_true, "__sprintf_chk": _do_printf_wrap_false,
    "vsnprintf": _sh_vsnprintf, "__vsnprintf_chk": _sh_vsnprintf_chk,
    "__vsprintf_chk": _sh_vsprintf_chk,
    "asprintf": _sh_asprintf, "vasprintf": _sh_vasprintf,
    "printf": _sh_printf, "fprintf": _sh_fprintf,
    "vfprintf": _sh0, "fputc": _sh_fputc, "fwrite": _sh_fwrite,
    "fopen": _sh_fopen, "fread": _sh_fread, "fclose": _sh0, "fflush": _sh0,
    "sscanf": _sh_sscanf,
    "atoi": _sh_atoi, "atoll": _sh_atoi,
    "strtol": _sh_atoi, "strtoll": _sh_atoi, "strtoimax": _sh_atoi,
    "strtoull": _sh_atoi, "strtod": _sh_strtod,
    "getenv": _sh_getenv,
    "sysconf": _sh_sysconf, "getpagesize": _sh_getpagesize,
    "getpid": lambda r, it: 12345, "getppid": lambda r, it: 1,
    "gettid": lambda r, it: 1235, "getuid": lambda r, it: 10200,
    "uname": _sh_uname, "sysinfo": _sh0, "getauxval": _sh_getauxval,
    "dl_iterate_phdr": _sh0, "dlopen": lambda r, it: 0x8888,
    "dlsym": _sh0, "dlclose": _sh0,
    "ioctl": _sh0, "close": _sh0, "read": _sh_neg1,
    "inet_addr": _sh_inet_addr,
    "access": _sh_access, "stat": _sh_neg1, "lstat": _sh_neg1,
    "fstatat": _sh_neg1, "fstat": _sh_fstat,
    "mmap": _sh_mmap, "munmap": _sh0, "mprotect": _sh0,
    "socket": _sh_neg1, "connect": _sh_neg1, "bind": _sh_neg1,
    "sendto": _sh_neg1, "recvfrom": _sh_neg1, "setsockopt": _sh0,
    "mkdir": _sh_neg1, "remove": _sh0, "unlink": _sh0,
    "readlink": _sh_neg1, "open_2": _sh_neg1, "__open_2": _sh_neg1,
    "__read_chk": _sh_neg1,
    "syscall": _sh0, "fork": lambda r, it: 4321,
    "kill": _sh0, "tgkill": _sh0, "prctl": _sh0,
    "sigaction": _sh0, "sigprocmask": _sh0, "sigemptyset": _sh0,
    "sigaddset": _sh0, "sigdelset": _sh0, "sigfillset": _sh0,
    "openlog": _sh0, "closelog": _sh0, "syslog": _sh0,
    "__system_property_find": _sh0, "__system_property_get": _sh0,
    "__system_property_read": _sh0,
    "android_set_abort_message": _sh0,
    "pthread_getspecific": _sh_pthread_getspecific,
    "pthread_setspecific": _sh_pthread_setspecific,
    "jvm_GetEnv": _sh_jvm_getenv,
    "jvm_AttachCurrentThread": _sh_jvm_attach,
    "jvm_AttachCurrentThreadAsDaemon": _sh_jvm_attach,
    "jvm_DetachCurrentThread": _sh0, "jvm_DestroyJavaVM": _sh0,
}


def _add_pthread_nops():
    nops = (
        "pthread_mutex_init pthread_mutex_destroy pthread_mutex_lock "
        "pthread_mutex_unlock pthread_mutex_trylock "
        "pthread_mutexattr_init pthread_mutexattr_settype "
        "pthread_mutexattr_destroy pthread_cond_init pthread_cond_destroy "
        "pthread_cond_signal pthread_cond_broadcast pthread_cond_wait "
        "pthread_cond_timedwait pthread_once pthread_key_create "
        "pthread_key_delete pthread_self pthread_equal "
        "pthread_attr_init pthread_attr_destroy pthread_create pthread_join "
        "pthread_detach pthread_rwlock_rdlock pthread_rwlock_wrlock "
        "pthread_rwlock_unlock pthread_rwlock_destroy "
        "pthread_rwlockattr_init pthread_rwlockattr_destroy"
    ).split()
    for n in nops:
        _SHIM_IMPLS.setdefault(n, _sh0)


_add_pthread_nops()


def _patch_canary_checks(vm):
    """patch 所有 canary 检查的 b.ne -> __stack_chk_fail 为 NOP。
    canary 检查是安全特性, 纯算无关; NOP 后走正常 epilogue 返回。"""
    import struct
    fr = vm.frame
    NOP = 0xD503201F
    STACK_CHK_FAIL_PLT = 0x3C6040
    patch_count = 0
    for addr in range(0x180000, 0x3E0000, 4):
        try:
            raw = fr.heap_read(addr, 4)
        except Exception:
            continue
        w = struct.unpack("<I", raw)[0]
        # bl 指令
        if (w & 0xFC000000) == 0x94000000:
            off = w & 0x03FFFFFF
            if off & 0x02000000:
                off = off - 0x04000000
            tgt = (addr + (off << 2)) & 0xFFFFFFFF
            if tgt == STACK_CHK_FAIL_PLT:
                # 往前找 b.ne (canary 比较失败分支)
                for d in range(4, 32, 4):
                    ba = addr - d
                    try:
                        bw_raw = fr.heap_read(ba, 4)
                    except Exception:
                        continue
                    bw = struct.unpack("<I", bw_raw)[0]
                    if (bw & 0xFF000010) == 0x54000000:  # b.cond
                        cond = bw & 0xF
                        if cond == 0x1:  # ne
                            imm19 = (bw >> 5) & 0x7FFFF
                            if imm19 & 0x40000:
                                imm19 = imm19 - 0x80000
                            btgt = (ba + (imm19 << 2)) & 0xFFFFFFFF
                            if btgt == addr:
                                fr.heap_write(ba, struct.pack("<I", NOP))
                                patch_count += 1
                                break
    return patch_count


def install(vm, shims_path=None):
    """给 XPerseusVM 挂上 CF 实算器 (live 模式下 _m0_call 走真算)。"""
    if getattr(vm, "cf_runner", None) is None:
        vm.cf_runner = CFRunner(vm, shims_path)
        _patch_canary_checks(vm)
    return vm.cf_runner
