from miasm.ir.symbexec import SymbolicExecutionEngine
from miasm.expression.expression import *
from miasm.core.utils import viewitems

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
                for variable, value in viewitems(self.symbols.symbols_id):
                    if variable.name == "X0":
                        new_offset = value.args[0].arg
                self.symbols.symbols_id[ExprId("LR", 64)] = ExprInt(instr.offset + 4, 64)
                self.symbols.symbols_id[ExprId("PC", 64)] = ExprInt(new_offset, 64)
                self.jump = True
                return new_offset
        dst = self.eval_expr(self.lifter.IRDst)
        # 处理OLLVM ExprCond条件分支
        if isinstance(dst, ExprInt):
            return int(dst)
        elif isinstance(dst, ExprCond):
            print(f"[!] 遇到OLLVM条件分支 ExprCond: {dst}")
            true_addr = dst.src1
            false_addr = dst.src2
            if isinstance(true_addr, ExprInt):
                return int(true_addr)
            elif isinstance(false_addr, ExprInt):
                return int(false_addr)
            else:
                raise Exception("分支目标仍是符号，无法继续模拟")
        elif isinstance(dst, ExprId) and dst.name == "LR":
            print("[+] 命中RET，函数执行结束(LR)")
            return None
        else:
            raise Exception(f"不支持的IRDst类型: {type(dst)} value={dst}")

    def run_at_into_func(self, mdis, ira, addr, lbl_stop=None, step=False, deep=1):
        asm_cfg = mdis.dis_multiblock(addr)
        ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)
        while True:
            irblock = ir_cfg.get_block(addr)
            if irblock is None and deep:
                asm_cfg = mdis.dis_multiblock(addr)
                ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)
                deep -= 1
                print("**************************************** [jump] ****************************************")
                continue
            if irblock is None and self.jump:
                self.jump = False
                asm_cfg = mdis.dis_multiblock(addr)
                ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)
                print("**************************************** [ret] ****************************************")
                continue
            if irblock is None:
                break
            if lbl_stop is not None and irblock.loc_key == lbl_stop:
                break
            addr = self.eval_updt_irblock(irblock, step=step)
            if addr is None:
                break
        return addr
