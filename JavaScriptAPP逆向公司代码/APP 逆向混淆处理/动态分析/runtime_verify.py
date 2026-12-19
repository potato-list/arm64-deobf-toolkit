# -*- coding: utf-8 -*-
"""Unicorn 受控 ARM64 函数等价执行，不模拟完整 Android 加载器或系统环境。

退出码：0=pass，1=fail（发现差异），2=inconclusive，3=error。
"""
import argparse
import importlib.util
import json
from pathlib import Path
import struct
import sys
import time


SCHEMA_VERSION = 1
PAGE_SIZE = 0x1000
STACK_SIZE = 0x100000
DEFAULT_DYN_BASE = 0x10000000
MASK64 = 0xFFFFFFFFFFFFFFFF


def parse_int(value):
    try:
        return int(value, 0)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError("需要整数或 0x 十六进制值: %r" % value)


def _load_vmp_detect():
    path = Path(__file__).resolve().parents[1] / "函数切片" / "vmp_detect.py"
    spec = importlib.util.spec_from_file_location("deobf_vmp_detect_runtime", str(path))
    if spec is None or spec.loader is None:
        raise ImportError("无法加载 %s" % path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _load_unicorn():
    try:
        import unicorn
        from unicorn import arm64_const
    except ImportError:
        raise RuntimeError("需要 unicorn（ARM64）；当前未执行任何运行等价验证")
    return unicorn, arm64_const


def _align_down(value):
    return value & ~(PAGE_SIZE - 1)


def _align_up(value):
    return (value + PAGE_SIZE - 1) & ~(PAGE_SIZE - 1)


class ElfImage(object):
    def __init__(self, path):
        self.path = str(path)
        self.elf = _load_vmp_detect().ElfLite(self.path)
        self.data = self.elf.data
        if len(self.data) < 64 or struct.unpack_from("<H", self.data, 0x12)[0] != 183:
            raise ValueError("不是 AArch64 ELF: %s" % path)
        self.elf_type = struct.unpack_from("<H", self.data, 0x10)[0]
        if self.elf_type not in (2, 3):
            raise ValueError("只支持 ET_EXEC/ET_DYN: %s" % path)
        if not self.elf.loads:
            raise ValueError("ELF 没有 PT_LOAD: %s" % path)

    def mapped_ranges(self, bias):
        ranges = []
        for vaddr, offset, file_size, mem_size, flags in self.elf.loads:
            if not mem_size:
                continue
            if offset + file_size > len(self.data):
                raise ValueError("PT_LOAD 文件区间越界: %s" % self.path)
            ranges.append((_align_down(bias + vaddr),
                           _align_up(bias + vaddr + mem_size)))
        return _merge_ranges(ranges)

    def executable_ranges(self, bias):
        return [(bias + vaddr, bias + vaddr + mem_size)
                for vaddr, _offset, _file_size, mem_size, flags in self.elf.loads
                if flags & 1 and mem_size]


def _merge_ranges(ranges):
    merged = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def _in_ranges(address, ranges):
    return any(start <= address < end for start, end in ranges)


def _free_address(preferred, size, occupied):
    address = preferred
    while _in_ranges(address, occupied) or _in_ranges(address + size - 1, occupied) or any(
            start < address + size and address < end for start, end in occupied):
        address += 0x10000000
    return address


def _map_image(uc, image, bias, unicorn):
    for start, end in image.mapped_ranges(bias):
        uc.mem_map(start, end - start, unicorn.UC_PROT_ALL)
    for vaddr, offset, file_size, _mem_size, _flags in image.elf.loads:
        if file_size:
            uc.mem_write(bias + vaddr, image.data[offset:offset + file_size])
    for r_offset, addend in image.elf.relocs.items():
        if not any(vaddr <= r_offset < vaddr + mem_size
                   for vaddr, _offset, _file_size, mem_size, _flags in image.elf.loads):
            raise ValueError("R_AARCH64_RELATIVE 目标不在 PT_LOAD 内: 0x%X" % r_offset)
        uc.mem_write(bias + r_offset, struct.pack("<Q", (bias + addend) & MASK64))


def _unsupported_control_integrity(word):
    # 明确拒绝 PAC/BTI，而非把 Unicorn 对其支持程度误当语义证明。
    if (word & 0xFFFFFC00) in (0xD71F0800, 0xD71F0C00,
                                0xD73F0800, 0xD73F0C00):
        return "PAC 间接分支"
    if word in (0xD65F0BFF, 0xD65F0FFF):
        return "PAC 返回"
    if (word & 0xFFFF0000) == 0xDAC10000 or (word & 0xFFFFFC00) == 0x9AC23000:
        return "PAC/AUT/XPAC 指令"
    if (word & 0xFFFFF01F) == 0xD503201F:
        hint = (word >> 5) & 0x7F
        if hint in (0x07, 0x08, 0x09, 0x0A, 0x0B, 0x20, 0x22, 0x24, 0x26) or 0x18 <= hint <= 0x1F:
            return "PAC/BTI HINT 指令"
    return None


def _execute(image, bias, entry, args, stack_base, stop, max_instructions, timeout_ms,
             unicorn, arm):
    uc = unicorn.Uc(unicorn.UC_ARCH_ARM64, unicorn.UC_MODE_ARM)
    _map_image(uc, image, bias, unicorn)
    uc.mem_map(stack_base, STACK_SIZE, unicorn.UC_PROT_READ | unicorn.UC_PROT_WRITE)
    uc.mem_map(stop, PAGE_SIZE, unicorn.UC_PROT_READ | unicorn.UC_PROT_EXEC)
    # 正常 RET 到 stop 时 emu_start 的 end 会先停止；BRK 仅防止意外继续执行。
    uc.mem_write(stop, struct.pack("<I", 0xD4200000))
    for index in range(31):
        uc.reg_write(getattr(arm, "UC_ARM64_REG_X%d" % index), 0)
    for index, value in enumerate(args):
        uc.reg_write(getattr(arm, "UC_ARM64_REG_X%d" % index), value & MASK64)
    uc.reg_write(arm.UC_ARM64_REG_SP, stack_base + STACK_SIZE - 0x100)
    uc.reg_write(arm.UC_ARM64_REG_LR, stop)
    uc.reg_write(arm.UC_ARM64_REG_NZCV, 0)
    exec_ranges = image.executable_ranges(bias)
    runtime_entry = bias + entry
    if not _in_ranges(runtime_entry, exec_ranges):
        raise ValueError("入口 0x%X 不在可执行 PT_LOAD 内" % entry)
    state = {"instructions": 0, "writes": [], "reason": None, "detail": None,
             "last_word": None}

    def fail(reason, detail=None):
        if state["reason"] is None:
            state["reason"] = reason
            state["detail"] = detail
        uc.emu_stop()

    def on_code(emu, address, _size, _user):
        state["instructions"] += 1
        if not _in_ranges(address, exec_ranges):
            fail("external_control_flow", "执行离开原 ELF 可执行段: 0x%X" % address)
            return
        word = struct.unpack("<I", bytes(emu.mem_read(address, 4)))[0]
        state["last_word"] = word
        reason = _unsupported_control_integrity(word)
        if reason:
            fail("pac_bti_unsupported", "0x%X: %s" % (address, reason))

    def on_write(_emu, _access, address, size, _value, _user):
        state["writes"].append((address, size))

    def on_unmapped(_emu, access, address, size, _value, _user):
        reason = "external_call_or_unmapped_fetch" if access == unicorn.UC_MEM_FETCH_UNMAPPED else "unmapped_memory_access"
        fail(reason, "access=%s address=0x%X size=%d" % (access, address, size))
        return False

    def on_invalid(_emu, _user):
        fail("invalid_or_unsupported_instruction")
        return False

    uc.hook_add(unicorn.UC_HOOK_CODE, on_code)
    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, on_write)
    uc.hook_add(unicorn.UC_HOOK_MEM_READ_UNMAPPED | unicorn.UC_HOOK_MEM_WRITE_UNMAPPED |
                unicorn.UC_HOOK_MEM_FETCH_UNMAPPED, on_unmapped)
    uc.hook_add(unicorn.UC_HOOK_INSN_INVALID, on_invalid)
    started = time.monotonic()
    try:
        uc.emu_start(runtime_entry, stop, timeout=timeout_ms * 1000,
                     count=max_instructions)
    except unicorn.UcError as exc:
        if state["reason"] is None:
            state["reason"] = "unicorn_execution_error"
            state["detail"] = str(exc)
    elapsed_ms = (time.monotonic() - started) * 1000.0
    if state["reason"] is None:
        pc = uc.reg_read(arm.UC_ARM64_REG_PC)
        if pc != stop:
            if state["instructions"] >= max_instructions:
                state["reason"] = "instruction_limit"
            elif elapsed_ms >= timeout_ms:
                state["reason"] = "time_limit"
            else:
                state["reason"] = "stopped_before_return"
            state["detail"] = "PC=0x%X，未由 LR 正常到达停止地址 0x%X" % (pc, stop)
        else:
            last = state["last_word"]
            normal_ret = last is not None and (last & 0xFFFFFC1F) == 0xD65F0000
            br_lr = last == 0xD61F03C0
            if not normal_ret and not br_lr:
                state["reason"] = "external_control_flow"
                state["detail"] = "到达停止地址的最后指令不是 RET/BR LR，不能视为正常函数返回"
    result = {
        "status": "completed" if state["reason"] is None else "inconclusive",
        "reason": state["reason"],
        "detail": state["detail"],
        "instructions": state["instructions"],
        "elapsed_ms": round(elapsed_ms, 3),
        "return_registers": {"x0": "0x%X" % uc.reg_read(arm.UC_ARM64_REG_X0)},
        "memory_write_events": len(state["writes"]),
    }
    return result, uc, state["writes"]


def _touched_addresses(write_lists):
    touched = set()
    for writes in write_lists:
        for address, size in writes:
            touched.update(range(address, address + size))
    return touched


def _read_addresses(uc, addresses):
    # 合并连续字节，避免逐字节调用 Unicorn。
    result = {}
    for start, end in _merge_ranges(sorted((a, a + 1) for a in addresses)):
        data = bytes(uc.mem_read(start, end - start))
        for index, value in enumerate(data):
            result[start + index] = value
    return result


def verify(original_path, patched_path, entry, args=(), max_instructions=100000,
           timeout_ms=1000, base=None):
    args = [int(value) for value in args]
    if len(args) > 8:
        raise ValueError("最多支持 8 个参数（X0..X7）")
    if max_instructions <= 0 or timeout_ms <= 0:
        raise ValueError("指令数和时间限制必须大于 0")
    original, patched = ElfImage(original_path), ElfImage(patched_path)
    if original.elf_type != patched.elf_type:
        raise ValueError("原始和 Patch ELF 类型不同")
    if original.elf_type == 2:
        if base not in (None, 0):
            raise ValueError("ET_EXEC 不使用非零 load bias")
        bias = 0
    else:
        bias = DEFAULT_DYN_BASE if base is None else int(base)
        if bias < 0 or bias % PAGE_SIZE:
            raise ValueError("ET_DYN load bias 必须是非负页对齐值")
    occupied = _merge_ranges(original.mapped_ranges(bias) + patched.mapped_ranges(bias))
    stack_base = _free_address(0x70000000, STACK_SIZE, occupied)
    stop = _free_address(0x71000000, PAGE_SIZE, occupied + [(stack_base, stack_base + STACK_SIZE)])
    unicorn, arm = _load_unicorn()
    first = _execute(original, bias, entry, args, stack_base, stop,
                     max_instructions, timeout_ms, unicorn, arm)
    if first[0]["status"] != "completed":
        return _result(entry, args, bias, max_instructions, timeout_ms,
                       "inconclusive", first[0], None, first[0]["reason"])
    second = _execute(patched, bias, entry, args, stack_base, stop,
                      max_instructions, timeout_ms, unicorn, arm)
    if second[0]["status"] != "completed":
        return _result(entry, args, bias, max_instructions, timeout_ms,
                       "inconclusive", first[0], second[0], second[0]["reason"])

    first_result, first_uc, first_writes = first
    second_result, second_uc, second_writes = second
    touched = _touched_addresses([first_writes, second_writes])
    first_memory = _read_addresses(first_uc, touched)
    second_memory = _read_addresses(second_uc, touched)
    differences = []
    if first_result["return_registers"]["x0"] != second_result["return_registers"]["x0"]:
        differences.append({"kind": "register", "register": "x0",
                            "original": first_result["return_registers"]["x0"],
                            "patched": second_result["return_registers"]["x0"]})
    for address in sorted(touched):
        if first_memory[address] != second_memory[address]:
            differences.append({"kind": "memory", "address": "0x%X" % address,
                                "original": "0x%02X" % first_memory[address],
                                "patched": "0x%02X" % second_memory[address]})
            if len(differences) >= 32:
                break
    status = "fail" if differences else "pass"
    result = _result(entry, args, bias, max_instructions, timeout_ms,
                     status, first_result, second_result,
                     None if status == "pass" else "observable_difference")
    result["comparison"] = {
        "registers": ["x0"],
        "written_memory": "两边所有被写字节的最终值",
        "memory_compared_bytes": len(touched),
        "differences_truncated": len(differences) >= 32,
        "differences": differences,
    }
    return result


def _result(entry, args, bias, max_instructions, timeout_ms, status, original, patched, reason):
    return {
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "equivalent": True if status == "pass" else False if status == "fail" else None,
        "reason": reason,
        "scope": "受控 Unicorn 函数执行；不是完整 Android 加载器、系统调用或外部环境证明",
        "entry_vaddr": "0x%X" % entry,
        "load_bias": "0x%X" % bias,
        "arguments": ["0x%X" % (value & MASK64) for value in args],
        "limits": {"max_instructions": max_instructions, "timeout_ms": timeout_ms},
        "original": original,
        "patched": patched,
    }


def build_parser():
    parser = argparse.ArgumentParser(
        description="原始/Patch AArch64 ELF 的受控 Unicorn 等价执行",
        epilog="退出码：0 pass；1 fail；2 inconclusive；3 error。entry/arg 使用 ELF VA 和整数值。")
    parser.add_argument("--original", required=True, help="原始 ARM64 ELF")
    parser.add_argument("--patched", required=True, help="Patch ARM64 ELF")
    parser.add_argument("--entry", required=True, type=parse_int, help="函数入口 ELF 虚拟地址")
    parser.add_argument("--arg", action="append", type=parse_int, default=[],
                        help="依次写入 X0..X7，可重复")
    parser.add_argument("--base", type=parse_int, help="ET_DYN 共同 load bias，默认 0x10000000")
    parser.add_argument("--max-instructions", type=int, default=100000)
    parser.add_argument("--timeout-ms", type=int, default=1000)
    parser.add_argument("--output", help="同时写入 JSON 文件；结果总输出到 stdout")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    exit_codes = {"pass": 0, "fail": 1, "inconclusive": 2, "error": 3}
    try:
        result = verify(args.original, args.patched, args.entry, args.arg,
                        args.max_instructions, args.timeout_ms, args.base)
    except Exception as exc:
        result = {"schema_version": SCHEMA_VERSION, "status": "error",
                  "equivalent": None, "error": str(exc),
                  "scope": "未获得受控运行等价结论"}
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    sys.stdout.write(text)
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(text)
        except OSError as exc:
            print("runtime_verify: 无法写输出: %s" % exc, file=sys.stderr)
            return 3
    return exit_codes[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
