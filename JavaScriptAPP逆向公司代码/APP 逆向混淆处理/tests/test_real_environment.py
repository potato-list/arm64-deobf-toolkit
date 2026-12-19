# -*- coding: utf-8 -*-
"""真实 miasm 与私有样本集回归；默认 CI 不依赖这些外部资源。"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SLICE_DIR = ROOT / "函数切片"
ENGINE_DIR = ROOT / "对抗OLLVM混淆"
SAMPLE_ROOT = os.environ.get("DEOBF_SAMPLE_ROOT")
HAS_MIASM = (importlib.util.find_spec("miasm") is not None and
             importlib.util.find_spec("pyparsing") is not None)


def sample_path(*parts):
    path = Path(SAMPLE_ROOT).joinpath(*parts)
    if not path.is_file():
        raise unittest.SkipTest("真实样本不存在: %s" % path)
    return path


@unittest.skipUnless(SAMPLE_ROOT and HAS_MIASM,
                     "需要 DEOBF_SAMPLE_ROOT 及真实 miasm/pyparsing 环境")
class RealMiasmTests(unittest.TestCase):
    def test_sgmain_symbolic_execution_baseline(self):
        # 子进程隔离标准库测试注入的 funcEngine/miasm stub。
        code = r"""
import sys
sys.path.insert(0, sys.argv[1])
import slice_rebuild
resolved = slice_rebuild.resolve_br_by_engine(sys.argv[2], [0x94508], sys.argv[3])
assert len(resolved) == 9, resolved
assert resolved.get(0x9453C) == {0x94540}, resolved
print('REAL_MIASM_BASELINE_OK: 9 BR, 0x9453C -> 0x94540')
"""
        sample = sample_path("淘宝", "10.69.10", "libsgmainso-6.8.261102.so")
        proc = subprocess.run(
            [sys.executable, "-c", code, str(SLICE_DIR), str(sample), str(ENGINE_DIR)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            encoding="utf-8", errors="replace", timeout=180)
        output = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, output)
        self.assertIn("REAL_MIASM_BASELINE_OK", proc.stdout)


@unittest.skipUnless(SAMPLE_ROOT and os.environ.get("DEOBF_FULL_CORPUS") == "1",
                     "设置 DEOBF_SAMPLE_ROOT 与 DEOBF_FULL_CORPUS=1 后运行 35 样本基线")
class FullCorpusTests(unittest.TestCase):
    def test_35_sample_parallel_baseline_and_resume(self):
        report_path = None
        with tempfile.TemporaryDirectory() as td:
            cache = Path(td, "cache.json")
            report_path = Path(td, "report.json")
            command = [
                sys.executable, str(SLICE_DIR / "vmp_detect.py"),
                "--batch", SAMPLE_ROOT, "--jobs", "4", "--timeout", "180",
                "--cache", str(cache), "--json", str(report_path),
            ]
            first = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   text=True, encoding="utf-8", errors="replace", timeout=900)
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["schema"], "deobf.vmp.batch/1")
            self.assertEqual(report["summary"]["total"], 35, report["summary"])
            self.assertEqual(report["summary"]["tags"], {"表成立": 19, "非VMP": 16})
            self.assertEqual(report["summary"]["errors"], 0)
            self.assertEqual(report["summary"]["timeouts"], 0)
            self.assertEqual(report["summary"]["restored"], 19)

            resumed = subprocess.run(command + ["--resume"], stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, encoding="utf-8",
                                     errors="replace", timeout=120)
            self.assertEqual(resumed.returncode, 0, resumed.stdout + resumed.stderr)
            cached = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(cached["summary"]["cached"], 35)
            self.assertEqual(cached["summary"]["tags"], report["summary"]["tags"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
