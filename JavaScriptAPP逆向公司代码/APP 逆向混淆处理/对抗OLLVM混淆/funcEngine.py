import copy
import struct
from collections import defaultdict, deque
from miasm.ir.symbexec import SymbolicExecutionEngine
from miasm.expression.expression import *


def load_elf_info(so_path=None):
    """
    纯 struct 解析 ELF64 Program Header (PT_LOAD + PT_DYNAMIC)：
    完全绕过被篡改的 Section Header，直接提取 R_AARCH64_RELATIVE (1027) 重定位表与 BSS 范围
    """
    relocs = {}
    bss_ranges = []

    if not so_path:
        return relocs, bss_ranges

    with open(so_path, "rb") as f:
        data = f.read()

    if data[:4] != b"\x7fELF" or data[4] != 2:
        print("[!] 非 ELF64 文件，跳过重定位解析")
        return relocs, bss_range

    e_phoff = struct.unpack_from("<Q", data, 32)[0]
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 54)

    load_segs = []
    dyn_seg = None

    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from(
            "<IIQQQQQQ", data, off
        )
        if p_type == 1:  # PT_LOAD
            load_segs.append((p_vaddr, p_offset, p_filesz, p_memsz))
            if p_memsz > p_filesz:
                bss_ranges.append((p_vaddr + p_filesz, p_vaddr + p_memsz))
        elif p_type == 2:  # PT_DYNAMIC
            dyn_seg = (p_offset, p_filesz)

    def vaddr_to_off(vaddr):
        for seg_vaddr, seg_off, seg_filesz, _ in load_segs:
            if seg_vaddr <= vaddr < seg_vaddr + seg_filesz:
                return seg_off + (vaddr - seg_vaddr)
        return None

    if dyn_seg is not None:
        dyn_off, dyn_size = dyn_seg
        dt_rela = dt_relasz = 0
        dt_relaent = 24

        pos = dyn_off
        while pos + 16 <= dyn_off + dyn_size:
            d_tag, d_val = struct.unpack_from("<qQ", data, pos)
            pos += 16
            if d_tag == 0:
                break
            elif d_tag == 7:  # DT_RELA
                dt_rela = d_val
            elif d_tag == 8:  # DT_RELASZ
                dt_relasz = d_val
            elif d_tag == 9:  # DT_RELAENT
                dt_relaent = d_val

        if dt_rela and dt_relasz:
            rela_off = vaddr_to_off(dt_rela)
            if rela_off is not None:
                count = dt_relasz // dt_relaent
                for i in range(count):
                    r_offset, r_info, r_addend = struct.unpack_from("<QQq", data, rela_off + i * dt_relaent)
                    if (r_info & 0xFFFFFFFF) == 1027:  # R_AARCH64_RELATIVE
                        relocs[r_offset] = r_addend

    print(f"[+] ELF64 PT_DYNAMIC 解析完成: 重定位={len(relocs)}条, BSS={bss_ranges}")
    return relocs, bss_ranges


class FuncExecutionEngine(SymbolicExecutionEngine):
    def __init__(
        self,
        ira,
        container=None,
        so_path=None,
        state=None,
        bss_zero=True,
        follow_calls=False,
        max_call_depth=2,
    ):
        """
        @follow_calls: 是否跟进内部 BL/BLR 函数调用（默认 False，只分析当前函数，避免跑飞）
        @max_call_depth: 开启 follow_calls 时的最大函数嵌套深度
        """
        super().__init__(ira, state)
        self.container = container
        self.bin_stream = container.bin_stream if container is not None else None
        self.bss_zero = bss_zero
        self.follow_calls = follow_calls
        self.max_call_depth = max_call_depth

        self.relocs, self.bss_range = load_elf_info(so_path)
        self.mdis = None
        self.call_depth = 0
        self._ret_idx = 0

        # 记录解出的间接跳转: {br_addr: set(target_addrs)}
        self.resolved_jumps = defaultdict(set)
        # 记录所有控制流边: {block_end_addr: set(next_addrs)}
        self.cfg_edges = defaultdict(set)

    def _in_range(self, addr, addr_range):
        """兼容单个 (start,end) 和 [(start,end), ...] 列表两种形态"""
        if not addr_range:
            return False
        if isinstance(addr_range[0], int):
            return addr_range[0] <= addr < addr_range[1]
        for lo, hi in addr_range:
            if lo <= addr < hi:
                return True
        return False

    def is_plt_stub(self, mdis, addr):
        """通过前两条指令特征判断目标地址是否为 ARM64 PLT 外部函数桩"""
        try:
            instr1 = mdis.dis_instr(addr)
            instr2 = mdis.dis_instr(addr + 4)
            if (
                instr1.name == "ADRP"
                and str(instr1.args[0]) == "X16"
                and instr2.name == "LDR"
                and str(instr2.args[0]) == "X17"
            ):
                return True
        except Exception:
            pass
        return False

    def eval_exprmem(self, expr, **kwargs):
        # 1. 先走父类逻辑（优先读符号内存 / 栈）
        res = super().eval_exprmem(expr, **kwargs)

        # 2. 未命中符号内存且地址已解出为具体整数
        if isinstance(res, ExprMem) and isinstance(res.ptr, ExprInt):
            addr = int(res.ptr)
            size = res.size // 8

            # 2.1 优先查 .rela.dyn 重定位表（64位指针）
            if size == 8 and addr in self.relocs:
                return ExprInt(self.relocs[addr], 64)

            # 2.2 从 .so 静态二进制流读取
            #     注意: BSS 地址不会抛异常，只会"读不够 size 字节"，
            #     所以零填充判断必须放在长度校验之后，而不是 except 里
            raw_bytes = None
            if self.bin_stream is not None:
                try:
                    raw_bytes = self.bin_stream.getbytes(addr, size)
                except Exception:
                    raw_bytes = None
            if raw_bytes is not None and len(raw_bytes) == size:
                val = int.from_bytes(raw_bytes, byteorder="little")
                return ExprInt(val, res.size)

            # 2.3 落在 .bss 段（文件里没有实体字节）返回 0
            if self.bss_zero and self._in_range(addr, self.bss_range):
                return ExprInt(0, res.size)

        return res

    def _get_call_target(self, assignblk):
        """提取 BL / BLR 的目标地址（若已确定）"""
        instr = assignblk.instr
        if instr is None:
            return None, None

        if instr.name == "BL":
            for _, src in assignblk.items():
                if isinstance(src, ExprOp):
                    for arg in src.args:
                        if isinstance(arg, ExprLoc):
                            return "BL", self.lifter.loc_db.get_location_offset(arg.loc_key)

        elif instr.name == "BLR":
            reg_expr = instr.args[0]
            val = self.eval_expr(reg_expr)
            if isinstance(val, ExprInt):
                return "BLR", int(val)
            return "BLR", None

        return None, None

    def _skip_call(self, next_pc, target_desc):
        """跳过函数调用：保持 SP 不变，给 X0 赋一个干净的符号返回值"""
        self._ret_idx += 1
        self.symbols.symbols_id[ExprId("X0", 64)] = ExprId(f"ret_{target_desc}_{self._ret_idx}", 64)
        self.symbols.symbols_id[ExprId("PC", 64)] = ExprInt(next_pc, 64)

    def eval_updt_irblock(self, irb, step=False):
        """
        执行单个 IR 块，返回下一跳地址列表（支持单目标、双目标分支或空列表结束）
        """
        last_instr = None
        for assignblk in irb:
            instr = assignblk.instr
            last_instr = instr
            offset = instr.offset

            if step:
                print(f"0x{offset:x}  ", instr)

            # 拦截 BL / BLR
            call_type, target_addr = self._get_call_target(assignblk)
            if call_type is not None:
                next_pc = offset + 4
                is_plt = target_addr is not None and self.mdis is not None and self.is_plt_stub(self.mdis, target_addr)

                if is_plt or (not self.follow_calls) or (self.call_depth >= self.max_call_depth) or (target_addr is None):
                    desc = f"0x{target_addr:x}" if target_addr is not None else "sym"
                    if step:
                        print(f"    [!] 跳过 {call_type} {desc} -> 继续 0x{next_pc:x}")
                    self._skip_call(next_pc, desc)
                    return [next_pc]

                self.call_depth += 1
                self.symbols.symbols_id[ExprId("LR", 64)] = ExprInt(next_pc, 64)
                self.symbols.symbols_id[ExprId("PC", 64)] = ExprInt(target_addr, 64)
                if step:
                    print(f"    [->] 跟进 {call_type} 0x{target_addr:x} (LR=0x{next_pc:x})")
                return [target_addr]

            self.eval_updt_assignblk(assignblk)
            if step:
                self.dump(mems=False)
                self.dump(ids=False)
                print("=" * 80)

        dst = self.eval_expr(self.lifter.IRDst)
        end_offset = last_instr.offset if last_instr is not None else 0
        is_ret = last_instr is not None and last_instr.name == "RET"
        is_br = last_instr is not None and last_instr.name == "BR"

        # 1. 确定地址（直接跳转 / 已解出的间接跳转 BR Xn / 子函数 RET）
        if isinstance(dst, ExprInt):
            target = int(dst)
            if is_br:
                if target not in self.resolved_jumps[end_offset]:
                    self.resolved_jumps[end_offset].add(target)
                    print(f"[+] 解出间接跳转: 0x{end_offset:x} (BR) -> 0x{target:x}")
            elif is_ret and self.call_depth > 0:
                self.call_depth -= 1
            self.cfg_edges[end_offset].add(target)
            return [target]

        # 2. 函数正常返回（RET 到初始符号 LR 或栈上恢复的 @64[SP + ...]）
        if is_ret:
            if step:
                print(f"[+] 命中 RET (0x{end_offset:x})，当前路径结束")
            return []

        # 3. 条件分支（返回两个分支目标，由外层 Worklist 分别探索）
        if isinstance(dst, ExprCond):
            targets = []
            if isinstance(dst.src1, ExprInt):
                targets.append(int(dst.src1))
            if isinstance(dst.src2, ExprInt):
                targets.append(int(dst.src2))
            for t in targets:
                self.cfg_edges[end_offset].add(t)
                if is_br and t not in self.resolved_jumps[end_offset]:
                    self.resolved_jumps[end_offset].add(t)
                    print(f"[+] 解出条件间接跳转: 0x{end_offset:x} (BR) -> 0x{t:x}")
            if step:
                print(f"[!] 条件分支 0x{end_offset:x}: {[hex(t) for t in targets]}")
            return targets

        # 4. 真正的外部函数/GOT 间接跳转（BR Xn -> @64[got_addr]）
        if isinstance(dst, ExprMem):
            lr_val = self.eval_expr(ExprId("LR", 64))
            if step:
                print(f"[!] 遇到 GOT/外部跳转 {dst}，返回 LR={lr_val}")
            if isinstance(lr_val, ExprInt):
                if self.call_depth > 0:
                    self.call_depth -= 1
                return [int(lr_val)]
            return []

        if step:
            print(f"[!] 无法解析的 IRDst (0x{end_offset:x}): {type(dst).__name__} = {dst}")
        return []

    def run_at_into_func(
        self,
        mdis,
        ira,
        start_addr,
        lbl_stop=None,
        step=False,
        max_steps=1000,
        max_visit_per_block=8,
    ):
        self.mdis = mdis
        ir_cache = {}
        failed_addrs = set()
        visit_count = defaultdict(int)

        def get_irblock(addr):
            if addr in ir_cache:
                return ir_cache[addr]
            if addr in failed_addrs:
                return None
            try:
                asm_cfg = mdis.dis_multiblock(addr)
                ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)
                for blk in ir_cfg.blocks.values():
                    blk_off = mdis.loc_db.get_location_offset(blk.loc_key)
                    if blk_off is not None:
                        ir_cache[blk_off] = blk
                if addr not in ir_cache:
                    failed_addrs.add(addr)
                return ir_cache.get(addr)
            except Exception as e:
                failed_addrs.add(addr)
                if step:
                    print(f"[!] 反汇编 0x{addr:x} 失败: {e}")
                return None

        worklist = deque([(start_addr, self.get_state(), 0)])
        steps = 0

        while worklist and steps < max_steps:
            addr, state, depth = worklist.popleft()

            if visit_count[addr] >= max_visit_per_block:
                continue
            visit_count[addr] += 1
            steps += 1

            irblock = get_irblock(addr)
            if irblock is None:
                continue

            if lbl_stop is not None and irblock.loc_key == lbl_stop:
                continue

            self.set_state(state)
            self.call_depth = depth

            next_addrs = self.eval_updt_irblock(irblock, step=step)

            if len(next_addrs) == 1:
                worklist.append((next_addrs[0], self.get_state(), self.call_depth))
            elif len(next_addrs) > 1:
                cur_state = self.get_state()
                for nxt in next_addrs:
                    worklist.append((nxt, copy.deepcopy(cur_state), self.call_depth))

        print("\n" + "=" * 60)
        print(f"[+] 执行完成，共执行 {steps} 个基本块，解出 {len(self.resolved_jumps)} 处间接跳转:")
        for br_addr, targets in sorted(self.resolved_jumps.items()):
            t_str = ", ".join(f"0x{t:x}" for t in sorted(targets))
            print(f"    0x{br_addr:x} (BR)  --->  {t_str}")
        print("=" * 60)

        return self.resolved_jumps