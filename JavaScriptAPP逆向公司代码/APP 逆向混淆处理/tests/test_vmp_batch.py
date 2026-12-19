# -*- coding: utf-8 -*-
"""VMP 批量调度、缓存与结构化结果的纯标准库测试。"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import struct
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "deobf_vmp_batch_tests", str(ROOT / "函数切片" / "vmp_detect.py"))
VMP = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VMP
SPEC.loader.exec_module(VMP)


REQUIRED_FIELDS = {"path", "tag", "note", "status", "error", "elapsed", "sha256"}
NO_RESULT = object()


class FakeClock(object):
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class FakePipeState(object):
    def __init__(self):
        self.record = NO_RESULT


class FakeConnection(object):
    def __init__(self, state):
        self.state = state

    def poll(self, _timeout=0):
        return self.state.record is not NO_RESULT

    def recv(self):
        if self.state.record is NO_RESULT:
            raise EOFError("no result")
        return self.state.record

    def close(self):
        pass


class FakeProcess(object):
    def __init__(self, context, path, sha256, send):
        self.context = context
        self.path = path
        self.sha256 = sha256
        self.state = send.state
        self.alive = False
        self.joined = False
        self.terminated = False
        self.exitcode = None

    def start(self):
        self.alive = True
        self.context.running += 1
        self.context.max_running = max(self.context.max_running,
                                       self.context.running)
        self.context.events.append(("start", self.path))
        if os.path.basename(self.path) != "hang.so":
            record = VMP._batch_record(self.path, self.sha256)
            record.update({"tag": "无候选", "note": "done", "status": "ok"})
            self.state.record = record

    def is_alive(self):
        return self.alive

    def join(self):
        self.context.events.append(("join", self.path))
        if not self.joined:
            self.context.running -= 1
            self.joined = True
        self.alive = False
        self.exitcode = -1 if self.terminated else 0

    def terminate(self):
        self.terminated = True
        self.alive = False
        self.context.events.append(("terminate", self.path))


class FakeContext(object):
    def __init__(self):
        self.events = []
        self.running = 0
        self.max_running = 0
        self.processes = []

    def Pipe(self, _duplex):
        state = FakePipeState()
        return FakeConnection(state), FakeConnection(state)

    def Process(self, target, args):
        del target
        path, _min_score, _min_indeg, _sub, sha256, send = args
        proc = FakeProcess(self, path, sha256, send)
        self.processes.append(proc)
        return proc


def make_tasks(names):
    return [{"index": i, "path": name, "sha256": "%064x" % (i + 1),
             "cache_key": None}
            for i, name in enumerate(names)]


class BatchProcessSchedulingTests(unittest.TestCase):
    def test_scheduler_is_bounded_and_collects_every_result(self):
        ctx = FakeContext()
        clock = FakeClock()
        completed = []
        tasks = make_tasks(["a.so", "b.so", "c.so", "d.so", "e.so"])
        VMP._run_batch_processes(
            tasks, 4, 2, 0, jobs=2, timeout=None,
            on_result=lambda task, record: completed.append((task, record)),
            context=ctx, clock=clock, sleeper=clock.sleep)

        self.assertEqual(len(completed), len(tasks))
        self.assertEqual(ctx.max_running, 2)
        self.assertEqual(ctx.running, 0)
        self.assertTrue(all(record["status"] == "ok"
                            for _task, record in completed))
        first_join = next(i for i, event in enumerate(ctx.events)
                          if event[0] == "join")
        self.assertEqual([event[0] for event in ctx.events[:first_join]],
                         ["start", "start"])

    def test_timeout_terminates_only_its_own_process(self):
        ctx = FakeContext()
        clock = FakeClock()
        completed = {}
        tasks = make_tasks(["good.so", "hang.so"])
        VMP._run_batch_processes(
            tasks, 4, 2, 0, jobs=2, timeout=0.05,
            on_result=lambda task, record: completed.update({task["path"]: record}),
            context=ctx, clock=clock, sleeper=clock.sleep)

        self.assertEqual(completed["good.so"]["status"], "ok")
        self.assertEqual(completed["hang.so"]["status"], "timeout")
        self.assertEqual(completed["hang.so"]["tag"], "超时")
        self.assertEqual(completed["hang.so"]["error"]["type"], "TimeoutError")
        self.assertTrue(REQUIRED_FIELDS.issubset(completed["hang.so"]))
        by_path = {proc.path: proc for proc in ctx.processes}
        self.assertFalse(by_path["good.so"].terminated)
        self.assertTrue(by_path["hang.so"].terminated)
        self.assertEqual(ctx.running, 0)


class BatchCacheTests(unittest.TestCase):
    def test_cache_key_covers_content_parameters_and_analysis_version(self):
        key = VMP._batch_cache_key("a" * 64, 4, 2, 0)
        variants = [
            VMP._batch_cache_key("b" * 64, 4, 2, 0),
            VMP._batch_cache_key("a" * 64, 5, 2, 0),
            VMP._batch_cache_key("a" * 64, 4, 3, 0),
            VMP._batch_cache_key("a" * 64, 4, 2, 1),
        ]
        with mock.patch.object(VMP, "_BATCH_ANALYSIS_VERSION",
                               VMP._BATCH_ANALYSIS_VERSION + 1):
            variants.append(VMP._batch_cache_key("a" * 64, 4, 2, 0))
        self.assertTrue(all(key != variant for variant in variants))
        self.assertIn("analysis_version", json.loads(key))

    def test_resume_reuses_matching_success_and_rehashes_changed_content(self):
        with tempfile.TemporaryDirectory() as td:
            sample = Path(td) / "a.so"
            cache = Path(td) / "cache.json"
            sample.write_bytes(b"first")
            with mock.patch.object(VMP, "_batch_verdict",
                                   return_value=("无候选", "first")) as verdict:
                with contextlib.redirect_stdout(io.StringIO()):
                    first = VMP._batch(td, cache=str(cache))
            self.assertEqual(verdict.call_count, 1)
            self.assertFalse(first["results"][0]["cached"])
            self.assertTrue(cache.is_file())

            with mock.patch.object(VMP, "_batch_verdict") as verdict:
                with contextlib.redirect_stdout(io.StringIO()):
                    resumed = VMP._batch(td, cache=str(cache), resume=True)
            verdict.assert_not_called()
            self.assertTrue(resumed["results"][0]["cached"])
            self.assertEqual(resumed["summary"]["cached"], 1)

            sample.write_bytes(b"second")
            with mock.patch.object(VMP, "_batch_verdict",
                                   return_value=("无候选", "second")) as verdict:
                with contextlib.redirect_stdout(io.StringIO()):
                    changed = VMP._batch(td, cache=str(cache), resume=True)
            self.assertEqual(verdict.call_count, 1)
            self.assertFalse(changed["results"][0]["cached"])
            self.assertNotEqual(first["results"][0]["sha256"],
                                changed["results"][0]["sha256"])
            self.assertEqual(list(Path(td).glob(".cache.json.*.tmp")), [])

    def test_resume_requires_cache(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                VMP._batch(td, resume=True)

    def test_atomic_write_failure_preserves_old_cache_and_removes_temp(self):
        with tempfile.TemporaryDirectory() as td:
            cache = Path(td) / "cache.json"
            cache.write_text('{"old": true}', encoding="utf-8")
            with mock.patch.object(VMP.os, "replace",
                                   side_effect=OSError("replace failed")):
                with self.assertRaises(OSError):
                    VMP._atomic_write_json(str(cache), {"new": True})
            self.assertEqual(json.loads(cache.read_text(encoding="utf-8")),
                             {"old": True})
            self.assertEqual(list(Path(td).glob(".cache.json.*.tmp")), [])


class BatchRecordTests(unittest.TestCase):
    def test_exception_preserves_type_and_full_message(self):
        message = "invalid ELF " + "x" * 100
        with mock.patch.object(VMP, "_batch_verdict",
                               side_effect=ValueError(message)):
            record = VMP._batch_analyze("virtual.so", 4, 2, 0, "abc")
        self.assertTrue(REQUIRED_FIELDS.issubset(record))
        self.assertEqual(record["status"], "error")
        self.assertEqual(record["tag"], "出错")
        self.assertEqual(record["error"],
                         {"type": "ValueError", "message": message})
        self.assertLessEqual(len(record["note"]), 60)
        self.assertGreaterEqual(record["elapsed"], 0.0)

    def test_batch_json_contains_ordered_records_and_error_summary(self):
        with tempfile.TemporaryDirectory() as td:
            Path(td, "a.so").write_bytes(b"a")
            Path(td, "b.so").write_bytes(b"b")
            report_path = Path(td, "report.json")
            with mock.patch.object(VMP, "_batch_verdict",
                                   side_effect=[("无候选", "none"),
                                                RuntimeError("broken")]):
                with contextlib.redirect_stdout(io.StringIO()):
                    returned = VMP._batch(td, json_path=str(report_path))
            saved = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(saved, returned)
            self.assertEqual([Path(r["path"]).name for r in saved["results"]],
                             ["a.so", "b.so"])
            self.assertTrue(all(REQUIRED_FIELDS.issubset(r)
                                for r in saved["results"]))
            self.assertEqual(saved["summary"]["errors"], 1)
            self.assertEqual(saved["summary"]["timeouts"], 0)
            self.assertEqual(saved["summary"]["tags"]["出错"], 1)
            self.assertEqual(saved["schema"], "deobf.vmp.batch/1")
            self.assertEqual(saved["schema_version"], 1)
            self.assertEqual(saved["sample_set"]["count"], 2)
            self.assertEqual(saved["parameters"]["min_score"], 4)
            self.assertEqual(saved["evidence"]["dynamic_execution"], "not_performed")

    def test_single_json_is_versioned_even_without_candidates(self):
        data = bytearray(0x104)
        data[:16] = b"\x7fELF\x02\x01\x01" + b"\0" * 9
        struct.pack_into("<Q", data, 0x20, 0x40)
        struct.pack_into("<HH", data, 0x36, 56, 1)
        struct.pack_into("<IIQQQQQQ", data, 0x40,
                         1, 5, 0x100, 0x1000, 0x1000, 4, 4, 0x1000)
        struct.pack_into("<I", data, 0x100, 0xD503201F)
        with tempfile.TemporaryDirectory() as td:
            sample = Path(td, "empty.so")
            output = Path(td, "single.json")
            sample.write_bytes(data)
            argv = ["vmp_detect.py", "--so", str(sample), "--json", str(output)]
            with mock.patch.object(sys, "argv", argv):
                with contextlib.redirect_stdout(io.StringIO()):
                    VMP.main()
            doc = json.loads(output.read_text(encoding="utf-8"))
            hints = VMP.load_br_hints(str(output))
        self.assertEqual(doc["schema"], "deobf.vmp.static/1")
        self.assertEqual(doc["schema_version"], 1)
        self.assertEqual(doc["sample"]["sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual(doc["parameters"]["min_score"], 4)
        self.assertEqual(doc["evidence"]["dynamic_execution"], "not_performed")
        self.assertEqual(doc["candidates"], [])
        self.assertEqual(hints["candidates"], 0)

    def test_hint_loader_rejects_unknown_schema_version(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td, "future.json")
            path.write_text(json.dumps({"schema_version": 999, "candidates": []}),
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "schema_version"):
                VMP.load_br_hints(str(path))

    def test_hint_loader_accepts_legacy_array_and_candidates_dict(self):
        candidate = [{"br": 0x1000, "unflat": {"target": 0x1004}}]
        with tempfile.TemporaryDirectory() as td:
            for index, doc in enumerate((candidate, {"candidates": candidate})):
                path = Path(td, "hints-%d.json" % index)
                path.write_text(json.dumps(doc), encoding="utf-8")
                hints = VMP.load_br_hints(str(path))
                self.assertEqual(hints["single"], {0x1000: 0x1004})


if __name__ == "__main__":
    unittest.main()
