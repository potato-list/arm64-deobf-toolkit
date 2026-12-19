# -*- coding: utf-8 -*-
"""由 vmp_detect 切片和可选 NDJSON 轨迹生成保守的、版本化部分 IR。"""
import argparse
from collections import defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


SCHEMA_VERSION = 1
IR_VERSION = "vmp-partial-aarch64-1"


def _load_vmp_detect():
    path = Path(__file__).resolve().parents[1] / "函数切片" / "vmp_detect.py"
    spec = importlib.util.spec_from_file_location("deobf_vmp_detect_ir", str(path))
    if spec is None or spec.loader is None:
        raise ImportError("无法加载 %s" % path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def parse_int(value):
    try:
        return int(value, 0)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError("需要整数或 0x 十六进制地址: %r" % value)


def _address(value, field):
    if isinstance(value, bool):
        raise ValueError("%s 不是有效地址" % field)
    try:
        result = int(value, 0) if isinstance(value, str) else int(value)
    except (TypeError, ValueError):
        raise ValueError("%s 不是有效地址: %r" % (field, value))
    if result < 0:
        raise ValueError("%s 不能为负数" % field)
    return result


def _hex(value):
    return None if value is None else "0x%X" % value


def read_ndjson(path):
    events = []
    with open(path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError("NDJSON 第 %d 行不是 JSON: %s" % (line_no, exc))
            if not isinstance(event, dict) or event.get("schema_version") != SCHEMA_VERSION:
                raise ValueError("NDJSON 第 %d 行缺少受支持的 schema_version=1" % line_no)
            if event.get("event") not in ("handler", "br"):
                raise ValueError("NDJSON 第 %d 行 event 必须为 handler/br" % line_no)
            _address(event.get("file_offset"), "第 %d 行 file_offset" % line_no)
            events.append(event)
    return events


def _offset_to_vaddr(elf, offset):
    for vaddr, file_offset, file_size, _mem_size, _flags in elf.loads:
        if file_offset <= offset < file_offset + file_size:
            return vaddr + offset - file_offset
    return None


def _event_target_offset(event, elf):
    """优先使用显式文件偏移，否则把运行时模块偏移作为 VA 复核。"""
    if event.get("target_file_offset") is not None:
        return _address(event["target_file_offset"], "target_file_offset")
    module_offset = event.get("target_module_offset")
    if module_offset is None and event.get("target") is not None and event.get("module_base") is not None:
        target = _address(event["target"], "target")
        base = _address(event["module_base"], "module_base")
        if target >= base:
            module_offset = target - base
    if module_offset is None:
        return None
    return elf.v2o(_address(module_offset, "target_module_offset"))


def _operation(kind):
    if kind in ("load", "store", "alu", "cmp"):
        return kind
    if kind in ("movz", "movk"):
        return "mov"
    if kind in ("b", "bcond", "cbz", "tbz", "br"):
        return "branch"
    if kind in ("bl", "blr"):
        return "call"
    if kind == "ret":
        return "return"
    if kind == "csel":
        return "select"
    if kind == "adr":
        return "alu"
    return "unknown"


def _static_handlers(doc):
    if isinstance(doc, dict) and "schema_version" in doc and doc["schema_version"] != SCHEMA_VERSION:
        raise ValueError("不支持的 VMP JSON schema_version: %r" % doc["schema_version"])
    candidates = doc.get("candidates") if isinstance(doc, dict) else doc
    if candidates is None and isinstance(doc, dict) and "br" in doc:
        candidates = [doc]
    if not isinstance(candidates, list):
        raise ValueError("VMP JSON 必须是 candidates 数组或含 candidates 的对象")
    handlers = defaultdict(list)
    for index, candidate in enumerate(candidates):
        if not isinstance(candidate, dict):
            continue
        for field, values in (("table.handlers", (candidate.get("table") or {}).get("handlers") or []),
                              ("rel32.targets", (candidate.get("rel32") or {}).get("targets") or [])):
            for value in values:
                addr = _address(value, "candidates[%d].%s" % (index, field))
                source = {"candidate": index, "field": field}
                if source not in handlers[addr]:
                    handlers[addr].append(source)
    return handlers


def build_ir(so_path, vmp_path, trace_path=None, limit=80):
    if limit <= 0:
        raise ValueError("handler 指令上限必须大于 0")
    with open(vmp_path, "r", encoding="utf-8") as f:
        static_doc = json.load(f)
    vmp = _load_vmp_detect()
    elf = vmp.ElfLite(str(so_path))
    scanner = vmp.VmpScanner(elf)
    sources = _static_handlers(static_doc)
    events = read_ndjson(trace_path) if trace_path else []
    direct_hits = defaultdict(int)
    branch_hits = defaultdict(int)
    exact_hits = defaultdict(int)

    for event in events:
        offset = _address(event["file_offset"], "file_offset")
        exact_hits[offset] += 1
        if event["event"] == "handler":
            direct_hits[offset] += 1
            addr = _offset_to_vaddr(elf, offset)
            if addr is not None:
                sources.setdefault(addr, [])
        elif event["event"] == "br":
            target_offset = _event_target_offset(event, elf)
            if target_offset is None:
                continue
            branch_hits[target_offset] += 1
            addr = _offset_to_vaddr(elf, target_offset)
            if addr is not None:
                sources.setdefault(addr, [])

    ordered = sorted(sources)
    next_handler = {addr: ordered[i + 1] if i + 1 < len(ordered) else None
                    for i, addr in enumerate(ordered)}
    handlers_out = []
    for addr in ordered:
        file_offset = elf.v2o(addr)
        total_hits = direct_hits[file_offset] + branch_hits[file_offset]
        static_sources = sources[addr]
        if static_sources and total_hits:
            evidence = "static_and_dynamic"
        elif static_sources:
            evidence = "static_only"
        else:
            evidence = "dynamic_only"
        decoded = scanner.handler_semantics(addr, limit=limit, end=next_handler[addr])
        instructions = []
        for pc, original_text, original_kind, original_target in decoded:
            word = elf.u32(pc)
            # 再调用原始解码器，去掉“目标未跟进”等展示后缀，操作数不作二次推测。
            text, kind, target = vmp.decode_subset(word, pc)
            offset = elf.v2o(pc)
            hits = exact_hits[offset]
            insn = {
                "vaddr": _hex(pc),
                "file_offset": _hex(offset),
                "opcode": "0x%08X" % word,
                "op": _operation(kind),
                "text": text,
                "source_category": kind,
                "target_vaddr": _hex(target),
                "dynamic_hits": hits,
                "evidence_level": "static_and_dynamic" if hits else "static_decode_only",
            }
            instructions.append(insn)
        handlers_out.append({
            "vaddr": _hex(addr),
            "file_offset": _hex(file_offset),
            "static_sources": static_sources,
            "dynamic_coverage": {
                "handler_events": direct_hits[file_offset],
                "br_target_events": branch_hits[file_offset],
                "total": total_hits,
            },
            "evidence_level": evidence,
            "partial": True,
            "decode_status": "decoded" if instructions else "undecodable",
            "unknown_instructions": sum(i["op"] == "unknown" for i in instructions),
            "instructions": instructions,
        })

    with open(so_path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    return {
        "schema_version": SCHEMA_VERSION,
        "ir_version": IR_VERSION,
        "architecture": "aarch64",
        "partial": True,
        "not_original_source": True,
        "description": "保守的部分语义 IR；不是完整控制流、完整原码或可重编译源码。未知指令保持 unknown。",
        "input": {"so": str(Path(so_path).resolve()), "sha256": digest,
                  "vmp_json": str(Path(vmp_path).resolve()),
                  "trace": str(Path(trace_path).resolve()) if trace_path else None},
        "trace_summary": {"events": len(events),
                          "handler_events": sum(direct_hits.values()),
                          "br_events": sum(1 for e in events if e["event"] == "br")},
        "handlers": handlers_out,
    }


def build_parser():
    parser = argparse.ArgumentParser(description="生成保守的 VMP ARM64 部分 IR JSON")
    parser.add_argument("--so", required=True, help="本地 ARM64 ELF")
    parser.add_argument("--vmp-json", required=True, help="vmp_detect 输出")
    parser.add_argument("--trace", help="vmp_dynamic NDJSON（可选）")
    parser.add_argument("--limit", type=int, default=80, help="单 handler 指令上限，默认 80")
    parser.add_argument("--output", default="-", help="输出 JSON，- 表示 stdout")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        result = build_ir(args.so, args.vmp_json, args.trace, args.limit)
        text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output == "-":
            sys.stdout.write(text)
        else:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(text)
        return 0
    except (OSError, ValueError, ImportError, json.JSONDecodeError) as exc:
        print("vmp_ir: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
