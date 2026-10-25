# -*- coding: utf-8 -*-
"""ARM64 子集解释器 — 函数级执行 (纯算核心工具)。

调用协议 (统一规则):
  - bl/blr:  x30 = pc+4; 分派目标:
      * Python impl: impl(interp) 操作 regs; 完成后 next pc = 当前 x30
      * 解释函数:    递归 _run; 其 ret 时 epilogue 恢复 x30 后返回 None;
                     next pc = 当前 x30
  - br (函数外目标): 尾调用; 完成后 next pc = 当前 x30 (不变, 由被调者
    epilogue 恢复为原始返回地址); x30 == RET_MAGIC 则顶层返回
  - ret: pc = x30; x30 == RET_MAGIC -> 顶层返回; x30 在本函数内 -> 跳转;
         否则 -> 返回 None (回到 bl 点)

  统一规则的好处: 尾调用链的返回地址由被调函数的栈帧 epilogue 自然恢复,
  解释器无需维护自己的调用栈 (Python 递归栈即调用栈)。

内存: 宿主 Mem 对象 read(addr,n)/write(addr,data) — 对接纯 VM 堆或测试镜像。
"""
import struct
import re
import capstone

MASK64 = 0xFFFFFFFFFFFFFFFF
MASK32 = 0xFFFFFFFF

RET_MAGIC = 0x000E0000  # 伪返回地址 (镜像外安全哨兵)

# 尾调用完成哨兵: br 到函数外目标执行完毕后, 当前 _run 层结束,
# 控制流回到发起原始 bl 的 _dispatch_call (其 _after_call 取 lr 续接)。
TAIL_DONE = object()

CS_A64 = capstone.CS_ARCH_ARM64
CS_LITTLE = capstone.CS_MODE_LITTLE_ENDIAN
_md = capstone.Cs(CS_A64, CS_LITTLE)
_md.detail = False

DEFAULT_CANARY = 0x6B6B6B6B6B6B6B6B


class UnknownFunction(Exception):
    def __init__(self, target, pc):
        super().__init__("unknown function 0x%X called from 0x%X" % (target, pc))
        self.target = target
        self.pc = pc


class InterpError(Exception):
    pass


# ============ 操作数解析 ============

def _split_ops(s):
    # 注意: 后变址 "[sp], #0x30" 的逗号在 ']' 之后 (深度 0), 但属于同一操作数
    parts, depth, cur = [], 0, ""
    last = ""
    for ch in s:
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        if ch == "," and depth == 0 and last != "]":
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
        if not ch.isspace():
            last = ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def _parse_mem(p):
    """解析 [base ...] 后缀形式。返回 ('mem', base, off, rm, ext, amt, pre, post)
    off: 立即数偏移; rm/ext/amt: 寄存器偏移及扩展/移位; pre/post: 前后变址"""
    assert p.startswith("["), p
    close = p.index("]")
    inner = p[1:close]
    rest = p[close + 1:].strip()
    pre = post = False
    off = 0
    if rest == "!":
        pre = True
    elif rest.startswith(","):
        # 后变址: [x0], #8
        tok = rest[1:].strip()
        assert tok.startswith("#"), p
        off = int(tok[1:], 0)
        post = True
    segs = [x.strip() for x in inner.split(",")]
    base = segs[0]
    rm, ext, amt = None, None, 0
    if len(segs) > 1:
        if segs[1].startswith("#"):
            if not post:
                off = int(segs[1][1:], 0)
        else:
            rm = segs[1]
            if len(segs) > 2:
                # 扩展/移位: "lsl #3" 可能单段 (capstone mem 操作数), 也可能 "lsl","#3" 两段
                tok = segs[2]
                if "#" in tok:
                    ext, _, num = tok.partition("#")
                    ext = ext.strip()
                    amt = int(num.strip() or "0", 0)
                else:
                    ext = tok
                if len(segs) > 3:
                    amt = int(segs[3].lstrip("#"), 0)
    return ("mem", base, off, rm, ext, amt, pre, post)


def _parse_one(p):
    p = p.strip()
    if p.startswith("["):
        return _parse_mem(p)
    if p.startswith("#"):
        t = p[1:]
        if "." in t or "e" in t.lower():
            try:
                return ("fimm", float(t))
            except ValueError:
                pass
        return ("imm", int(t, 0))
    if p.startswith("0x") or p.startswith("-0x"):
        return ("imm", int(p, 0))
    if p in ("lsl", "asr", "lsr", "ror", "uxtx", "sxtx", "uxtw", "sxtw",
             "uxtb", "sxtb", "uxth", "sxth"):
        return ("ext", p)
    for _k in ("lsl", "asr", "lsr", "ror"):
        if p.startswith(_k + " #"):
            return ("sh", (_k, int(p[len(_k) + 2:], 0)))
    # 扩展+移位: "uxtw #3" / "sxtw #2" / "uxtx #4" (单段, capstone 不拆逗号)
    for _k in ("uxtb", "sxtb", "uxth", "sxth", "uxtw", "sxtw", "uxtx", "sxtx"):
        if p.startswith(_k + " #"):
            return ("sh", (_k, int(p[len(_k) + 2:], 0)))
    if p.startswith("v") and p[1:2].isdigit():
        return ("vreg", p.split(".")[0])
    if p.startswith("q") and p[1:2].isdigit():
        return ("vreg", p)
    if p.startswith("h") and p[1:2].isdigit():
        return ("vreg", p)
    if p.startswith("d") and p[1:2].isdigit():
        return ("vreg", p)
    if p.startswith("s") and p[1:2].isdigit() and p != "sp":
        return ("vreg", p)
    if p in ("nzcv",):
        return ("imm", 0xF)
    return ("reg", p)


# ============ 函数解码缓存 ============

def _raw_at(mem, addr):
    try:
        return struct.unpack("<I", mem.read(addr, 4))[0]
    except Exception:
        return None


def _is_prologue_raw(raw):
    """函数入口模式: pacibsp / stp Xn,Xm,[sp,#-imm]! / sub sp,sp,#imm。"""
    if raw is None:
        return True
    if raw == 0xD503233F:                      # pacibsp
        return True
    top = raw >> 22
    # stp pre-index store 64/32-bit (L=0, V=0, mode=011), base=sp
    if top in (0x2A6, 0x1A6) and ((raw >> 5) & 0x1F) == 0x1F:
        return True
    # sub sp, sp, #imm: 1101000100 sh imm12 11111 11111
    if (raw & 0xFFC003FF) == 0xD10003FF:
        return True
    return False


class FuncCache:
    __slots__ = ("mem", "funcs")

    def __init__(self, mem):
        self.mem = mem
        self.funcs = {}

    def get(self, entry):
        f = self.funcs.get(entry)
        if f is not None:
            return f
        code = self.mem.read(entry, 8192 * 4)
        insns = []
        idx = {}
        for ins in _md.disasm(code, entry):
            ops = [_parse_one(p) for p in _split_ops(ins.op_str)]
            rec = {"addr": ins.address, "m": ins.mnemonic, "ops": ops,
                   "txt": ins.mnemonic + " " + ins.op_str}
            idx[ins.address] = len(insns)
            insns.append(rec)
            if ins.mnemonic == "ret":
                # ret 后是 padding/新 prologue => 函数结束; 否则继续 (多 ret 块)
                nxt = _raw_at(self.mem, ins.address + 4)
                if nxt is None or nxt == 0 or _is_prologue_raw(nxt):
                    break
            if len(insns) >= 20000:
                break
        f = {"insns": insns, "idx": idx, "end": entry + len(insns) * 4}
        self.funcs[entry] = f
        return f

    def extend(self, entry, need_pc):
        """分支目标超出已解码范围 (libc 集群尾跳转/ret 截断): 从旧 end
        继续线性解码覆盖 need_pc。跨函数边界是刻意的 —— 控制流决定执行。
        遇到数据 (capstone 解码停止) 按 4 字节跳过, 直到覆盖 need_pc。"""
        f = self.funcs.get(entry)
        if f is None:
            return self.get(entry)
        if need_pc < f["end"]:
            return f
        lo = f["end"]
        size = min(need_pc - lo + 4096, 0x40000)
        size = (size + 3) & ~3
        insns, idx = f["insns"], f["idx"]
        off = 0
        covered = False
        while off + 4 <= size and not covered:
            advanced = False
            for ins in _md.disasm(bytes(self.mem.read(lo + off, size - off)),
                                  lo + off):
                if ins.address not in idx:
                    ops = [_parse_one(p) for p in _split_ops(ins.op_str)]
                    idx[ins.address] = len(insns)
                    insns.append({"addr": ins.address, "m": ins.mnemonic,
                                  "ops": ops,
                                  "txt": ins.mnemonic + " " + ins.op_str})
                    f["end"] = ins.address + 4
                off = ins.address - lo + 4
                advanced = True
                if ins.address >= need_pc:
                    covered = True
                    break
            if not advanced:
                off += 4                    # 数据/非法字节: 跳过
        return f


# ============ 解释器 ============

class ARMInterp:
    def __init__(self, mem, dispatch):
        self.mem = mem
        self.dispatch = dispatch      # (target, interp, is_tail) -> impl/None
        self.cache = FuncCache(mem)
        self.regs = [0] * 31          # x0..x30
        self.sp = 0
        self.n = self.z = self.c = self.v = False
        self.vregs = [0] * 32
        self.tpidr = 0
        self.cur_entry = 0
        self.cur_end = 0
        self.depth = 0
        self.max_depth = 128
        self.trace_hook = None
        self.svc_hook = None          # svc 指令钩子 (cf_live 注入)
        self._insn_count = 0
        self.max_insns = 20_000_000

    # ---- 寄存器 ----
    def _r(self, name):
        if name == "sp":
            return self.sp
        if name in ("xzr", "wzr"):
            return 0
        return self.regs[int(name[1:])]

    def _w(self, name, val):
        if name in ("xzr", "wzr"):
            return
        if name == "sp":
            self.sp = val & MASK64
            return
        n = int(name[1:])
        if name[0] == "w":
            self.regs[n] = val & MASK32
        else:
            self.regs[n] = val & MASK64

    def _rv(self, name):
        n = int(name[1:].split(".")[0])
        return self.vregs[n]

    def _wv(self, name, val):
        self.vregs[int(name[1:].split(".")[0])] = val & ((1 << 128) - 1)

    def _rd(self, addr, n):
        return self.mem.read(addr & MASK64, n)

    def _wr(self, addr, data):
        self.mem.write(addr & MASK64, data)

    # ---- 条件 ----
    def _cond(self, c):
        n, z, cb, v = self.n, self.z, self.c, self.v
        if c == "eq":
            return z
        if c == "ne":
            return not z
        if c == "lt":
            return n != v
        if c == "le":
            return z or (n != v)
        if c == "gt":
            return (not z) and (n == v)
        if c == "ge":
            return n == v
        if c == "hs":
            return cb
        if c == "lo":
            return not cb
        if c == "hi":
            return cb and not z
        if c == "ls":
            return (not cb) or z
        if c == "mi":
            return n
        if c == "pl":
            return not n
        if c == "vs":
            return v
        if c == "vc":
            return not v
        if c == "al":
            return True
        raise InterpError("bad cond %s" % c)

    # ---- 公共入口 ----
    def call(self, entry, args=()):
        for i, a in enumerate(args):
            self.regs[i] = a & MASK64
        self.regs[30] = RET_MAGIC
        return self._run(entry)

    def _run(self, entry):
        if self.depth > self.max_depth:
            raise InterpError("depth overflow entering 0x%X" % entry)
        saved = (self.cur_entry, self.cur_end)  # 必须先存父层边界
        f = self.cache.get(entry)
        self.cur_entry = entry
        self.cur_end = f["end"]
        self.depth += 1
        try:
            pc = entry
            insns = f["insns"]
            idx = f["idx"]
            while True:
                i = idx.get(pc)
                if i is None:
                    # 分支落出已解码范围: 尝试扩展解码后重试
                    f = self.cache.extend(entry, pc)
                    insns, idx = f["insns"], f["idx"]
                    self.cur_end = f["end"]
                    i = idx.get(pc)
                if i is None:
                    if not (entry <= pc < self.cur_end):
                        # pc 落到本函数范围外: 混淆代码用 "ret 到任意函数体
                        # 中间" 做栈劫持续接 (如 0x281C24 epilogue 续体) —
                        # 按尾调用派发续跑; 未知目标才按返回解链 (TAIL_DONE)
                        try:
                            return self._branch_or_tail(pc)
                        except UnknownFunction:
                            return TAIL_DONE
                    raise InterpError("pc 0x%X out of range of func 0x%X" % (pc, entry))
                ins = insns[i]
                if self.trace_hook is not None:
                    self.trace_hook(pc, ins["txt"])
                self._insn_count += 1
                if self._insn_count > self.max_insns:
                    raise InterpError("insn limit exceeded")
                pc2 = self._exec(ins, pc)
                if pc2 is None or pc2 is TAIL_DONE:
                    return self.regs[0]
                pc = pc2
        finally:
            self.depth -= 1
            self.cur_entry, self.cur_end = saved   # 恢复父层边界 (嵌套会覆盖)

    # ---- 调用完成后的统一续接 ----
    def _after_call(self):
        lr = self.regs[30]
        if lr == RET_MAGIC:
            return None
        return lr

    def _dispatch_call(self, tgt, is_tail):
        """bl/blr/br 到函数外目标。返回 next pc。"""
        impl = self.dispatch(tgt, self, is_tail)
        if impl is None:
            raise UnknownFunction(tgt, self.regs[30])
        if callable(impl):
            ret = impl(self)
            if ret is not None:
                self.regs[0] = ret & MASK64
            return self._after_call()
        # 解释执行目标函数 (impl = 目标地址)
        self._run(impl)
        return self._after_call()

    # ---- 单条指令 ----
    # ---- 跳转: 函数内直跳 / 边界外按尾调用 (编译器用 b/b.cond 做尾调用) ----
    def _branch_or_tail(self, tgt):
        if self.cur_entry <= tgt < self.cur_end:
            return tgt
        impl = self.dispatch(tgt, self, True)
        if impl is None:
            raise UnknownFunction(tgt, self.regs[30])
        if callable(impl):
            ret = impl(self)
            if ret is not None:
                self.regs[0] = ret & MASK64
        else:
            self._run(impl)
        return TAIL_DONE

    def _exec(self, ins, pc):
        m = ins["m"]
        ops = ins["ops"]
        R, W = self._r, self._w

        # ---- SIMD 向量指令统一分派 (v* 寄存器 + 形状后缀如 .2s/.16b) ----
        # 标量浮点用 s*/d*/q* (parsed as vreg but name not start with "v"),
        # 已由 _do_float/movi/dup/fmov/ld1/st1 处理, 不在此拦截。
        # h* (半精度) 也走 SIMD 路径 (uaddlv 等归约指令)。
        if ops:
            d0 = ops[0]
            if d0[0] == "vreg" and (
                    d0[1].startswith("v") or d0[1].startswith("h")) \
                    and m not in ("movi", "dup", "fmov", "ld1", "st1"):
                self._do_simd_vec(ins, pc)
                return pc + 4
            # umov/smov w0, v0.s[1]: 目标 GPR, 源 vreg
            if m in ("umov", "smov") and d0[0] == "reg":
                self._do_simd_vec(ins, pc)
                return pc + 4

        # ---------- 移动 ----------
        if m == "mov":
            d, s = ops[0], ops[1]
            if s[0] == "imm":
                val = s[1]
            elif s[0] == "vreg":
                val = self._rv(s[1])
                # 标量 lane 源: "mov w16, v1.s[1]" — capstone 用 mov 作 umov 别名,
                # _parse_one 已剥离 .s[1], 从 txt 提取 lane 索引按 esize 移位
                lm = re.search(r',\s*v\d+\.([bhsd])\[(\d+)\]', ins["txt"])
                if lm:
                    esize = {"b": 8, "h": 16, "s": 32, "d": 64}[lm.group(1)]
                    idx = int(lm.group(2))
                    val = (val >> (idx * esize)) & ((1 << esize) - 1)
            else:
                val = R(s[1])
            if d[0] == "vreg":
                self._wv(d[1], val)
            else:
                W(d[1], val)
        elif m == "movz":
            sh = ops[2][1][1] if len(ops) > 2 and ops[2][0] == "sh" else 0
            W(ops[0][1], (ops[1][1] & 0xFFFF) << sh)
        elif m == "movk":
            d = ops[0][1]
            sh = ops[2][1][1] if len(ops) > 2 and ops[2][0] == "sh" else 0
            cur = R(d)
            W(d, (cur & ~(0xFFFF << sh)) | ((ops[1][1] & 0xFFFF) << sh))
        elif m == "movn":
            sh = ops[2][1][1] if len(ops) > 2 and ops[2][0] == "sh" else 0
            W(ops[0][1], ~((ops[1][1] & 0xFFFF) << sh))
        elif m == "mvn":
            W(ops[0][1], ~R(ops[1][1]))
        elif m == "nop" or m == "bti" or m == "pacibsp" or m == "autibsp" \
                or m == "pacib" or m == "autib" or m == "xpaclri" or m == "dmb" or m == "dsb" \
                or m == "isb" or m in (
                    "clrex", "csdb", "hint", "sevl", "yield", "wfe", "wfi",
                    "sev", "paciasp", "autiasp", "esb", "prfm", "prfum",
                    "tbinv", "tlbi", "dc", "ic"):
            pass

        # ---------- 算术 ----------
        elif m in ("add", "adds", "sub", "subs"):
            d = ops[0][1]
            a = R(ops[1][1])
            b = self._op2s(self._op2(ops[2]), ops[2], ops, 3)
            sub = m.startswith("sub")
            wide = d[0] == "x" or d == "sp"
            if m in ("adds", "subs"):
                self._flags_addsub(a, b, sub, wide)
            W(d, (a - b) if sub else (a + b))
        elif m == "neg" or m == "negs":
            a = self._op2s(R(ops[1][1]), ops[1], ops, 2)
            wide = ops[0][1][0] == "x"
            if m == "negs":
                self._flags_addsub(0, a, True, wide)
            W(ops[0][1], -a)
        elif m in ("and", "ands", "orr", "eor", "bic", "orn", "eon"):
            d = ops[0][1]
            a = R(ops[1][1])
            b = self._op2s(self._op2(ops[2]), ops[2], ops, 3)
            if m in ("and", "ands"):
                r = a & b
            elif m == "bic":
                r = a & ~b
            elif m == "orn":
                r = a | ~b
            elif m == "eon":
                r = a ^ ~b
            elif m == "orr":
                r = a | b
            else:
                r = a ^ b
            W(d, r)
            if m == "ands":
                self.n = bool(r >> (63 if d[0] == "x" else 31))
                self.z = (r == 0)
                self.c = self.v = False
        elif m in ("lsl", "lsr", "asr", "ror"):
            d = ops[0][1]
            a = R(ops[1][1])
            amt = ops[2][1] if ops[2][0] == "imm" else R(ops[2][1])
            bits = 64 if d[0] == "x" else 32
            am = amt & (bits - 1) if amt else 0
            if m == "lsl":
                r = (a << am) & ((1 << bits) - 1)
            elif m == "lsr":
                r = (a & ((1 << bits) - 1)) >> am
            elif m == "asr":
                sv = a & ((1 << bits) - 1)
                if sv >> (bits - 1):
                    sv -= (1 << bits)
                r = (sv >> am) & ((1 << bits) - 1)
            else:
                r = ((a >> am) | (a << (bits - am))) & ((1 << bits) - 1)
            W(d, r)
        elif m == "sxtw":
            v = R(ops[1][1]) & MASK32
            W(ops[0][1], v - (1 << 32) if v >> 31 else v)
        elif m == "sxth":
            v = R(ops[1][1]) & 0xFFFF
            W(ops[0][1], v - (1 << 16) if v >> 15 else v)
        elif m == "sxtb":
            v = R(ops[1][1]) & 0xFF
            W(ops[0][1], v - (1 << 8) if v >> 7 else v)
        elif m == "uxtw":
            W(ops[0][1], R(ops[1][1]) & MASK32)
        elif m == "uxtb":
            W(ops[0][1], R(ops[1][1]) & 0xFF)
        elif m in ("ubfx", "sbfx", "ubfiz", "sbfiz"):
            lsb = ops[2][1]
            width = ops[3][1]
            bits = 32 if ops[1][1].startswith("w") else 64
            v = R(ops[1][1]) & ((1 << bits) - 1)
            if m in ("ubfx", "sbfx"):
                # 提取 [lsb+width-1:lsb] 位, 放到 LSB (无/有符号扩展)
                fld = (v >> lsb) & ((1 << width) - 1)
                if m == "sbfx" and width > 0 and (fld >> (width - 1)) & 1:
                    fld -= 1 << width
                W(ops[0][1], fld)
            else:  # ubfiz/sbfiz: 取低 width 位, 插入到 [lsb+width-1:lsb] 位置
                fld = v & ((1 << width) - 1)
                if m == "sbfiz" and width > 0 and (fld >> (width - 1)) & 1:
                    fld -= 1 << width
                W(ops[0][1], (fld << lsb) & MASK64)
        elif m in ("bfxil", "bfi"):
            lsb = ops[2][1]
            width = ops[3][1]
            mask = (1 << width) - 1
            d = R(ops[0][1])
            if m == "bfxil":
                # BFXIL: Wd[width-1:0] = Wn[lsb+width-1:lsb]
                fld = (R(ops[1][1]) >> lsb) & mask
                W(ops[0][1], (d & ~mask & MASK64) | fld)
            else:
                # BFI: Wd[lsb+width-1:lsb] = Wn[width-1:0]
                fld = R(ops[1][1]) & mask
                W(ops[0][1], (d & ~(mask << lsb) & MASK64) | (fld << lsb))

        # ---------- 乘除 ----------
        elif m == "mul":
            W(ops[0][1], R(ops[1][1]) * R(ops[2][1]))
        elif m == "umulh":
            W(ops[0][1], (R(ops[1][1]) * R(ops[2][1])) >> 64)
        elif m == "smulh":
            a, b = R(ops[1][1]), R(ops[2][1])
            sa = a - (1 << 64) if a >> 63 else a
            sb = b - (1 << 64) if b >> 63 else b
            W(ops[0][1], (sa * sb) >> 64)
        elif m == "madd":
            W(ops[0][1], R(ops[1][1]) * R(ops[2][1]) + R(ops[3][1]))
        elif m == "msub":
            W(ops[0][1], R(ops[3][1]) - R(ops[1][1]) * R(ops[2][1]))
        elif m == "smaddl":
            # smaddl xD, wN, wM, xA
            n = R(ops[1][1]) & MASK32
            nn = n - (1 << 32) if n >> 31 else n
            mm = R(ops[2][1]) & MASK32
            mm = mm - (1 << 32) if mm >> 31 else mm
            W(ops[0][1], nn * mm + R(ops[3][1]))
        elif m == "udiv":
            a, b = R(ops[1][1]), R(ops[2][1])
            W(ops[0][1], 0 if b == 0 else a // b)
        elif m == "sdiv":
            a, b = R(ops[1][1]), R(ops[2][1])
            if b == 0:
                W(ops[0][1], 0)
            else:
                q = abs(a) // abs(b)
                if (a < 0) != (b < 0):
                    q = -q
                W(ops[0][1], q & MASK64 if q >= 0 else (~(-q) + 1) & MASK64)
        elif m == "clz":
            v = R(ops[1][1])
            bits = 64 if ops[0][1][0] == "x" else 32
            W(ops[0][1], bits - v.bit_length())
        elif m == "rbit" or m == "rev" or m == "rev32" or m == "rev16":
            v = R(ops[1][1])
            bits = 64 if ops[0][1][0] == "x" else 32
            if m == "rev":
                W(ops[0][1], int.from_bytes(v.to_bytes(bits // 8, "little"), "big"))
            elif m == "rev32":
                b0 = v.to_bytes(8, "little")
                W(ops[0][1], int.from_bytes(b0[4:] + b0[:4], "little"))
            elif m == "rev16":
                b0 = v.to_bytes(bits // 8, "little")
                out = bytearray(len(b0))
                for i in range(0, len(b0), 2):
                    out[i], out[i + 1] = b0[i + 1], b0[i]
                W(ops[0][1], int.from_bytes(bytes(out), "little"))
            else:
                bits_ = 64 if ops[0][1][0] == "x" else 32
                W(ops[0][1], int(format(v, "0%db" % bits_)[::-1], 2))

        # ---------- 比较标志 ----------
        elif m == "cmp":
            a = R(ops[0][1])
            b = self._op2s(self._op2(ops[1]), ops[1], ops, 2)
            self._flags_addsub(a, b, True, ops[0][1][0] == "x")
        elif m == "cmn":
            a = R(ops[0][1])
            b = self._op2s(self._op2(ops[1]), ops[1], ops, 2)
            self._flags_addsub(a, b, False, ops[0][1][0] == "x")
        elif m == "tst":
            r = R(ops[0][1]) & self._op2s(self._op2(ops[1]), ops[1], ops, 2)
            self.n = bool(r >> (63 if ops[0][1][0] == "x" else 31))
            self.z = (r == 0)
            self.c = self.v = False

        # ---------- 条件类 ----------
        elif m == "cset":
            W(ops[0][1], 1 if self._cond(ops[1][1]) else 0)
        elif m == "csetm":
            W(ops[0][1], (MASK64 if ops[0][1][0] == "x" else MASK32)
              if self._cond(ops[1][1]) else 0)
        elif m == "cinc":
            W(ops[0][1], R(ops[0][1]) + (1 if self._cond(ops[2][1]) else 0))
        elif m == "cinv":
            W(ops[0][1], (~R(ops[0][1])) & MASK64 if self._cond(ops[2][1])
              else R(ops[0][1]))
        elif m == "cneg":
            W(ops[0][1], (-R(ops[0][1])) & MASK64 if self._cond(ops[2][1])
              else R(ops[0][1]))
        elif m == "csel":
            W(ops[0][1], R(ops[1][1]) if self._cond(ops[3][1]) else R(ops[2][1]))
        elif m == "csinc":
            W(ops[0][1], R(ops[1][1]) if self._cond(ops[3][1]) else R(ops[2][1]) + 1)
        elif m == "csneg":
            W(ops[0][1], R(ops[1][1]) if self._cond(ops[3][1]) else -R(ops[2][1]))
        elif m == "csinv":
            W(ops[0][1], R(ops[1][1]) if self._cond(ops[3][1]) else ~R(ops[2][1]))
        elif m in ("ccmp", "ccmn"):
            # ccmp Xn, op2, #nzcv, cond
            if self._cond(ops[3][1]):
                self._flags_addsub(R(ops[0][1]),
                                   self._op2s(self._op2(ops[1]), ops[1], ops, 2),
                                   m == "ccmp", ops[0][1][0] == "x")
            else:
                nzcv = ops[2][1] & 0xF
                self.n = bool(nzcv & 8)
                self.z = bool(nzcv & 4)
                self.c = bool(nzcv & 2)
                self.v = bool(nzcv & 1)

        # ---------- 跳转 ----------
        elif m == "b" or m == "br":
            op0 = ops[0]
            if m == "br" and op0[0] == "reg":
                tgt = R(op0[1])
            else:
                tgt = self._btgt(op0, pc)
            return self._branch_or_tail(tgt)
        elif m.startswith("b."):
            if self._cond(m[2:]):
                return self._branch_or_tail(self._btgt(ops[0], pc))
        elif m == "cbz":
            if R(ops[0][1]) == 0:
                return self._branch_or_tail(self._btgt(ops[1], pc))
        elif m == "cbnz":
            if R(ops[0][1]) != 0:
                return self._branch_or_tail(self._btgt(ops[1], pc))
        elif m == "tbz":
            if not (R(ops[0][1]) >> ops[1][1]) & 1:
                return self._branch_or_tail(self._btgt(ops[2], pc))
        elif m == "tbnz":
            if (R(ops[0][1]) >> ops[1][1]) & 1:
                return self._branch_or_tail(self._btgt(ops[2], pc))

        # ---------- 调用 ----------
        elif m == "bl":
            tgt = self._btgt(ops[0], pc)
            self.regs[30] = pc + 4
            return self._dispatch_call(tgt, is_tail=False)
        elif m == "blr":
            tgt = R(ops[0][1])
            self.regs[30] = pc + 4
            return self._dispatch_call(tgt, is_tail=False)
        elif m == "ret":
            tgt = R("x30") if not ops else R(ops[0][1])
            if tgt == RET_MAGIC:
                return None
            if self.cur_entry <= tgt < self.cur_end:
                return tgt
            return None

        # ---------- 地址 ----------
        elif m == "adrp" or m == "adr":
            W(ops[0][1], ops[1][1])   # capstone 已给绝对地址 (基址 0)

        # ---------- 访存 ----------
        elif m in ("ldr", "ldur", "ldrb", "ldurb", "ldrh", "ldurh", "ldrsb",
                   "ldrsh", "ldrsw", "ldar", "ldarb", "ldarh", "ldlr", "ldlrb",
                   "ldxr", "ldaxr", "ldaxrb", "ldaxrh", "ldapr", "ldaprb",
                   "ldapr h", "ldurb "):
            self._do_load(m, ops, pc)
        elif m in ("str", "stur", "strb", "sturb", "strh", "sturh", "stlr",
                   "stlrb", "stlur", "stxr", "stlxr", "stlxrb", "stlxrh"):
            self._do_store(m, ops, pc)
        elif m == "ldp" or m == "ldpsw":
            self._do_ldp(m, ops, pc)
        elif m == "stp":
            self._do_stp(ops, pc)
        elif m.startswith(("cas", "swp", "ldadd", "ldclr", "ldset", "ldeor",
                           "ldumax", "ldumin", "ldsmax", "ldsmin")):
            self._do_atomic(m, ops, pc)

        # ---------- SIMD ----------
        elif m == "movi":
            v = ops[0][1]
            imm = ops[1][1]
            if ".2d" in ins["txt"]:
                val = imm & MASK64
                self._wv(v, val | (val << 64))
            elif ".4s" in ins["txt"]:
                val = imm & MASK32
                self._wv(v, val | (val << 32) | (val << 64) | (val << 96))
            else:
                val = imm & 0xFF
                x = 0
                for i in range(16):
                    x |= val << (8 * i)
                self._wv(v, x)
        elif m == "dup":
            # DUP Vd.T, Rn  /  DUP Vd.T, Vm[idx]
            d, s = ops[0], ops[1]
            txt = ins["txt"]
            if ".16b" in txt:
                esize_bits, count = 8, 16
            elif ".8b" in txt:
                esize_bits, count = 8, 8
            elif ".8h" in txt:
                esize_bits, count = 16, 8
            elif ".4h" in txt:
                esize_bits, count = 16, 4
            elif ".4s" in txt:
                esize_bits, count = 32, 4
            elif ".2s" in txt:
                esize_bits, count = 32, 2
            elif ".2d" in txt:
                esize_bits, count = 64, 2
            elif ".1d" in txt:
                esize_bits, count = 64, 1
            else:
                shape = d[1].split(".", 1)[1] if "." in d[1] else "1d"
                esize_bits = {"b": 8, "h": 16, "s": 32, "d": 64}[shape[-1]]
                cnt_str = shape[:-1]
                count = int(cnt_str) if cnt_str.isdigit() else 1
            emask = (1 << esize_bits) - 1
            if s[0] == "vreg":
                # 标量 lane 源 (vm[idx]); capstone 拆为 vreg 操作数 + 立即索引
                # 取低 esize 位 (后续可解析 idx 选择具体 lane)
                src_val = self._rv(s[1]) & emask
            else:
                # GPR 源: w14 (32 位) / x14 (64 位) — 取低 esize 位
                src_val = R(s[1]) & emask
            result = 0
            for i in range(count):
                result |= src_val << (i * esize_bits)
            self._wv(d[1], result)
        elif m == "fmov":
            d, s = ops[0], ops[1]
            if s[0] == "fimm":
                if d[1].startswith("s"):
                    self._wv(d[1], struct.unpack("<I", struct.pack("<f", s[1]))[0])
                else:
                    self._wv(d[1], struct.unpack("<Q", struct.pack("<d", s[1]))[0])
            elif d[0] == "vreg" and s[0] == "vreg":
                self._wv(d[1], self._rv(s[1]))
            elif d[0] == "vreg":
                self._wv(d[1], R(s[1]) & MASK64)
            elif s[0] == "vreg":
                W(d[1], self._rv(s[1]) & MASK64)
            else:
                W(d[1], R(s[1]) if s[0] == "reg" else s[1])
        elif (m.startswith("f") and not m.startswith("frm")) \
                or m in ("scvtf", "ucvtf"):
            self._do_float(m, ops, pc)
        elif m in ("ld1", "st1", "ldur q", "stur q"):
            self._simd_mem(m, ops, pc)

        # ---------- 系统 ----------
        elif m == "mrs":
            if ops[1][0] == "imm" and ops[1][1] == 0xF:      # mrs Xt, nzcv
                W(ops[0][1], self._nzcv_bits())
            else:
                W(ops[0][1], self.tpidr)
        elif m == "msr":
            if ops[0][0] == "imm" and ops[0][1] == 0xF:      # msr nzcv, Xt
                v = R(ops[1][1])
                self.n = bool(v & (1 << 31))
                self.z = bool(v & (1 << 30))
                self.c = bool(v & (1 << 29))
                self.v = bool(v & (1 << 28))
        elif m == "svc":
            if self.svc_hook is None:
                raise InterpError("svc without hook @0x%X" % pc)
            self.svc_hook(self, pc)

        else:
            raise InterpError("unimplemented '%s' @0x%X" % (ins["txt"], pc))

        return pc + 4

    def _nzcv_bits(self):
        return ((1 << 31) if self.n else 0) | ((1 << 30) if self.z else 0) \
            | ((1 << 29) if self.c else 0) | ((1 << 28) if self.v else 0)

    # ---- 标志 ----
    def _flags_addsub(self, a, b, sub, wide):
        bits = 64 if wide else 32
        mask = (1 << bits) - 1
        a &= mask
        b &= mask
        if sub:
            r = (a - b) & mask
            self.c = 0 if a < b else 1        # NOT borrow
            sa, sb, sr = a >> (bits - 1), ((~b) & mask) >> (bits - 1), r >> (bits - 1)
            self.v = (sa == sb) and (sr != sa)
        else:
            r = (a + b) & mask
            self.c = 1 if (a + b) > mask else 0
            sa, sb, sr = a >> (bits - 1), b >> (bits - 1), r >> (bits - 1)
            self.v = (sa == sb) and (sr != sa)
        self.n = bool(sr)
        self.z = (r == 0)

    def _op2(self, op):
        if op[0] == "imm":
            return op[1] & MASK64
        if op[0] == "reg":
            return self._r(op[1])
        raise InterpError("bad op2 %r" % (op,))

    def _op2s(self, val, src, ops, i):
        """算术第 2 源的可选移位/扩展操作数:
        "x2, lsl #3" / "#1, lsl #12" / "w17, sxth" / "w17, uxtw #3"。
        src 为基础操作数 (决定移位宽度, w* = 32 位)。"""
        if len(ops) <= i:
            return val
        o = ops[i]
        if o[0] == "sh":
            kind, amt = o[1]
        elif o[0] == "ext":
            kind = o[1]
            amt = ops[i + 1][1] if len(ops) > i + 1 and ops[i + 1][0] == "imm" else 0
        else:
            return val
        bits = 32 if (src[0] == "reg" and src[1].startswith("w")) else 64
        mask = (1 << bits) - 1
        if kind == "lsl":
            return (((val & mask) << amt) & mask) & MASK64
        if kind == "lsr":
            return ((val & mask) >> amt) & MASK64
        if kind == "asr":
            sv = val & mask
            if sv >> (bits - 1):
                sv -= 1 << bits
            return (sv >> amt) & MASK64
        if kind == "ror":
            return (((val & mask) >> amt) | ((val & mask) << (bits - amt))) & mask \
                & MASK64
        # 扩展族: uxtb/uxth/uxtw/uxtx/sxtb/sxth/sxtw/sxtx (+ 可选 lsl amt)
        if kind in ("uxtx", "sxtx"):
            val &= MASK64
        elif kind in ("uxtw", "sxtw"):
            val &= MASK32
            if kind == "sxtw" and val >> 31:
                val -= 1 << 32
        elif kind in ("uxth", "sxth"):
            val &= 0xFFFF
            if kind == "sxth" and val >> 15:
                val -= 1 << 16
        elif kind in ("uxtb", "sxtb"):
            val &= 0xFF
            if kind == "sxtb" and val >> 7:
                val -= 1 << 8
        if amt:
            val = (val << amt) & MASK64
        return val & MASK64

    def _btgt(self, op, pc):
        if op[0] == "imm":
            return op[1] & MASK64
        return (pc + op[1]) & MASK64

    # ---- 内存 ----
    def _resolve_addr(self, op, pc):
        _, base, off, rm, ext, amt, pre, post = op
        basev = self._r(base)
        addr = basev
        rmv = 0
        if rm is not None:
            rmv = self._r(rm)
            if ext == "lsl":
                rmv <<= amt
            elif ext == "sxtw":
                rmv &= MASK32
                if rmv >> 31:
                    rmv -= 1 << 32
                rmv <<= amt
            elif ext == "sxtx":
                rmv <<= amt
            elif ext == "uxtw":
                rmv &= MASK32
                rmv <<= amt
        if not post:
            addr += off + rmv
        wb = None
        if pre:
            self._w(base, (basev + off + rmv) & MASK64)
        elif post:
            self._w(base, (basev + off) & MASK64)
        return addr & MASK64, wb

    def _load_val(self, m, addr, name):
        if m in ("ldrb", "ldurb", "ldarb", "ldlrb", "ldaprb", "ldaxrb"):
            return self._rd(addr, 1)[0]
        if m in ("ldrh", "ldurh", "ldaxrh"):
            return int.from_bytes(self._rd(addr, 2), "little")
        if m == "ldrsb":
            v = self._rd(addr, 1)[0]
            return v - 0x100 if v > 0x7F else v
        if m == "ldrsh":
            v = int.from_bytes(self._rd(addr, 2), "little")
            return v - 0x10000 if v > 0x7FFF else v
        if m == "ldrsw" or m == "ldpsw":
            v = int.from_bytes(self._rd(addr, 4), "little")
            return v - (1 << 32) if v >> 31 else v
        # ldr/ldur/ldar/ldlr/ldxr/ldaxr/ldapr
        n = 8 if name[0] == "x" else 4
        return int.from_bytes(self._rd(addr, n), "little")

    def _do_load(self, m, ops, pc):
        d = ops[0]
        if ops[1][0] == "imm":          # literal pool: ldr x0, #0x1234
            addr = ops[1][1] & MASK64
            if d[0] == "vreg":
                self._wv(d[1], int.from_bytes(self._rd(addr, 16), "little"))
                return
            n = 8 if d[1][0] == "x" else 4
            v = int.from_bytes(self._rd(addr, n), "little")
            if m == "ldrsw" and n == 4 and v >> 31:
                v -= 1 << 32
            self._w(d[1], v)
            return
        addr, _ = self._resolve_addr(ops[1], pc)
        if d[0] == "vreg":
            self._wv(d[1], int.from_bytes(self._rd(addr, 16), "little"))
            return
        self._w(d[1], self._load_val(m, addr, d[1]))

    def _do_store(self, m, ops, pc):
        # stxr/stlxr Ws, Xt, [Xn]: ops = (Ws, Xt, [Xn]) — 3 operands
        if m in ("stxr", "stlxr", "stlxrb", "stlxrh"):
            s = ops[1]                # source value
            addr, _ = self._resolve_addr(ops[2], pc)
            self._w(ops[0][1], 0)     # status = 0 (always success)
        else:
            s = ops[0]
            addr, _ = self._resolve_addr(ops[1], pc)
        if s[0] == "vreg":
            self._wr(addr, self._rv(s[1]).to_bytes(16, "little"))
            return
        name = s[1]
        if m in ("strb", "sturb", "stlrb"):
            self._wr(addr, bytes([self._r(name) & 0xFF]))
        elif m in ("strh", "sturh"):
            self._wr(addr, (self._r(name) & 0xFFFF).to_bytes(2, "little"))
        else:
            n = 8 if name[0] == "x" else 4
            self._wr(addr, (self._r(name) & ((1 << (8 * n)) - 1)).to_bytes(n, "little"))

    def _do_ldp(self, m, ops, pc):
        d1, d2 = ops[0], ops[1]
        addr, _ = self._resolve_addr(ops[2], pc)
        is_v = d1[0] == "vreg"
        if m == "ldpsw":
            v1 = self._load_val("ldrsw", addr, d1[1])
            v2 = self._load_val("ldrsw", addr + 4, d2[1])
        elif is_v:
            v1 = int.from_bytes(self._rd(addr, 16), "little")
            v2 = int.from_bytes(self._rd(addr + 16, 16), "little")
        else:
            n = 8 if d1[1][0] == "x" else 4
            v1 = int.from_bytes(self._rd(addr, n), "little")
            v2 = int.from_bytes(self._rd(addr + n, n), "little")
        if is_v:
            self._wv(d1[1], v1)
            self._wv(d2[1], v2)
        else:
            self._w(d1[1], v1)
            self._w(d2[1], v2)

    def _do_stp(self, ops, pc):
        s1, s2 = ops[0], ops[1]
        addr, _ = self._resolve_addr(ops[2], pc)
        if s1[0] == "vreg":
            self._wr(addr, self._rv(s1[1]).to_bytes(16, "little"))
            self._wr(addr + 16, self._rv(s2[1]).to_bytes(16, "little"))
        else:
            n = 8 if s1[1][0] == "x" else 4
            self._wr(addr, (self._r(s1[1]) & ((1 << (8 * n)) - 1)).to_bytes(n, "little"))
            self._wr(addr + n, (self._r(s2[1]) & ((1 << (8 * n)) - 1)).to_bytes(n, "little"))

    def _simd_mem(self, m, ops, pc):
        # ld1/st1 {v0.16b}, [x0]
        v = ops[0][1].split(".")[0] if "." in ops[0][1] else ops[0][1]
        addr, _ = self._resolve_addr(ops[1], pc)
        if m == "ld1":
            self._wv(v, int.from_bytes(self._rd(addr, 16), "little"))
        else:
            self._wr(addr, self._rv(v).to_bytes(16, "little"))

    def _do_atomic(self, m, ops, pc):
        """LSE 原子操作: cas/swp/ldadd/ldclr/ldset/ldeor/ldumax/... (a/l 后缀忽略)。"""
        rs, rt = ops[0][1], ops[1][1]
        addr, _ = self._resolve_addr(ops[2], pc)
        base = m
        if base.endswith("b"):
            n, base = 1, base[:-1]
        elif base.endswith("h"):
            n, base = 2, base[:-1]
        else:
            n = 0
        if base.endswith("al"):
            base = base[:-2]
        elif base.endswith("a") or base.endswith("l"):
            base = base[:-1]
        if n == 0:
            n = 8 if rt[0] == "x" else 4
        mask = (1 << (8 * n)) - 1
        old = int.from_bytes(self._rd(addr, n), "little")
        v = self._r(rs) & mask
        if base == "cas":
            new = v if old == v else old
        elif base == "swp":
            new = v
        else:
            opn = base[2:]
            if opn == "add":
                new = (old + v) & mask
            elif opn == "clr":
                new = old & ~v & mask
            elif opn == "set":
                new = old | v
            elif opn == "eor":
                new = (old ^ v) & mask
            elif opn == "umax":
                new = max(old, v)
            elif opn == "umin":
                new = min(old, v)
            elif opn == "smax":
                so = old - (1 << (8 * n)) if old >> (8 * n - 1) else old
                sv = v - (1 << (8 * n)) if v >> (8 * n - 1) else v
                new = max(so, sv) & mask
            elif opn == "smin":
                so = old - (1 << (8 * n)) if old >> (8 * n - 1) else old
                sv = v - (1 << (8 * n)) if v >> (8 * n - 1) else v
                new = min(so, sv) & mask
            else:
                raise InterpError("unimplemented atomic '%s' @0x%X" % (m, pc))
        self._wr(addr, new.to_bytes(n, "little"))
        self._w(rt, old)

    def _do_float(self, m, ops, pc):
        """基础标量浮点 (s/d)。vreg 低 64 位为标量。"""
        def f32(x):
            return struct.unpack("<f", struct.pack("<I", x & 0xFFFFFFFF))[0]

        def f64(x):
            return struct.unpack("<d", struct.pack("<Q", x & MASK64))[0]

        def p32(v):
            return struct.unpack("<I", struct.pack("<f", v))[0]

        def p64(v):
            return struct.unpack("<Q", struct.pack("<d", v))[0]

        def get(name):
            raw = self._rv(name) if name[0] in "vdq" else self._r(name)
            return f32(raw) if name[0] == "s" else f64(raw)

        def put(name, val):
            if name[0] == "s":
                self._wv(name, p32(val))
            else:
                self._wv(name, p64(val))

        d = ops[0][1]
        if m == "scvtf" or m == "ucvtf":
            s = ops[1][1]
            raw = self._r(s)
            if m == "scvtf":
                if s[0] == "x" and raw >> 63:
                    raw -= 1 << 64
                elif s[0] == "w" and raw >> 31:
                    raw -= 1 << 32
            put(d, float(raw))
        elif m in ("fcvtzs", "fcvtzu", "fcvtas", "fcvtau",
                   "fcvtps", "fcvtpu"):
            import math
            v = get(ops[1][1])
            if v != v:                            # NaN -> 0
                v = 0
            r = m[4]
            if r == "a":                          # ties away from zero
                v = math.floor(v + 0.5) if v >= 0 else math.ceil(v - 0.5)
            elif r == "p":                        # ties to +inf
                v = math.floor(v + 0.5)
            else:                                 # z: toward zero
                v = int(v)
            if r == "u":                          # unsigned + 饱和
                lim = 32 if d[0] == "w" else 64
                v = max(0, min(v, (1 << lim) - 1))
            else:                                 # 有符号 + 饱和
                lim = 31 if d[0] == "w" else 63
                v = max(-(1 << lim), min(v, (1 << lim) - 1))
            self._w(d, v & MASK64)
        elif m == "fcvt":
            v = get(ops[1][1])
            if d[0] == "s":                      # d -> s
                self._wv(d, p32(v))
            else:                                # s -> d
                self._wv(d, p64(v))
        elif m in ("fadd", "fsub", "fmul", "fdiv", "fmax", "fmin"):
            a, b = get(ops[1][1]), get(ops[2][1])
            put(d, {"fadd": a + b, "fsub": a - b, "fmul": a * b,
                    "fdiv": a / b if b != 0 else 0.0,
                    "fmax": max(a, b), "fmin": min(a, b)}[m])
        elif m == "fabs":
            put(d, abs(get(ops[1][1])))
        elif m == "fneg":
            put(d, -get(ops[1][1]))
        elif m == "fsqrt":
            v = get(ops[1][1])
            put(d, v ** 0.5 if v >= 0 else 0.0)
        elif m in ("fmadd", "fmsub"):
            a, b, c = get(ops[1][1]), get(ops[2][1]), get(ops[3][1])
            put(d, a * b + c if m == "fmadd" else c - a * b)
        elif m == "fcmp":
            a, b = get(ops[0][1]), get(ops[1][1])
            self.z = (a == b)
            self.n = (a < b)
            self.c = (a >= b)
            self.v = False
        else:
            raise InterpError("unimplemented float '%s' @0x%X" % (m, pc))

    # ---- NEON 向量指令 (v* 寄存器 + 形状后缀) ----
    def _do_simd_vec(self, ins, pc):
        import re
        m = ins["m"]
        ops = ins["ops"]
        txt = ins["txt"]
        R, W = self._r, self._w

        # 形状解析: ".2s" / ".16b" / ".4h" / ".2d"; 标量 lane ".s" 也兼容
        shp = re.search(r'\.(\d*)([bhsd])', txt)
        if shp:
            cnt_s, typ = shp.group(1), shp.group(2)
            esize = {"b": 8, "h": 16, "s": 32, "d": 64}[typ]
            count = int(cnt_s) if cnt_s else 1
        else:
            esize, count = 64, 1
        emask = (1 << esize) - 1
        M128 = (1 << 128) - 1

        def lane(vname, i):
            return (self._rv(vname) >> (i * esize)) & emask

        def setlane(vname, i, val):
            raw = self._rv(vname)
            clr = emask << (i * esize)
            raw = (raw & ~clr & M128) | ((val & emask) << (i * esize))
            self._wv(vname, raw)

        d = ops[0][1]

        # ---- 三寄存器逐 lane 算逻/比较/移位 ----
        THREE = ("add", "sub", "mul", "and", "orr", "eor", "bic", "orn", "bsl",
                 "smax", "smin", "umax", "umin", "cmgt", "cmge", "cmeq", "cmle",
                 "cmlt", "cmhi", "cmhs", "ushl", "sshl", "rhadd", "srhadd",
                 "urhadd", "abd", "aba", "mla", "mls")
        if m in THREE:
            an, bn = ops[1][1], ops[2][1]
            acc = ops[3][1] if len(ops) > 3 and m in ("mla", "mls") else None
            out = 0
            for i in range(count):
                a = lane(an, i)
                b = lane(bn, i)
                if m == "add":
                    r = (a + b) & emask
                elif m == "sub":
                    r = (a - b) & emask
                elif m == "mul":
                    r = (a * b) & emask
                elif m == "and":
                    r = a & b
                elif m == "orr":
                    r = a | b
                elif m == "eor":
                    r = a ^ b
                elif m == "bic":
                    r = a & ~b & emask
                elif m == "orn":
                    r = a | (~b & emask)
                elif m == "bsl":
                    dc = lane(d, i)
                    r = (dc & a) | (~dc & emask & b)
                elif m in ("smax", "umax"):
                    if m == "smax":
                        sa = a - (1 << esize) if a >> (esize - 1) else a
                        sb = b - (1 << esize) if b >> (esize - 1) else b
                        r = (sa if sa >= sb else sb) & emask
                    else:
                        r = max(a, b)
                elif m in ("smin", "umin"):
                    if m == "smin":
                        sa = a - (1 << esize) if a >> (esize - 1) else a
                        sb = b - (1 << esize) if b >> (esize - 1) else b
                        r = (sa if sa <= sb else sb) & emask
                    else:
                        r = min(a, b)
                elif m in ("cmgt", "cmge", "cmeq", "cmle", "cmlt",
                           "cmhi", "cmhs"):
                    sa = a - (1 << esize) if a >> (esize - 1) else a
                    sb = b - (1 << esize) if b >> (esize - 1) else b
                    if m == "cmgt":
                        r = emask if sa > sb else 0
                    elif m == "cmge":
                        r = emask if sa >= sb else 0
                    elif m == "cmeq":
                        r = emask if a == b else 0
                    elif m == "cmle":
                        r = emask if sa <= sb else 0
                    elif m == "cmlt":
                        r = emask if sa < sb else 0
                    elif m == "cmhi":
                        r = emask if a > b else 0
                    elif m == "cmhs":
                        r = emask if a >= b else 0
                elif m in ("ushl", "sshl"):
                    # 变量移位: b 当有符号移位量
                    sb = b - (1 << esize) if b >> (esize - 1) else b
                    if sb >= 0:
                        amt = sb if sb < esize else esize
                        r = (a << amt) & emask if sb < esize else 0
                    else:
                        amt = -sb
                        r = (a >> amt) & emask if amt < esize else 0
                elif m in ("rhadd", "srhadd", "urhadd"):
                    r = ((a + b + 1) >> 1) & emask
                elif m == "abd":
                    # 绝对差 (无符号): |a-b|
                    r = abs(a - b) & emask
                elif m == "aba":
                    r = (lane(d, i) + abs(a - b)) & emask
                elif m in ("mla", "mls"):
                    dc = lane(d, i)
                    p = (a * b) & emask
                    r = (dc + p) & emask if m == "mla" else (dc - p) & emask
                else:
                    raise InterpError("unimplemented simd3 '%s' @0x%X"
                                      % (txt, pc))
                out |= r << (i * esize)
            self._wv(d, out)
            return

        # ---- 二寄存器逐 lane 单目 ----
        TWO = ("abs", "neg", "mvn", "not", "rev", "rev32", "rev16", "rev64",
               "rbit", "clz", "cls", "cnt", "cmeq", "cmge", "cmgt",
               "cmle", "cmlt")
        if m in TWO and len(ops) == 2:
            sn = ops[1][1]
            out = 0
            for i in range(count):
                s = lane(sn, i)
                if m == "abs":
                    ss = s - (1 << esize) if s >> (esize - 1) else s
                    r = abs(ss) & emask
                elif m == "neg":
                    r = (-s) & emask
                elif m in ("mvn", "not"):
                    r = (~s) & emask
                elif m in ("rev", "rev64", "rev32", "rev16"):
                    nb = esize // 8
                    bs = s.to_bytes(nb, "little")
                    if m in ("rev", "rev64"):
                        r = int.from_bytes(bs[::-1], "little")
                    elif m == "rev32":
                        # 32 位组内字节反转
                        out_b = bytearray(nb)
                        for j in range(0, nb, 4):
                            seg = bs[j:j + 4]
                            out_b[j:j + 4] = seg[::-1]
                        r = int.from_bytes(bytes(out_b), "little")
                    else:  # rev16: 16 位组内字节反转
                        out_b = bytearray(nb)
                        for j in range(0, nb, 2):
                            out_b[j] = bs[j + 1]
                            out_b[j + 1] = bs[j]
                        r = int.from_bytes(bytes(out_b), "little")
                elif m == "rbit":
                    r = int(format(s, "0%db" % esize)[::-1], 2)
                elif m == "clz":
                    r = esize - s.bit_length() if s else esize
                elif m == "cls":
                    if s == 0 or s == emask:
                        r = esize - 1
                    else:
                        sign = s >> (esize - 1)
                        c = 0
                        for k in range(esize - 2, -1, -1):
                            if (s >> k) & 1 == sign:
                                c += 1
                            else:
                                break
                        r = c
                elif m == "cnt":
                    r = bin(s).count("1")
                elif m == "cmeq":
                    r = emask if s == 0 else 0
                elif m in ("cmge", "cmgt", "cmle", "cmlt"):
                    ss = s - (1 << esize) if s >> (esize - 1) else s
                    if m == "cmge":
                        r = emask if ss >= 0 else 0
                    elif m == "cmgt":
                        r = emask if ss > 0 else 0
                    elif m == "cmle":
                        r = emask if ss <= 0 else 0
                    elif m == "cmlt":
                        r = emask if ss < 0 else 0
                else:
                    raise InterpError("unimplemented simd2 '%s' @0x%X"
                                      % (txt, pc))
                out |= r << (i * esize)
            self._wv(d, out)
            return

        # ---- 排列: uzp1/uzp2/zip1/zip2/trn1/trn2 ----
        if m in ("uzp1", "uzp2", "zip1", "zip2", "trn1", "trn2"):
            an, bn = ops[1][1], ops[2][1]
            out = 0
            for i in range(count):
                if m in ("uzp1", "uzp2"):
                    # uzp1: 偶下标; uzp2: 奇下标 (在 2N 长度组合数组中)
                    big = [lane(an, j) for j in range(count)] \
                        + [lane(bn, j) for j in range(count)]
                    sel = (2 * i) if m == "uzp1" else (2 * i + 1)
                    v = big[sel % len(big)] if big else 0
                elif m in ("zip1", "zip2"):
                    # zip1: 前半交错; zip2: 后半交错
                    half = count // 2
                    src_pair = i // 2
                    is_second = i % 2
                    if m == "zip1":
                        # [Vn0,Vm0,Vn1,Vm1,...]
                        a_name = an if not is_second else bn
                    else:
                        # zip2: 后半 [Vn_h,Vm_h,...]
                        src_pair = (i // 2) + half
                        a_name = an if not is_second else bn
                    v = lane(a_name, src_pair % count)
                else:  # trn1/trn2
                    # trn1: 偶对中取 Vn/Vm 交替; trn2: 奇对中取 Vn/Vm 交替
                    pair_idx = i // 2
                    is_second = i % 2
                    if m == "trn1":
                        # even pairs: [Vn[0],Vm[0],Vn[2],Vm[2],...]
                        a_name = an if not is_second else bn
                        lane_idx = pair_idx * 2
                    else:
                        # odd pairs: [Vn[1],Vm[1],Vn[3],Vm[3],...]
                        a_name = an if not is_second else bn
                        lane_idx = pair_idx * 2 + 1
                    v = lane(a_name, lane_idx % count)
                out |= v << (i * esize)
            self._wv(d, out)
            return

        # ---- EXT Vd.16b, Vn.16b, Vm.16b, #imm ----
        # 从 [Vn||Vm] 的第 imm 字节起取 16 字节
        if m == "ext":
            n = ops[1][1]
            mm = ops[2][1]
            imm = ops[3][1] & 0xF
            vn = self._rv(n).to_bytes(16, "little")
            vm = self._rv(mm).to_bytes(16, "little")
            concat = vn + vm              # 32 bytes, [Vn0..Vn15, Vm0..Vm15]
            out_bytes = concat[imm:imm + 16]
            self._wv(d, int.from_bytes(out_bytes, "little"))
            return

        # ---- 跨寄存器传输: mov/ins/umov/smov ----
        if m in ("mov", "ins", "umov", "smov"):
            # 标量 lane 后缀 (.s[1] 等) — capstone 用 mov 作 ins 别名 (目标 lane)
            dst_lane = re.match(r'\w+\s+v\d+\.([bhsd])\[(\d+)\]', txt)
            if m == "mov" and len(ops) == 2 and not dst_lane:
                # mov v0.T, v1.T (整体复制) / mov v0.T, w0 (广播?)
                if ops[1][0] == "vreg":
                    self._wv(d, self._rv(ops[1][1]))
                else:
                    v = R(ops[1][1]) & emask
                    out = 0
                    for i in range(count):
                        out |= v << (i * esize)
                    self._wv(d, out)
                return
            if dst_lane and m == "mov":
                # mov v0.s[1], w15  => ins 别名, 仅写目标 lane
                didx = int(dst_lane.group(2))
                if ops[1][0] == "vreg":
                    src_txt = txt.split(",", 1)[1] if "," in txt else txt
                    sm = re.search(r'\[(\d+)\]', src_txt)
                    sidx = int(sm.group(1)) if sm else 0
                    v = (self._rv(ops[1][1]) >> (sidx * esize)) & emask
                else:
                    v = R(ops[1][1]) & emask
                setlane(d, didx, v)
                return
            # ins/umov/smov 带 [idx]
            idx_m = re.search(r'\[(\d+)\]', txt)
            idx = int(idx_m.group(1)) if idx_m else 0
            if m == "ins":
                # 目标 lane, 源 GPR/vreg-lane
                if ops[1][0] == "vreg":
                    src_txt = txt.split(",", 1)[1] if "," in txt else txt
                    sm = re.search(r'\[(\d+)\]', src_txt)
                    sidx = int(sm.group(1)) if sm else 0
                    v = (self._rv(ops[1][1]) >> (sidx * esize)) & emask
                else:
                    v = R(ops[1][1]) & emask
                setlane(d, idx, v)
            else:  # umov / smov: 目标 GPR
                v = (self._rv(ops[1][1]) >> (idx * esize)) & emask
                if m == "smov" and v >> (esize - 1):
                    v -= 1 << esize
                W(d, v & (MASK64 if d[0] == "x" else MASK32))
            return

        # ---- 水平归约: uaddlv/saddlv (sum all lanes → wider result) ----
        if m in ("uaddlv", "saddlv"):
            sn = ops[1][1]
            total = 0
            for i in range(count):
                s = lane(sn, i)
                if m == "saddlv" and s >> (esize - 1):
                    s -= 1 << esize
                total += s
            # 目标 element 宽度是源 2 倍: b→h, h→s, s→d
            dest_esize = esize * 2
            self._wv(d, total & ((1 << dest_esize) - 1))
            return

        raise InterpError("unimplemented simd '%s' @0x%X" % (txt, pc))


# ============ 简单平铺内存 (测试用) ============

class FlatMem:
    """稀疏内存: page dict; 用于差分测试。"""

    def __init__(self):
        self.pages = {}

    def _pg(self, addr):
        return self.pages.get(addr >> 12)

    def read(self, addr, n):
        out = bytearray()
        while n > 0:
            pg = addr >> 12
            buf = self.pages.get(pg)
            if buf is None:
                buf = bytearray(4096)
                self.pages[pg] = buf
            off = addr & 0xFFF
            take = min(n, 4096 - off)
            out += buf[off:off + take]
            addr += take
            n -= take
        return bytes(out)

    def write(self, addr, data):
        n = len(data)
        i = 0
        while i < n:
            pg = (addr + i) >> 12
            buf = self.pages.get(pg)
            if buf is None:
                buf = bytearray(4096)
                self.pages[pg] = buf
            off = (addr + i) & 0xFFF
            take = min(n - i, 4096 - off)
            buf[off:off + take] = data[i:i + take]
            i += take


if __name__ == "__main__":
    print("arm_interp self-test: import and use; see interp_test.py")
