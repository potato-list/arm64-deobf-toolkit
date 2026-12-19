import os
import io
import time
import struct
import logging
import argparse
import contextlib
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
import pyparsing

if not hasattr(pyparsing, "operatorPrecedence"):
    pyparsing.operatorPrecedence = pyparsing.infixNotation

logging.getLogger("asmblock").setLevel(logging.ERROR)

from miasm.analysis.binary import Container
from miasm.analysis.machine import Machine
from miasm.core.locationdb import LocationDB
from funcEngine import FuncExecutionEngine, load_elf_info


_CTX = {}


def init_worker(so_path: str, relocs: dict, bss_range):
    logging.getLogger("asmblock").setLevel(logging.ERROR)
    loc_db = LocationDB()
    with open(so_path, "rb") as f:
        container = Container.from_stream(f, loc_db)

    machine = Machine("aarch64l")
    mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)
    ira = machine.lifter_model_call(mdis.loc_db)

    _CTX["container"] = container
    _CTX["mdis"] = mdis
    _CTX["ira"] = ira
    _CTX["relocs"] = relocs
    _CTX["bss_range"] = bss_range


def worker_run_chunk(task):
    addrs, max_steps, max_visit = task
    container = _CTX["container"]
    mdis = _CTX["mdis"]
    ira = _CTX["ira"]
    relocs = _CTX["relocs"]
    bss_range = _CTX["bss_range"]

    chunk_resolved = {}
    chunk_errors = {}
    sink = io.StringIO()

    with contextlib.redirect_stdout(sink):
        for start_addr in addrs:
            try:
                sb = FuncExecutionEngine(
                    ira,
                    container=container,
                    so_path=None,
                    bss_zero=True,
                    follow_calls=False,
                )
                sb.relocs = relocs
                sb.bss_range = bss_range
                resolved = sb.run_at_into_func(
                    mdis,
                    ira,
                    start_addr,
                    step=False,
                    max_steps=max_steps,
                    max_visit_per_block=max_visit,
                )
                for br_addr, targets in resolved.items():
                    chunk_resolved.setdefault(br_addr, set()).update(targets)
            except Exception as e:
                # 异常不是"静态不可解": 带回到主进程单独统计, 避免静默少解
                chunk_errors[start_addr] = "%s: %s" % (type(e).__name__, e)

    return chunk_resolved, chunk_errors


def is_br_insn(insn: int) -> bool:
    """BR / BRAA / BRAB —— 只有这些指令才允许被改写成 B 或 NOP"""
    return (insn & 0xFFFFFC1F) == 0xD61F0000 or (insn & 0xFFFFFC00) in (0xD71F0800, 0xD71F0C00)


def encode_arm64_b(src_addr: int, dst_addr: int) -> bytes:
    offset = dst_addr - src_addr
    if offset % 4 != 0:
        raise ValueError(f"偏移未4字节对齐: 0x{src_addr:x} -> 0x{dst_addr:x}")
    if not (-0x8000000 <= offset < 0x8000000):
        raise ValueError(f"距离超出 ±128MB: 0x{src_addr:x} -> 0x{dst_addr:x}")
    imm26 = (offset >> 2) & 0x03FFFFFF
    return struct.pack("<I", 0x14000000 | imm26)


def encode_arm64_nop() -> bytes:
    return struct.pack("<I", 0xD503201F)


def parse_pt_load(data: bytes):
    if data[:4] != b"\x7fELF" or data[4] != 2:
        raise ValueError("不是有效的 ELF64 文件")
    e_phoff = struct.unpack_from("<Q", data, 32)[0]
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 54)
    segs = []
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        p_type, p_flags, p_offset, p_vaddr, _, p_filesz, _, _ = struct.unpack_from("<IIQQQQQQ", data, off)
        if p_type == 1:
            segs.append((p_vaddr, p_offset, p_filesz, p_flags))
    return segs


def vaddr_to_file_offset(vaddr: int, load_segs):
    for seg_vaddr, seg_off, seg_filesz, _ in load_segs:
        if seg_vaddr <= vaddr < seg_vaddr + seg_filesz:
            return seg_off + (vaddr - seg_vaddr)
    return None


def is_block_boundary(insn: int) -> bool:
    if insn == 0:
        return True
    if (insn & 0xFFFFFC1F) == 0xD65F0000:  # RET
        return True
    if is_br_insn(insn):  # BR / BRAA / BRAB
        return True
    if (insn & 0xFC000000) == 0x14000000:  # B
        return True
    if (insn & 0xFF000010) == 0x54000000:  # B.cond
        return True
    if (insn & 0x7E000000) == 0x34000000:  # CBZ / CBNZ
        return True
    if (insn & 0x7E000000) == 0x36000000:  # TBZ / TBNZ
        return True
    return False


def scan_all_br(data: bytes, load_segs):
    results = []
    for seg_vaddr, seg_off, seg_filesz, p_flags in load_segs:
        if not (p_flags & 1):
            continue
        seg_end_off = seg_off + seg_filesz
        for off in range(seg_off, seg_end_off, 4):
            insn = struct.unpack_from("<I", data, off)[0]
            if not is_br_insn(insn):
                continue

            rn = (insn >> 5) & 0x1F
            vaddr = seg_vaddr + (off - seg_off)

            if rn == 17 and off >= seg_off + 12:
                prev3 = struct.unpack_from("<I", data, off - 12)[0]
                if (prev3 & 0x9F00001F) == 0x90000010:
                    continue

            blk_start_off = off
            min_blk_off = max(seg_off, off - 0x80)
            for back_off in range(off - 4, min_blk_off - 4, -4):
                if is_block_boundary(struct.unpack_from("<I", data, back_off)[0]):
                    break
                blk_start_off = back_off
            blk_start_vaddr = seg_vaddr + (blk_start_off - seg_off)

            func_start_vaddr = None
            min_func_off = max(seg_off, off - 0x1000)
            for back_off in range(off - 4, min_func_off - 4, -4):
                b_insn = struct.unpack_from("<I", data, back_off)[0]
                if (b_insn & 0xFF8003FF) == 0xD10003FF or (b_insn & 0xFFC07FFF) == 0xA9807BFD:
                    func_start_vaddr = seg_vaddr + (back_off - seg_off)
                    break

            results.append((vaddr, blk_start_vaddr, func_start_vaddr))
    return results


def split_chunks(items, chunk_size):
    return [items[i : i + chunk_size] for i in range(0, len(items), chunk_size)]


def force_kill_pool(executor: ProcessPoolExecutor):
    """强杀卡死的子进程，防止主进程在退出进程池时死等"""
    procs = getattr(executor, "_processes", None)
    if procs:
        for p in list(procs.values()):
            try:
                if p.is_alive():
                    p.terminate()
            except Exception:
                pass
    executor.shutdown(wait=False, cancel_futures=True)


def run_parallel_round(so_path, relocs, bss_range, workers, addrs, max_steps, max_visit,
                       chunk_size, label, all_resolved, t0, idle_timeout=15, _retried=False):
    """并发跑一轮; 无响应时只重试尚未返回的任务, 不再丢弃整轮。

    首次超时把剩余地址拆成单地址任务、用双倍 idle 时间重试一次。这样既能
    隔离真正表达式爆炸的地址, 也不会因为一个大分片较慢而误杀同批其它任务。
    返回值单独记录异常与超时, "没有静态解"和"工具执行失败"不再混为一谈。"""
    chunks = split_chunks(addrs, chunk_size)
    total = len(chunks)
    stats = {"errors": {}, "timeouts": []}
    if total == 0:
        return stats

    executor = ProcessPoolExecutor(
        max_workers=workers,
        initializer=init_worker,
        initargs=(so_path, relocs, bss_range),
    )
    future_chunks = {
        executor.submit(worker_run_chunk, (c, max_steps, max_visit)): c
        for c in chunks
    }
    pending = set(future_chunks)
    done_count = 0

    try:
        while pending:
            finished, pending = wait(pending, timeout=idle_timeout,
                                     return_when=FIRST_COMPLETED)
            if not finished:
                remaining = sorted({addr for fut in pending
                                    for addr in future_chunks[fut]})
                print(f"    [!] [{label}] {len(remaining)} 个起点超过 {idle_timeout}s "
                      "无响应, 终止当前进程池")
                force_kill_pool(executor)
                executor = None
                pending = set()
                if remaining and not _retried and len(remaining) > 1:
                    print(f"    [*] [{label}] 将上述任务拆成单地址, 用 "
                          f"{idle_timeout * 2}s 超时重试一次")
                    retry = run_parallel_round(
                        so_path, relocs, bss_range, workers, remaining,
                        max_steps, max_visit, 1, label + "/拆分重试",
                        all_resolved, t0, idle_timeout=idle_timeout * 2,
                        _retried=True)
                    stats["errors"].update(retry["errors"])
                    stats["timeouts"].extend(retry["timeouts"])
                else:
                    stats["timeouts"].extend(remaining)
                break

            for fut in finished:
                chunk = future_chunks[fut]
                done_count += 1
                try:
                    res, errors = fut.result(timeout=1)
                    for br_addr, targets in res.items():
                        all_resolved.setdefault(br_addr, set()).update(targets)
                    stats["errors"].update(errors)
                except Exception as e:
                    # BrokenProcessPool / 反序列化等 worker 外异常也不能静默丢失
                    for addr in chunk:
                        stats["errors"][addr] = "%s: %s" % (type(e).__name__, e)

            if done_count % 5 == 0 or not pending:
                print(f"    [{label}] 进度: {done_count}/{total} 批 | "
                      f"累计解出 BR: {len(all_resolved)} | 异常起点: {len(stats['errors'])} | "
                      f"耗时: {time.time() - t0:.1f}s")
    finally:
        if executor is not None:
            force_kill_pool(executor)
    return stats


def patch_so_file(so_path: str, out_path: str, resolved_jumps: dict, load_segs):
    with open(so_path, "rb") as f:
        buf = bytearray(f.read())

    patched_count = 0
    skipped_multi = 0
    report_lines = []

    for br_addr, targets in sorted(resolved_jumps.items()):
        if len(targets) != 1:
            skipped_multi += 1
            t_str = ", ".join(f"0x{t:x}" for t in sorted(targets))
            report_lines.append(f"[MULTI] 0x{br_addr:x} ---> {t_str}")
            continue

        target = next(iter(targets))
        file_off = vaddr_to_file_offset(br_addr, load_segs)
        if file_off is None:
            continue

        # 改写前确认该地址上确实是 BR 系列指令，避免把无关代码改成 B
        cur_insn = struct.unpack_from("<I", buf, file_off)[0]
        if not is_br_insn(cur_insn):
            report_lines.append(f"[SKIP] 0x{br_addr:x} 不是 BR 指令 (0x{cur_insn:08X})")
            continue

        try:
            if target == br_addr + 4:
                patch_bytes = encode_arm64_nop()
                action = "NOP"
            else:
                patch_bytes = encode_arm64_b(br_addr, target)
                action = f"B 0x{target:x}"

            buf[file_off : file_off + 4] = patch_bytes
            patched_count += 1
            report_lines.append(f"[PATCH] 0x{br_addr:x} ---> 0x{target:x} ({action})")
        except Exception as e:
            report_lines.append(f"[ERROR] 0x{br_addr:x} ---> 0x{target:x} ({e})")

    with open(out_path, "wb") as f:
        f.write(buf)

    report_path = os.path.splitext(out_path)[0] + "_patch_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    print("\n" + "=" * 60)
    print(f"[+] 多进程批量 Patch 完成！")
    print(f"    成功 Patch : {patched_count} 处")
    print(f"    多目标跳过 : {skipped_multi} 处")
    print(f"    新 SO 文件 : {out_path}")
    print(f"    详细报告   : {report_path}")
    print("=" * 60)


def main():
    ap = argparse.ArgumentParser(description="全文件扫描 BR，多进程符号执行解出目标后批量 patch")
    ap.add_argument("--so", required=True, help="输入的 ELF64 SO 路径")
    ap.add_argument("--out", help="输出 SO 路径（默认 <so>.all_patched.so）")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 4), help="并发进程数")
    args = ap.parse_args()

    t0 = time.time()
    so_path = args.so
    base_name, ext = os.path.splitext(so_path)
    out_path = args.out or f"{base_name}.all_patched{ext}"

    workers = args.workers

    with open(so_path, "rb") as f:
        raw_data = f.read()

    load_segs = parse_pt_load(raw_data)
    br_items = scan_all_br(raw_data, load_segs)
    all_br_set = {item[0] for item in br_items}
    print(f"[+] 全文件扫描完成: 共发现 {len(br_items)} 处 BR 指令，启动 {workers} 进程并发解析...")

    relocs, bss_range = load_elf_info(so_path)
    all_resolved = {}

    round_stats = []

    # 第一轮：基本块起点并发跑
    blk_starts = sorted({item[1] for item in br_items})
    print(f"\n[*] 第一轮：并发处理 {len(blk_starts)} 个基本块起点...")
    round_stats.append(("第一轮", run_parallel_round(
        so_path, relocs, bss_range, workers,
        addrs=blk_starts, max_steps=30, max_visit=4, chunk_size=15,
        label="第一轮", all_resolved=all_resolved, t0=t0, idle_timeout=15
    )))

    # 第二轮：对第一轮未命中的 BR，从函数序言并发补跑
    remaining_funcs = sorted(
        {func_start for br_addr, _, func_start in br_items if br_addr not in all_resolved and func_start is not None}
    )
    if remaining_funcs:
        print(f"\n[*] 第二轮：对剩余未命中 BR 对应的 {len(remaining_funcs)} 个函数序言并发补跑...")
        round_stats.append(("第二轮", run_parallel_round(
            so_path, relocs, bss_range, workers,
            addrs=remaining_funcs, max_steps=150, max_visit=4, chunk_size=8,
            label="第二轮", all_resolved=all_resolved, t0=t0, idle_timeout=15
        )))

    unresolved = sorted(all_br_set - set(all_resolved.keys()))
    error_items = [(label, addr, msg) for label, stats in round_stats
                   for addr, msg in stats["errors"].items()]
    timeout_items = [(label, addr) for label, stats in round_stats
                     for addr in stats["timeouts"]]
    print(f"\n[*] 最终统计 (总耗时 {time.time() - t0:.1f}s): 总 BR={len(all_br_set)}, "
          f"已解出={len(all_resolved)}, 未解出={len(unresolved)}")
    print(f"    执行异常起点={len(error_items)}, 拆分重试后仍超时起点={len(timeout_items)}")
    if unresolved:
        sample = ", ".join(f"0x{x:x}" for x in unresolved[:10])
        print(f"    未解出样本 (前10个): {sample}")
    for label, addr, msg in error_items[:10]:
        print(f"    [异常/{label}] 0x{addr:x}: {msg}")
    if timeout_items:
        sample = ", ".join(f"0x{addr:x}({label})" for label, addr in timeout_items[:10])
        print(f"    超时样本 (前10个): {sample}")

    if all_resolved:
        patch_so_file(so_path, out_path, all_resolved, load_segs)
    else:
        print("[!] 未解出任何间接跳转")


if __name__ == "__main__":
    main()