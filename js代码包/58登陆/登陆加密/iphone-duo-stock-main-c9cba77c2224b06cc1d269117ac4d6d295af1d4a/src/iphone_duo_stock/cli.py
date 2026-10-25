from __future__ import annotations

import argparse
import asyncio
import json
import logging
import signal
import sys
from dataclasses import replace
from pathlib import Path

from .config import Settings
from .engine import proxy_pool as pp
from .runner import run, run_scheduler


LOGGER = logging.getLogger(__name__)

# 信号退出码惯例：128 + signum
EXIT_SIGINT = 130
EXIT_SIGTERM = 143


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iphone-duo-stock",
        description="Apple iPhone 全商圈到店库存采集（反封控引擎 + 本地 CSV + Kafka）",
    )
    parser.add_argument("--budget", type=float, help="单轮采集预算（秒），默认取 BUDGET_SECONDS")
    parser.add_argument(
        "--max-workers", type=int, help="共享线程池并发数（CN/HK 顺序复用），默认取 CRAWLER_MAX_WORKERS"
    )
    parser.add_argument(
        "--grace-seconds",
        type=float,
        help="硬截止宽限秒数：软预算到点后阶段2 仍可继续重提的上限，默认取 CRAWLER_HARD_DEADLINE_GRACE",
    )
    parser.add_argument(
        "--location-limit", type=int, help="每地区只采前 N 个商圈（调试用）；0/负数表示全部"
    )
    parser.add_argument("--no-proxy-pool", action="store_true", help="关闭出口 IP 代理池（全程直连，预期 541）")
    parser.add_argument("--no-minter", action="store_true", help="不自动拉起铸票进程（需自行保证票池有票）")
    parser.add_argument("--no-csv", action="store_true", help="只采集、不写本地 CSV")
    parser.add_argument("--no-kafka", action="store_true", help="只采集、不推送 Kafka")
    parser.add_argument("--no-feishu", action="store_true", help="只采集、不推送飞书")
    parser.add_argument(
        "--dry-run", action="store_true", help="不写 CSV / 不连 Kafka，等价于无落库演练"
    )
    parser.add_argument("--strict", action="store_true", help="未全覆盖或超预算时返回非零退出码")
    parser.add_argument(
        "--interval",
        type=float,
        help="常驻调度间隔秒；上一轮超过节拍时立即继续下一轮",
    )
    parser.add_argument(
        "--max-cycles",
        type=int,
        default=0,
        help="常驻模式最多采集轮数；0 表示一直运行，配合 --interval 使用",
    )
    parser.add_argument("--output", type=Path, help="额外把 JSON 结果写入指定文件")
    parser.add_argument("-v", "--verbose", action="store_true", help="输出调试日志")
    return parser


def _settings_from_args(args: argparse.Namespace) -> Settings:
    settings = Settings.from_env(
        write_csv=not args.no_csv,
        write_kafka=not args.no_kafka,
        dry_run=args.dry_run,
    )
    overrides: dict[str, object] = {}
    if args.budget is not None:
        overrides["budget_seconds"] = max(1.0, args.budget)
    if args.max_workers is not None:
        overrides["max_workers"] = max(1, args.max_workers)
    if args.grace_seconds is not None:
        overrides["hard_deadline_grace"] = max(0.0, args.grace_seconds)
    if args.location_limit is not None:
        overrides["location_limit"] = (
            max(1, args.location_limit) if args.location_limit > 0 else None
        )
    if args.no_proxy_pool:
        overrides["use_proxy_pool"] = False
    if args.no_minter:
        overrides["auto_start_minter"] = False
    if args.no_feishu:
        overrides["feishu_webhook_url"] = ""
    return replace(settings, **overrides)


def _install_sigterm_handler() -> dict[str, bool]:
    """把 SIGTERM 转成 :class:`KeyboardInterrupt`，复用 Ctrl+C 那条收尾链路。

    为什么必须做：Python 对 SIGTERM 的**默认动作是内核直接终止进程**，既不抛异常也
    不跑 ``finally``，于是 ``runner`` 的 ``finally: engine.stop()`` →
    ``_shutdown_minter()`` 没有机会执行。而 minter 是 ``start_new_session=True`` 脱离
    会话的子进程，不会连带收到信号 → 就地变孤儿继续铸票、继续烧代理 IP，心跳还一路
    健康（``--stats`` 显示 ``alive=True``），从票池视角完全看不出主进程已经没了；
    只能等下一次 run 启动时的 ``_kill_stale_minters()`` 延迟清扫。

    转成 KeyboardInterrupt 后，异常路径与 Ctrl+C **完全相同**：asyncio Runner 关闭时
    ``_cancel_all_tasks`` 取消主协程触发其 ``finally``，再由 ``shutdown_default_executor``
    等 ``asyncio.to_thread(engine.stop)`` 的同步收尾（含 ``proc.wait(timeout=12s)``）跑完。
    已实测：finally 与收尾均完整执行，退出码 143 —— collector / runner 一行都不用改。

    ★ 第二次 SIGTERM 恢复默认动作：收尾可能卡在等 minter 优雅退出（最长
      ``MINTER_TERM_TIMEOUT=12s``），必须留一个「立刻强杀」的出口。
    ★ **只接 SIGTERM，不接 SIGHUP**：``nohup ... &`` 是靠把 SIGHUP 置为 SIG_IGN 生效的，
      这里若覆盖成 handler 就会破坏后台常驻用法。

    返回可变容器，供调用方区分退出码（SIGTERM=143 / SIGINT=130）。
    """
    state = {"received": False}

    def _handler(_signum: int, _frame: object) -> None:
        state["received"] = True
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        # 不在此处打日志：统一交给 main() 的 except 分支输出。
        raise KeyboardInterrupt

    try:
        signal.signal(signal.SIGTERM, _handler)
    except (ValueError, OSError, RuntimeError) as exc:
        # 非主线程注册会失败（例如被当库嵌入调用）；此时行为退回改造前。
        LOGGER.warning("SIGTERM 处理器注册失败，kill -TERM 将无法收尾 minter: %s", exc)
    return state


def main(argv: list[str] | None = None) -> int:
    """控制台入口：跑完 :func:`_main` 后确保进程**真的**退出。

    ★ 为什么要多包一层：``engine.stop()`` 只能限时（2s）等代理池的 ``proxy-refill``
      daemon 线程，而 :func:`proxy_pool.validate_many` 为了不阻塞收尾，刻意用
      ``shutdown(wait=False)`` 放手了最多 64 个还卡在 HTTP 超时上的探测 worker。
      这些线程会一路活到解释器 finalizing，届时 ``concurrent.futures`` 的 atexit 钩子
      再 join 一遍；若其中任何一个还在 ``print``，就直接触发
      ``Fatal Python error: _enter_buffered_busy`` → SIGABRT。
      实测 ``kill -TERM`` 后退出码是 **-6 而不是 143**，且总耗时 25.8s。
      :func:`proxy_pool.reap_stray_threads` 给它们 2s 收敛，收敛不了就 flush + ``os._exit``，
      退出码恢复成干净的 143。
    """
    code = _main(argv)
    pp.reap_stray_threads(code)
    return code


def _main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
    )
    sigterm = _install_sigterm_handler()
    try:
        settings = _settings_from_args(args)
        LOGGER.info(
            "启动采集 budget=%ss series=%s max_workers=%s proxy_pool=%s minter=%s "
            "location_limit=%s csv=%s",
            settings.budget_seconds,
            ",".join(settings.target_series),
            settings.max_workers,
            "on" if settings.use_proxy_pool else "off",
            "on" if settings.auto_start_minter else "off",
            settings.location_limit if settings.location_limit is not None else "all",
            "on" if settings.csv is not None else "off",
        )
        LOGGER.info(
            "飞书=%s kafka=%s topic=%s interval=%s max_cycles=%s",
            "on" if settings.feishu_webhook_url else "off",
            "on" if settings.kafka is not None else "off",
            settings.kafka.topic if settings.kafka is not None else "-",
            args.interval,
            args.max_cycles,
        )
        if settings.kafka_error:
            LOGGER.warning("Kafka 未启用：%s", settings.kafka_error)
        if args.interval is not None:
            result = asyncio.run(
                run_scheduler(
                    settings,
                    interval_seconds=args.interval,
                    max_cycles=max(0, args.max_cycles),
                )
            )
        else:
            result = asyncio.run(run(settings))
    except KeyboardInterrupt:
        # 走到这里说明 runner 的 finally 已执行完（engine.stop → _shutdown_minter），
        # minter 子进程已被 SIGTERM 收掉；再发一次 SIGTERM 会强杀本进程。
        if sigterm["received"]:
            LOGGER.error("收到 SIGTERM，已终止铸票进程并完成收尾")
            return EXIT_SIGTERM
        LOGGER.error("已中断")
        return EXIT_SIGINT
    except Exception:
        LOGGER.exception("采集失败")
        return 1

    rendered = json.dumps(result, ensure_ascii=False, indent=2, default=str)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)

    if args.strict and (
        result.get("usableCoverageRate") != 1.0
        or not result.get("totalWithinBudget")
    ):
        return 2
    return 0
