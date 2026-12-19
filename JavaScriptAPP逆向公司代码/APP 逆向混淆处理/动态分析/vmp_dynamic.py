# -*- coding: utf-8 -*-
"""用 Frida 记录 VMP handler/BR 轨迹；所有静态关联键均为 ELF 文件偏移。"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import threading


SCHEMA_VERSION = 1
DEFAULT_REGISTERS = ["x%d" % i for i in range(9)] + ["sp", "lr"]


def parse_int(value):
    try:
        return int(value, 0)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError("需要整数或 0x 十六进制地址: %r" % value)


def _load_vmp_detect():
    path = Path(__file__).resolve().parents[1] / "函数切片" / "vmp_detect.py"
    spec = importlib.util.spec_from_file_location("deobf_vmp_detect", str(path))
    if spec is None or spec.loader is None:
        raise ImportError("无法加载 %s" % path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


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


def load_vmp_hooks(vmp_path, so_path):
    """把 candidates 中的 VA 转成文件偏移；不采纳 unflat 推测候选。"""
    with open(vmp_path, "r", encoding="utf-8") as f:
        doc = json.load(f)
    if isinstance(doc, dict) and "schema_version" in doc and doc["schema_version"] != SCHEMA_VERSION:
        raise ValueError("不支持的 VMP JSON schema_version: %r" % doc["schema_version"])
    candidates = doc.get("candidates") if isinstance(doc, dict) else doc
    if candidates is None and isinstance(doc, dict) and "br" in doc:
        candidates = [doc]
    if not isinstance(candidates, list):
        raise ValueError("VMP JSON 必须是 candidates 数组或含 candidates 的对象")
    elf = _load_vmp_detect().ElfLite(str(so_path))
    handlers, brs = set(), set()

    def add(target, value, field):
        va = _address(value, field)
        offset = elf.v2o(va)
        if offset is None:
            raise ValueError("%s=0x%X 不在任何 PT_LOAD 文件区间内" % (field, va))
        target.add(offset)

    for index, candidate in enumerate(candidates):
        if not isinstance(candidate, dict):
            continue
        if "br" in candidate:
            add(brs, candidate["br"], "candidates[%d].br" % index)
        table = candidate.get("table") or {}
        for value in table.get("handlers") or []:
            add(handlers, value, "candidates[%d].table.handlers" % index)
        rel32 = candidate.get("rel32") or {}
        for value in rel32.get("targets") or []:
            add(handlers, value, "candidates[%d].rel32.targets" % index)
    return {"handlers": sorted(handlers), "brs": sorted(brs)}


def normalize_registers(values):
    names = values or DEFAULT_REGISTERS
    out = []
    for value in names:
        for name in value.split(","):
            name = name.strip().lower()
            if name not in (["x%d" % i for i in range(31)] + ["sp", "lr"]):
                raise ValueError("不支持的 ARM64 寄存器: %s" % name)
            if name not in out:
                out.append(name)
    if not out:
        raise ValueError("至少选择一个寄存器")
    return out


def frida_source(module, handlers, brs, registers, max_events):
    config = {
        "module": module,
        "handlers": handlers,
        "brs": brs,
        "registers": registers,
        "maxEvents": max_events,
        "schemaVersion": SCHEMA_VERSION,
    }
    # 文件偏移只用于定位 hook；BR target 保留运行时地址，由离线 ELF 映射复核。
    return r"""
'use strict';
const cfg = %s;
const mod = Process.getModuleByName(cfg.module);
const base = mod.base;
const end = base.add(mod.size);
let sent = 0;
function hex(v) { return v.toString(); }
function record(kind, offset, ctx) {
  if (sent >= cfg.maxEvents) return;
  const regs = {};
  cfg.registers.forEach(function (name) { regs[name] = hex(ctx[name]); });
  const event = {
    schema_version: cfg.schemaVersion,
    event: kind,
    module: cfg.module,
    module_base: hex(base),
    file_offset: '0x' + offset.toString(16),
    runtime_address: hex(ctx.pc),
    thread_id: this.threadId,
    registers: regs
  };
  if (kind === 'br') {
    const insn = ctx.pc.readU32();
    const rn = (insn >>> 5) & 31;
    const target = ctx['x' + rn];
    event.br_register = 'x' + rn;
    event.target = hex(target);
    if (target.compare(base) >= 0 && target.compare(end) < 0)
      event.target_module_offset = hex(target.sub(base));
  }
  sent += 1;
  send(event);
}
function install(kind, offsets) {
  offsets.forEach(function (offset) {
    Interceptor.attach(base.add(offset), {
      onEnter: function (args) { record.call(this, kind, offset, this.context); }
    });
  });
}
install('handler', cfg.handlers);
install('br', cfg.brs);
send({type: 'vmp_trace_ready', module: cfg.module,
      module_base: hex(base), hooks: cfg.handlers.length + cfg.brs.length});
""" % json.dumps(config, ensure_ascii=False)


def build_parser():
    parser = argparse.ArgumentParser(description="Frida ARM64 VMP handler/BR NDJSON 动态轨迹")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--pid", type=int, help="目标设备上的 PID")
    target.add_argument("--process", help="目标进程名")
    parser.add_argument("--device", help="Frida 设备 ID；缺省使用 USB 设备")
    parser.add_argument("--module", required=True, help="已加载模块名，例如 libtarget.so")
    parser.add_argument("--handler", action="append", type=parse_int, default=[],
                        help="handler 文件偏移，可重复")
    parser.add_argument("--br", action="append", type=parse_int, default=[],
                        help="BR 文件偏移，可重复")
    parser.add_argument("--vmp-json", help="vmp_detect JSON，提取 handlers/targets/br")
    parser.add_argument("--so", help="--vmp-json 对应的本地 SO（用于 VA 转文件偏移）")
    parser.add_argument("--reg", action="append", help="所选寄存器，可重复或逗号分隔")
    parser.add_argument("--max-events", type=int, default=10000, help="事件上限，默认 10000")
    parser.add_argument("--output", default="vmp_trace.ndjson", help="NDJSON 输出，- 表示 stdout")
    parser.add_argument("--connect-timeout", type=int, default=5, help="设备连接秒数，默认 5")
    return parser


def run(args):
    if args.max_events <= 0:
        raise ValueError("--max-events 必须大于 0")
    handlers, brs = list(args.handler), list(args.br)
    if args.vmp_json:
        if not args.so:
            raise ValueError("使用 --vmp-json 时必须同时提供 --so 以转换文件偏移")
        extracted = load_vmp_hooks(args.vmp_json, args.so)
        handlers.extend(extracted["handlers"])
        brs.extend(extracted["brs"])
    handlers, brs = sorted(set(handlers)), sorted(set(brs))
    if not handlers and not brs:
        raise ValueError("没有 hook：请提供 --handler/--br 或 --vmp-json")
    registers = normalize_registers(args.reg)
    try:
        import frida
    except ImportError:
        raise RuntimeError("未安装 frida；请在具有 frida 的 Python 环境运行动态采集")
    try:
        if args.device:
            device = frida.get_device(args.device, timeout=args.connect_timeout)
        else:
            device = frida.get_usb_device(timeout=args.connect_timeout)
    except Exception as exc:
        raise RuntimeError("无法连接 Frida 设备（当前未执行动态验证）: %s" % exc)
    target = args.pid if args.pid is not None else args.process
    try:
        session = device.attach(target)
    except Exception as exc:
        raise RuntimeError("无法附加 PID/进程 %r（当前未执行动态验证）: %s" % (target, exc))

    output = sys.stdout if args.output == "-" else open(args.output, "w", encoding="utf-8")
    done = threading.Event()
    count = [0]
    failures = []

    def on_message(message, _data):
        if message.get("type") == "error":
            failures.append(message.get("description") or str(message))
            done.set()
            return
        if message.get("type") != "send":
            return
        payload = message.get("payload") or {}
        if payload.get("type") == "vmp_trace_ready":
            print("已安装 %s 个 hook，模块基址 %s" %
                  (payload.get("hooks"), payload.get("module_base")), file=sys.stderr)
            return
        if payload.get("schema_version") != SCHEMA_VERSION or count[0] >= args.max_events:
            return
        output.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
        output.flush()
        count[0] += 1
        if count[0] >= args.max_events:
            done.set()

    try:
        script = session.create_script(frida_source(
            args.module, handlers, brs, registers, args.max_events))
        script.on("message", on_message)
        script.load()
        while not done.wait(0.5):
            pass
        if failures:
            raise RuntimeError("Frida 脚本错误: %s" % failures[0])
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        raise RuntimeError("动态采集失败: %s" % exc)
    finally:
        try:
            session.detach()
        except Exception:
            pass
        if output is not sys.stdout:
            output.close()
    print("已写入 %d 条事件；轨迹只表示本次运行覆盖。" % count[0], file=sys.stderr)
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (ValueError, RuntimeError, OSError, json.JSONDecodeError) as exc:
        print("vmp_dynamic: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
