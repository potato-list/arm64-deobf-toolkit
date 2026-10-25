from miasm.ir.symbexec import SymbolicExecutionEngine
from miasm.expression.expression import *


class FuncExecutionEngine(SymbolicExecutionEngine):
    def __init__(self, ira):
        super().__init__(ira)
        self.jump = False

    def is_function_call_assignblk(self, assignblk):
        for dst, src in assignblk.items():
            instr = assignblk.instr
            if instr.name == "BL":
                if isinstance(src, ExprOp):
                    for i, arg in enumerate(src.args):
                        if isinstance(arg, ExprLoc):
                            return 1, arg
        return 0, False

    def eval_updt_irblock(self, irb, step=False):
        """
        Symbolic execution of the @irb on the current state
        @irb: irbloc instance
        @step: display intermediate steps
        """
        for assignblk in irb:
            instr = assignblk.instr
            offset = instr.offset
            if step:
                print(f"0x{offset:x}  ", instr)
                print('Assignblk:')
                print(assignblk)
                print('_' * 80)

            self.eval_updt_assignblk(assignblk)
            if step:
                self.dump(mems=False)
                self.dump(ids=False)
                print('=' * 80)

            status, is_jump = self.is_function_call_assignblk(assignblk)
            if status == 1:
                new_offset = 0
                for variable, value in self.symbols.symbols_id.items():
                    if variable.name == "X0":
                        new_offset = value.args[0].arg
                self.symbols.symbols_id[ExprId("LR", 64)] = ExprInt(instr.offset + 4, 64)
                self.symbols.symbols_id[ExprId("PC", 64)] = ExprInt(new_offset, 64)
                self.jump = True
                return new_offset

        dst = self.eval_expr(self.lifter.IRDst)
        return dst

    def _resolve_concrete_addr(self, addr, loc_db):
        """
        将跳转目标解析为具体的整型地址。
        若包含符号未决表达式（如 ExprOp, ExprCond, ExprMem 等），返回 None。
        """
        if isinstance(addr, int):
            return addr
        if isinstance(addr, ExprInt):
            return int(addr)
        if isinstance(addr, ExprLoc):
            loc_offset = loc_db.get_location_offset(addr.loc_key)
            if loc_offset is not None:
                return int(loc_offset)
        return None

    def run_at_into_func(self, mdis, ira, addr, lbl_stop=None, step=False, deep=1):
        # 初始地址校验
        init_addr = self._resolve_concrete_addr(addr, mdis.loc_db)
        if init_addr is None:
            return addr

        asm_cfg = mdis.dis_multiblock(init_addr)
        ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)

        while True:
            # 1. 尝试直接按当前类型取块（支持 loc_key 与 int）
            irblock = ir_cfg.get_block(addr)

            # 2. 如果当前 CFG 里没有，尝试转为具体物理地址跨块反汇编
            if irblock is None:
                concrete_addr = self._resolve_concrete_addr(addr, mdis.loc_db)

                # 如果是 ExprOp, ExprCond 等非确定值，说明遇到动态/间接跳转花指令，正常停下
                if concrete_addr is None:
                    if step:
                        print(f"[!] 遇到符号化/未决跳转目标: {addr}，停止单步追踪。")
                    break

                if deep:
                    try:
                        asm_cfg = mdis.dis_multiblock(concrete_addr)
                        ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)
                        deep -= 1
                        print(
                            "**************************************** [jump] ****************************************")
                        irblock = ir_cfg.get_block(concrete_addr)
                        addr = concrete_addr
                    except Exception as e:
                        if step:
                            print(f"[!] 反汇编分支地址 0x{concrete_addr:X} 失败: {e}")
                        break

                elif self.jump:
                    self.jump = False
                    try:
                        asm_cfg = mdis.dis_multiblock(concrete_addr)
                        ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)
                        print("**************************************** [ret] ****************************************")
                        irblock = ir_cfg.get_block(concrete_addr)
                        addr = concrete_addr
                    except Exception as e:
                        if step:
                            print(f"[!] 返回地址 0x{concrete_addr:X} 反汇编失败: {e}")
                        break

            # 仍无法获取基本块则退出
            if irblock is None:
                break

            if irblock.loc_key == lbl_stop:
                break

            # 符号执行推进当前块，并返回下一跳 IRDst
            addr = self.eval_updt_irblock(irblock, step=step)

        return addr