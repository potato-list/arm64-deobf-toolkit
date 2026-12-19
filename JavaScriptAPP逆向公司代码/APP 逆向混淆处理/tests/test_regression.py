# -*- coding: utf-8 -*-
"""反混淆工具回归测试。

默认只依赖标准库: miasm 不存在时用最小 stub 导入模块, 测试纯位模式解码、
JSON 交接、Patch 和批量扫描。设置 DEOBF_SAMPLE_ROOT=F:/so文件库合计 后,
额外运行 metasec/sgmain 的真实样本黄金基线。
"""
import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import types
import unittest


ROOT = Path(__file__).resolve().parents[1]
SLICE_DIR = ROOT / "函数切片"
OLLVM_DIR = ROOT / "对抗OLLVM混淆"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def install_light_stubs():
    """只替代第三方导入符号; 被测的项目函数仍执行真实实现。"""
    if importlib.util.find_spec("pyparsing") is None:
        pyparsing = types.ModuleType("pyparsing")
        pyparsing.infixNotation = lambda *a, **kw: None
        sys.modules["pyparsing"] = pyparsing

    if importlib.util.find_spec("miasm") is None:
        miasm = types.ModuleType("miasm")
        analysis = types.ModuleType("miasm.analysis")
        binary = types.ModuleType("miasm.analysis.binary")
        machine = types.ModuleType("miasm.analysis.machine")
        core = types.ModuleType("miasm.core")
        locationdb = types.ModuleType("miasm.core.locationdb")
        binary.Container = type("Container", (), {})
        machine.Machine = type("Machine", (), {})
        locationdb.LocationDB = type("LocationDB", (), {})
        sys.modules.update({
            "miasm": miasm,
            "miasm.analysis": analysis,
            "miasm.analysis.binary": binary,
            "miasm.analysis.machine": machine,
            "miasm.core": core,
            "miasm.core.locationdb": locationdb,
        })

    engine = types.ModuleType("funcEngine")

    class StubEngine(object):
        def __init__(self, *args, **kwargs):
            pass

        def run_at_into_func(self, *args, **kwargs):
            raise RuntimeError("测试注入的符号执行异常")

    engine.FuncExecutionEngine = StubEngine
    engine.load_elf_info = lambda path: ({}, {})
    sys.modules["funcEngine"] = engine


VMP = load_module("deobf_vmp", SLICE_DIR / "vmp_detect.py")
install_light_stubs()
sys.path.insert(0, str(OLLVM_DIR))
AUTO = load_module("deobf_auto_patch", OLLVM_DIR / "auto_patch_ollvm.py")
BATCH = load_module("deobf_batch", OLLVM_DIR / "batch_deobf_all.py")
sys.path.insert(0, str(SLICE_DIR))
SLICE = load_module("slice_rebuild", SLICE_DIR / "slice_rebuild.py")
UNSPLIT = load_module("deobf_unsplit", SLICE_DIR / "unsplit_patch.py")


def make_elf(words):
    """一个 RX PT_LOAD, vaddr=0x1000, file offset=0x100。"""
    code = b"".join(struct.pack("<I", w) for w in words)
    data = bytearray(0x100 + len(code))
    data[:16] = b"\x7fELF\x02\x01\x01" + b"\0" * 9
    struct.pack_into("<Q", data, 0x20, 0x40)       # e_phoff
    struct.pack_into("<HH", data, 0x36, 56, 1)     # phentsize, phnum
    struct.pack_into("<IIQQQQQQ", data, 0x40,
                     1, 5, 0x100, 0x1000, 0x1000,
                     len(code), len(code), 0x1000)
    data[0x100:] = code
    return bytes(data)


class LogicalImmediateTests(unittest.TestCase):
    def test_and_64_complete_logical_immediate(self):
        # AND X8, X8, #0x7F: sf=1, N=1, immr=0, imms=6
        self.assertEqual(VMP.and_mask_value(0x92401908), 0x7F)

    def test_and_32_low_mask(self):
        # AND W8, W8, #0x3F
        self.assertEqual(VMP.and_mask_value(0x12001508), 0x3F)

    def test_non_and_has_no_mask(self):
        self.assertIsNone(VMP.and_mask_value(0xD503201F))


class JumpHintJsonTests(unittest.TestCase):
    def write_hints(self, directory, items):
        path = Path(directory) / "vmp.json"
        path.write_text(json.dumps(items), encoding="utf-8")
        return str(path)

    def test_exact_possible_and_table_targets_are_separated(self):
        with tempfile.TemporaryDirectory() as td:
            path = self.write_hints(td, [
                {"br": 0x1000, "unflat": {"target": "0x1004"}},
                {"br": 0x1004, "unflat": {"candidates": ["0x1000", "0x1008"]}},
                {"br": 0x1008,
                 "rel32": {"targets": ["0x1000", "0x1004"]},
                 "table": {"handlers": [0x100C]}},
            ])
            hints = VMP.load_br_hints(path)
        self.assertEqual(hints["single"], {0x1000: 0x1004})
        self.assertEqual(hints["multi"][0x1004], [0x1000, 0x1008])
        self.assertEqual(hints["multi"][0x1008], [0x1000, 0x1004, 0x100C])
        self.assertNotIn(0x1004, hints["single"])
        self.assertNotIn(0x1008, hints["single"])

    def test_conflicting_exact_targets_are_not_patchable(self):
        with tempfile.TemporaryDirectory() as td:
            path = self.write_hints(td, [
                {"br": 0x1000, "unflat": {"target": "0x1004"}},
                {"br": 0x1000, "unflat": {"target": "0x1008"}},
            ])
            hints = VMP.load_br_hints(path)
        self.assertEqual(hints["single"], {})
        self.assertEqual(hints["multi"], {})
        self.assertEqual(hints["conflicts"][0]["br"], 0x1000)

    def test_unaligned_external_target_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = self.write_hints(td, [
                {"br": 0x1000, "unflat": {"target": "0x1003"}},
            ])
            with self.assertRaises(ValueError):
                VMP.load_br_hints(path)

    def test_auto_patch_imports_only_exact_targets(self):
        with tempfile.TemporaryDirectory() as td:
            path = self.write_hints(td, [
                {"br": 0x1004, "unflat": {"target": "0x1008"}},
                {"br": 0x1008, "rel32": {"targets": ["0x1000", "0x1004"]}},
            ])
            self.assertEqual(AUTO.load_vmp_targets(path), {0x1004: 0x1008})


class JumpHintCfgTests(unittest.TestCase):
    class FakeElf(object):
        words = {0x1000: 0xD61F0000, 0x1004: 0xD503201F, 0x1008: 0xD503201F}

        def u32(self, addr):
            return self.words.get(addr)

        def in_exec(self, addr):
            return addr in self.words

    def test_slice_rebuilder_consumes_multi_targets(self):
        rb = SLICE.Rebuilder.__new__(SLICE.Rebuilder)
        rb.elf = self.FakeElf()
        rb.br_targets = {0x1000: [0x1004, 0x1008]}
        ins = SLICE.FastInsn("BR", "end", None, 0xD61F0000)
        self.assertEqual(rb._successors([(0x1000, "BR X0", ins)]),
                         [(0x1004, "br"), (0x1008, "br")])

    def test_unsplit_rebuilder_consumes_multi_targets(self):
        rb = UNSPLIT.WordRebuilder(self.FakeElf())
        rb.br_targets = {0x1000: [0x1004, 0x1008]}
        self.assertEqual(rb.successors(rb.block(0x1000)),
                         [(0x1004, "br"), (0x1008, "br")])


class OllvmPatchAndScanTests(unittest.TestCase):
    def test_exact_target_patch_and_non_br_guard(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "in.so"
            out = Path(td) / "out.so"
            # NOP; BR X0; NOP。目标是 BR+4, 应改成 NOP。
            src.write_bytes(make_elf([0xD503201F, 0xD61F0000, 0xD503201F]))
            AUTO.patch_so_file(str(src), str(out), {0x1004: {0x1008}})
            words = struct.unpack_from("<III", out.read_bytes(), 0x100)
            self.assertEqual(words[1], 0xD503201F)

            # 原位置不是 BR 时绝不能写入。
            src.write_bytes(make_elf([0xD503201F] * 3))
            AUTO.patch_so_file(str(src), str(out), {0x1004: {0x1000}})
            self.assertEqual(out.read_bytes(), src.read_bytes())

    def test_scan_includes_br_braa_brab(self):
        data = make_elf([0xD61F0000, 0xD71F0800, 0xD71F0C00])
        found = BATCH.scan_all_br(data, BATCH.parse_pt_load(data))
        self.assertEqual([item[0] for item in found], [0x1000, 0x1004, 0x1008])

    def test_worker_exception_is_returned_not_swallowed(self):
        BATCH._CTX.update({
            "container": object(), "mdis": object(), "ira": object(),
            "relocs": {}, "bss_range": {},
        })
        resolved, errors = BATCH.worker_run_chunk(([0x1000], 1, 1))
        self.assertEqual(resolved, {})
        self.assertIn(0x1000, errors)
        self.assertIn("测试注入", errors[0x1000])

    def test_empty_round_has_structured_stats(self):
        stats = BATCH.run_parallel_round(
            "unused.so", {}, {}, 1, [], 1, 1, 1,
            "测试", {}, 0.0)
        self.assertEqual(stats, {"errors": {}, "timeouts": []})

    def test_idle_timeout_retries_only_pending_addresses_as_singletons(self):
        submitted = []

        class FakeFuture(object):
            def __init__(self, task):
                self.task = task

        class FakeExecutor(object):
            def __init__(self, *args, **kwargs):
                pass

            def submit(self, _fn, task):
                submitted.append(task[0])
                return FakeFuture(task)

        original_executor = BATCH.ProcessPoolExecutor
        original_wait = BATCH.wait
        original_kill = BATCH.force_kill_pool
        try:
            BATCH.ProcessPoolExecutor = FakeExecutor
            BATCH.wait = lambda pending, **kwargs: (set(), pending)
            BATCH.force_kill_pool = lambda executor: None
            stats = BATCH.run_parallel_round(
                "unused.so", {}, {}, 1, [0x1000, 0x1004], 1, 1, 2,
                "测试", {}, 0.0, idle_timeout=1)
        finally:
            BATCH.ProcessPoolExecutor = original_executor
            BATCH.wait = original_wait
            BATCH.force_kill_pool = original_kill

        self.assertEqual(submitted[0], [0x1000, 0x1004])
        self.assertEqual(sorted(tuple(x) for x in submitted[1:]),
                         [(0x1000,), (0x1004,)])
        self.assertEqual(set(stats["timeouts"]), {0x1000, 0x1004})
        self.assertEqual(stats["errors"], {})


@unittest.skipUnless(os.environ.get("DEOBF_SAMPLE_ROOT"),
                     "设置 DEOBF_SAMPLE_ROOT 后运行真实样本黄金基线")
class GoldenSampleTests(unittest.TestCase):
    def sample(self, *parts):
        path = Path(os.environ["DEOBF_SAMPLE_ROOT"]).joinpath(*parts)
        if not path.exists():
            self.skipTest("样本不存在: %s" % path)
        return str(path)

    def test_metasec_4150_table_baseline(self):
        sc = VMP.VmpScanner(VMP.ElfLite(self.sample(
            "抖音", "41.5.0", "libmetasec_ml.so")))
        sc.collect()
        pc, start = sc.resolve_at(0x15A3E8)
        cand = sc.evaluate(pc, start)
        table, mask, size, _how, delta = sc.find_table(cand["block"], cand["br"])
        self.assertEqual((table, mask, size, delta), (0x3030F0, 0x3F, 8, 0))
        count = VMP._table_count(sc, table, mask, 0, size, delta)
        vals = sc.read_table(table, count, 0, size, delta)
        state, ok = VMP._table_check(sc, vals)
        self.assertEqual(state, "ok")
        self.assertEqual(count, 64)
        self.assertEqual(len(set(ok)), 48)

    def test_sgmain_relative_table_baseline(self):
        sc = VMP.VmpScanner(VMP.ElfLite(self.sample(
            "淘宝", "10.69.10", "libsgmainso-6.8.261102.so")))
        sc.collect()
        pc, start = sc.resolve_at(0xA9318)
        cand = sc.evaluate(pc, start)
        info = sc.find_rel32_table(cand["block"], cand["br"])
        self.assertIsNotNone(info)
        self.assertEqual(info["base"], 0x294DC)
        _count, targets = sc.rel32_targets(info)
        valid = sorted(set(t for t in targets
                           if t % 4 == 0 and sc._in_exec(t)))
        self.assertEqual(len(valid), 69)

    def test_sgmain_at_detail_json_feeds_partial_ir(self):
        sample = self.sample("淘宝", "10.69.10", "libsgmainso-6.8.261102.so")
        with tempfile.TemporaryDirectory() as td:
            static_path = Path(td) / "vmp.json"
            ir_path = Path(td) / "ir.json"
            command = [
                sys.executable, str(SLICE_DIR / "vmp_detect.py"),
                "--so", sample, "--at", "0xA9318", "--detail",
                "--json", str(static_path),
            ]
            proc = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  text=True, encoding="utf-8", errors="replace", timeout=180)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            static = json.loads(static_path.read_text(encoding="utf-8"))
            self.assertEqual(len(static["candidates"]), 1)
            candidate = static["candidates"][0]
            self.assertEqual(candidate["kind"], "相对偏移跳表派发")
            self.assertEqual(candidate["rel32"]["base"], 0x294DC)
            self.assertEqual(len(set(candidate["rel32"]["targets"])), 69)

            proc = subprocess.run([
                sys.executable, str(ROOT / "动态分析" / "vmp_ir.py"),
                "--so", sample, "--vmp-json", str(static_path),
                "--output", str(ir_path),
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
               encoding="utf-8", errors="replace", timeout=180)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            ir = json.loads(ir_path.read_text(encoding="utf-8"))
            self.assertEqual(len(ir["handlers"]), 69)
            self.assertTrue(all(h["evidence_level"] == "static_only"
                                for h in ir["handlers"]))
            self.assertEqual(ir["trace_summary"]["events"], 0)

    def test_sgmain_constant_target_reaches_ollvm_importer(self):
        sc = VMP.VmpScanner(VMP.ElfLite(self.sample(
            "淘宝", "10.69.10", "libsgmainso-6.8.261102.so")))
        sc.collect()
        pc, start = sc.resolve_at(0x94508)  # 0x94508 是块起点, 不是 BR 本身
        cand = sc.evaluate(pc, start)
        unflat = sc.flat_resolve(cand["block"], cand["br"])
        self.assertEqual(unflat["target"], 0x94540)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "vmp.json"
            path.write_text(json.dumps([
                {"br": pc, "unflat": unflat}
            ]), encoding="utf-8")
            self.assertEqual(AUTO.load_vmp_targets(str(path)),
                             {pc: 0x94540})


if __name__ == "__main__":
    unittest.main(verbosity=2)
