# -*- coding: utf-8 -*-
"""诊断: 纯算 live pc=209 后路径偏离。trace pc=205..560 的所有指令。"""
import os, sys, json, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM, Insn

# 临时降低 max_insns 并 trace
vm = XPerseusVM(HERE)
img_dir = os.path.join(HERE, "main_entry")
manifest = vm.load_mem_image(img_dir, live_dispatch=True)
vm.stop_on_mismatch = False
vm.max_insns = 500000

# 包装 _h22 和 _prim_native_call 后的 pc 输出
orig_h22 = vm.handlers[0x016] if hasattr(vm, 'handlers') else None
LOG = open(os.path.join(HERE, "trace_pure.log"), "w", encoding="utf-8")

def L(msg):
    LOG.write(msg + "\n")
    print(msg)

# 用 step 模式 trace: 直接 monkey-patch run 方法
orig_run = vm.run
def trace_run():
    fr = vm.frame
    n = 0
    while not vm.halted and n < 300:
        pc = fr.pc
        if pc * 48 + 48 > len(vm.bc):
            L("pc=%d OUT OF BC" % pc)
            break
        insn = Insn(vm.bc, pc * 48)
        op = insn.opcode
        b0 = insn.byte0; b1 = insn.byte1; hiword = insn.hiword
        f16 = insn.field16
        # 执行前 slot 状态 (只看 0/5/20)
        s0 = fr.r_sec64(0)
        s5 = fr.r_sec64(5)
        s20 = fr.r_sec64(20)
        L("pc=%d op=0x%03X b0=%d b1=%d hw=%d f16=0x%X | s0=0x%X s5=0x%X s20=0x%X"
          % (pc, op, b0, b1, hiword, f16, s0, s5, s20))
        handler = vm.handlers.get(op)
        if handler is None:
            L("  no handler for op 0x%X" % op)
            break
        try:
            handler(insn)
        except Exception as e:
            L("  EXC: %r" % e)
            break
        n += 1
        # 检测路径偏离
        if pc == 209 and op == 0x016:
            # ptr_native 处理后 fr.pc 应该指向下一指令
            L("  >> after pc=209 native: fr.pc=%d" % fr.pc)
        if pc == 212 and op == 0x063:
            L("  >> op99@212: s5=0x%X s0=0x%X eq=%s -> next pc=%d"
              % (fr.r_sec64(5), fr.r_sec64(0),
                 fr.r_sec64(5) == fr.r_sec64(0), fr.pc))
        if pc == 215 and op == 0x063:
            L("  >> op99@215: s20=0x%X s0=0x%X eq=%s -> next pc=%d"
              % (fr.r_sec64(20), fr.r_sec64(0),
                 fr.r_sec64(20) == fr.r_sec64(0), fr.pc))
        if fr.pc > 560:
            L("  >> exceeded 560, stop")
            break
    L("ended: halted=%s pc=%d n=%d" % (vm.halted, fr.pc, n))

trace_run()
LOG.close()
