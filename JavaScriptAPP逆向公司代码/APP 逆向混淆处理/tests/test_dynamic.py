# -*- coding: utf-8 -*-
"""动态轨迹、部分 IR 与受控运行验证的自包含回归测试。"""
import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
DYNAMIC_DIR = ROOT / "动态分析"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


DYNAMIC = load_module("tested_vmp_dynamic", DYNAMIC_DIR / "vmp_dynamic.py")
IR = load_module("tested_vmp_ir", DYNAMIC_DIR / "vmp_ir.py")
RUNTIME = load_module("tested_runtime_verify", DYNAMIC_DIR / "runtime_verify.py")
try:
    import unicorn  # noqa: F401
    UNICORN_AVAILABLE = True
except ImportError:
    UNICORN_AVAILABLE = False


def make_elf(words, tail=b"", relative=None):
    """自制 ET_DYN AArch64：RX PT_LOAD，VA=0x1000，文件偏移=0x100。"""
    code = b"".join(struct.pack("<I", word) for word in words) + tail
    data = bytearray(0x100 + len(code))
    data[:16] = b"\x7fELF\x02\x01\x01" + b"\0" * 9
    struct.pack_into("<HHI", data, 0x10, 3, 183, 1)  # ET_DYN, EM_AARCH64, version
    struct.pack_into("<Q", data, 0x20, 0x40)
    struct.pack_into("<HH", data, 0x36, 56, 1)
    struct.pack_into("<IIQQQQQQ", data, 0x40,
                     1, 5, 0x100, 0x1000, 0x1000,
                     len(code), len(code), 0x1000)
    data[0x100:] = code
    if relative is not None:
        r_offset, addend = relative
        # ElfLite 也支持无 section 的 SO；这里特意走 SHT_RELA 验证 R_RELATIVE。
        if len(data) < 0x140:
            data.extend(b"\0" * (0x140 - len(data)))
        data.extend(b"\0" * (0x140 + 24 - len(data)))
        struct.pack_into("<QQq", data, 0x140, r_offset, 1027, addend)
        data.extend(b"\0" * (0x180 + 128 - len(data)))
        struct.pack_into("<Q", data, 0x28, 0x180)
        struct.pack_into("<HH", data, 0x3A, 64, 2)
        struct.pack_into("<I", data, 0x180 + 64 + 4, 4)  # SHT_RELA
        struct.pack_into("<Q", data, 0x180 + 64 + 0x18, 0x140)
        struct.pack_into("<Q", data, 0x180 + 64 + 0x20, 24)
        struct.pack_into("<Q", data, 0x180 + 64 + 0x38, 24)
    return bytes(data)


def trace_event(kind, offset, **extra):
    event = {
        "schema_version": 1,
        "event": kind,
        "module": "libselftest.so",
        "module_base": "0x10000000",
        "file_offset": hex(offset),
        "runtime_address": "0x10001000",
        "thread_id": 7,
        "registers": {"x0": "0x2A", "sp": "0x700FF000", "lr": "0x71000000"},
    }
    event.update(extra)
    return event


class TraceAndIrTests(unittest.TestCase):
    def test_vmp_candidates_are_converted_to_file_offsets(self):
        with tempfile.TemporaryDirectory() as td:
            so = Path(td) / "self.so"
            vmp = Path(td) / "vmp.json"
            so.write_bytes(make_elf([0x91000400, 0xFFFFFFFF, 0xD65F03C0, 0xD61F0020]))
            vmp.write_text(json.dumps({"candidates": [{
                "br": "0x100C",
                "table": {"handlers": ["0x1000"]},
                "rel32": {"targets": ["0x1004"]},
            }]}), encoding="utf-8")
            hooks = DYNAMIC.load_vmp_hooks(str(vmp), str(so))
        self.assertEqual(hooks, {"handlers": [0x100, 0x104], "brs": [0x10C]})

    def test_ndjson_coverage_sources_and_unknown_fidelity(self):
        with tempfile.TemporaryDirectory() as td:
            so = Path(td) / "self.so"
            vmp = Path(td) / "vmp.json"
            trace = Path(td) / "trace.ndjson"
            so.write_bytes(make_elf([0x91000400, 0xFFFFFFFF, 0xD65F03C0, 0xD61F0020]))
            vmp.write_text(json.dumps({"candidates": [{
                "br": "0x100C",
                "table": {"handlers": ["0x1000"]},
                "rel32": {"targets": ["0x1000"]},
            }]}), encoding="utf-8")
            events = [
                trace_event("handler", 0x100),
                trace_event("br", 0x10C, br_register="x1",
                            target="0x10001000", target_module_offset="0x1000"),
            ]
            trace.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
            result = IR.build_ir(str(so), str(vmp), str(trace))
            static_only = IR.build_ir(str(so), str(vmp))

        self.assertTrue(result["partial"])
        self.assertTrue(result["not_original_source"])
        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(len(result["handlers"]), 1)
        handler = result["handlers"][0]
        self.assertEqual(handler["evidence_level"], "static_and_dynamic")
        self.assertEqual(handler["dynamic_coverage"]["total"], 2)
        self.assertEqual([s["field"] for s in handler["static_sources"]],
                         ["table.handlers", "rel32.targets"])
        unknown = handler["instructions"][1]
        self.assertEqual(unknown["op"], "unknown")
        self.assertEqual(unknown["source_category"], "raw")
        self.assertEqual(unknown["text"], ".word 0xFFFFFFFF")
        self.assertEqual(unknown["opcode"], "0xFFFFFFFF")
        self.assertEqual(unknown["file_offset"], "0x104")
        self.assertEqual(static_only["handlers"][0]["evidence_level"], "static_only")

    def test_malformed_ndjson_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            trace = Path(td) / "bad.ndjson"
            trace.write_text('{"schema_version":1,"event":"handler"}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "file_offset"):
                IR.read_ndjson(str(trace))


@unittest.skipUnless(UNICORN_AVAILABLE, "未安装 Unicorn，跳过实际动态执行")
class RuntimeVerifyTests(unittest.TestCase):
    def pair(self, td, original_words, patched_words=None, tail=b"", relative=None):
        original = Path(td) / "original.so"
        patched = Path(td) / "patched.so"
        original.write_bytes(make_elf(original_words, tail, relative))
        patched.write_bytes(make_elf(
            original_words if patched_words is None else patched_words, tail, relative))
        return str(original), str(patched)

    def test_identical_elf_passes_and_relative_relocation_is_applied(self):
        # ADR X1,0x1010; LDR X0,[X1]; RET。数据由 RELATIVE 填成 B+0x2A。
        words = [0x10000081, 0xF9400020, 0xD65F03C0, 0xD503201F]
        with tempfile.TemporaryDirectory() as td:
            original, patched = self.pair(td, words, tail=b"\0" * 8,
                                          relative=(0x1010, 0x2A))
            result = RUNTIME.verify(original, patched, 0x1000, timeout_ms=2000)
        self.assertEqual(result["status"], "pass", result)
        self.assertIs(result["equivalent"], True)
        expected = "0x%X" % (RUNTIME.DEFAULT_DYN_BASE + 0x2A)
        self.assertEqual(result["original"]["return_registers"]["x0"], expected)
        self.assertEqual(result["patched"]["return_registers"]["x0"], expected)

    def test_return_value_difference_is_fail(self):
        # ADD X0,X0,#1 / #2; RET
        with tempfile.TemporaryDirectory() as td:
            original, patched = self.pair(td, [0x91000400, 0xD65F03C0],
                                          [0x91000800, 0xD65F03C0])
            result = RUNTIME.verify(original, patched, 0x1000, args=[41])
        self.assertEqual(result["status"], "fail", result)
        self.assertIs(result["equivalent"], False)
        self.assertEqual(result["comparison"]["differences"][0]["kind"], "register")

    def test_written_memory_difference_is_fail_even_with_same_x0(self):
        # STR X0,[X1] 与 STR X2,[X1]；X2 初始为 0，因此只改变内存副作用。
        with tempfile.TemporaryDirectory() as td:
            original, patched = self.pair(td, [0xF9000020, 0xD65F03C0, 0, 0],
                                          [0xF9000022, 0xD65F03C0, 0, 0], tail=b"\0" * 8)
            result = RUNTIME.verify(original, patched, 0x1000,
                                    args=[1, RUNTIME.DEFAULT_DYN_BASE + 0x1010])
        self.assertEqual(result["status"], "fail", result)
        self.assertTrue(any(d["kind"] == "memory"
                            for d in result["comparison"]["differences"]))

    def test_invalid_and_pac_bti_are_never_pass(self):
        with tempfile.TemporaryDirectory() as td:
            original, patched = self.pair(td, [0xFFFFFFFF, 0xD65F03C0])
            invalid = RUNTIME.verify(original, patched, 0x1000)
            original, patched = self.pair(td, [0xD503233F, 0xD65F03C0])  # PACIASP
            pac = RUNTIME.verify(original, patched, 0x1000)
            original, patched = self.pair(td, [0xD61F0000])  # BR X0，不是正常返回
            external = RUNTIME.verify(original, patched, 0x1000, args=[0x71000000])
        self.assertEqual(invalid["status"], "inconclusive", invalid)
        self.assertIsNone(invalid["equivalent"])
        self.assertEqual(pac["status"], "inconclusive", pac)
        self.assertEqual(pac["reason"], "pac_bti_unsupported")
        self.assertEqual(external["status"], "inconclusive", external)
        self.assertEqual(external["reason"], "external_control_flow")


if __name__ == "__main__":
    unittest.main(verbosity=2)
