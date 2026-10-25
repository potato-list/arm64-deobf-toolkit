"""本次改造的两条硬不变量：

1. **SKU 发现不完整绝不写缓存**：某个目标系列页抓到 0 个 SKU（软封控占位页）时，
   必须抛 :class:`RateLimitedError` 并把「已发现的部分」挂在 ``exc.partial`` 上，
   而不是把残缺列表缓存 30 分钟（实测后果：CN 缓存 32 个 SKU 而非 40 个，
   iphone-duo 整个系列静默消失，30 分钟内不再自愈）。

2. **minter 进程清理只认本项目模块路径**：隔壁参考项目
   ``apple-go-buy-crawler/cookie_minter.py`` 也在铸票，清理逻辑绝不能误杀它。
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time

import pytest

from iphone_duo_stock import config
from iphone_duo_stock.config import REGIONS, Settings
from iphone_duo_stock.engine.collector import CollectorEngine, RateLimitedError


@pytest.fixture(autouse=True)
def _isolate_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """屏蔽仓库里的 .env，避免本地配置覆盖测试注入的环境变量。

    ★ 光 monkeypatch ``config.load_env_file`` 不够：``engine.proxy_pool`` 在**模块导入期**
      就会调用自己的 ``_load_env_file()`` 把整份 .env 灌进 ``os.environ``（早于本 fixture
      运行），于是 ``TARGET_SERIES`` 之类的值会带着 .env 里的写法污染测试进程。这里显式
      ``delenv`` 掉影响本文件断言的键，让 ``Settings.from_env`` 回落到**代码默认值**，
      使测试结果与 .env 的具体内容解耦（.env 里 TARGET_SERIES 曾被误写成 ``iphone-duo#``
      导致 slug 白名单变成 ``iphone-duo#``、iphone-duo 永远发现不到）。
    """
    monkeypatch.setattr(config, "load_env_file", lambda *args, **kwargs: None)
    monkeypatch.delenv("TARGET_SERIES", raising=False)
    monkeypatch.delenv("TARGET_REGIONS", raising=False)


def _settings() -> Settings:
    return Settings.from_env(write_csv=False, write_kafka=False, dry_run=True)


class _Resp:
    """最小响应替身：discover_tasks 只用到 ``.text``。"""

    def __init__(self, text: str = "") -> None:
        self.text = text
        self.status_code = 200

    def json(self) -> dict:
        raise ValueError("not json")


# =========================================================
# 1. SKU 发现完整性
# =========================================================
ENTRANCE_HTML = (
    '<a href="/shop/buy-iphone/iphone-duo">duo</a>'
    '<a href="/shop/buy-iphone/iphone-18-pro">pro</a>'
    '<a href="/shop/buy-iphone/iphone-17">别的系列（不在白名单）</a>'
)
PRO_HTML = '"MT0X4CH/A" and "MT0Y4CH/A" and "MT0Z4CH/A"'


def _engine_with_pages(pages: dict[str, str]) -> CollectorEngine:
    engine = CollectorEngine(_settings())
    region = REGIONS["CN"]

    def fake_safe_request(reg, method, url, timeout=None):  # noqa: ANN001, ANN202
        # ★ 完整 URL 的 key 必须精确匹配：entrance_url 是每个 buy_url 的前缀，
        #   用 substring 匹配会让机型页误命中入口页 HTML。
        base = url.split("?")[0]
        for needle, body in pages.items():
            if needle.startswith("http"):
                if base == needle:
                    return _Resp(body)
            elif needle in url:
                return _Resp(body)
        return _Resp("")

    engine.safe_request = fake_safe_request  # type: ignore[method-assign]
    engine._sku_cache.clear()
    assert region.entrance_url.endswith("/shop/buy-iphone")
    return engine


def test_discover_tasks_raises_and_does_not_cache_when_a_series_yields_zero_sku() -> None:
    region = REGIONS["CN"]
    engine = _engine_with_pages(
        {
            region.entrance_url: ENTRANCE_HTML,
            # iphone-duo 页被软封控：200 但正文没有任何机型 SKU，step=init 也不是 JSON
            "buy-iphone/iphone-duo": "",
            "buy-iphone/iphone-18-pro": PRO_HTML,
        }
    )

    with pytest.raises(RateLimitedError) as excinfo:
        engine.discover_tasks(region, force=True)

    partial = getattr(excinfo.value, "partial", None)
    assert partial is not None, "必须把已发现的部分挂在 exc.partial 上供调用方退化使用"
    assert sorted(t.sku for t in partial) == ["MT0X4CH/A", "MT0Y4CH/A", "MT0Z4CH/A"]
    assert {t.target.slug for t in partial} == {"iphone-18-pro"}
    # ★ 核心：残缺结果绝不能进缓存
    assert region.code not in engine._sku_cache


def test_discover_tasks_caches_only_when_every_target_series_has_skus() -> None:
    region = REGIONS["CN"]
    engine = _engine_with_pages(
        {
            region.entrance_url: ENTRANCE_HTML,
            "buy-iphone/iphone-duo": '"MWXX4CH/A" and "MWXY4CH/A"',
            "buy-iphone/iphone-18-pro": PRO_HTML,
        }
    )

    tasks = engine.discover_tasks(region, force=True)

    assert {t.target.slug for t in tasks} == {"iphone-duo", "iphone-18-pro"}
    assert len(tasks) == 5
    assert region.code in engine._sku_cache
    assert len(engine._sku_cache[region.code]["tasks"]) == 5


# =========================================================
# 2. minter 进程清理的精确性
# =========================================================
def _spawn(marker: str, *, shell: bool = False) -> subprocess.Popen:
    """起一个 cmdline 里含 ``marker`` 的长睡进程（``-c`` 之后的参数进 argv[1:]）。

    ``shell=True`` 改用 ``/bin/sh -c`` 起，复现「非 python 进程 cmdline 里提到模块名」
    的事故形态。★ 命令必须写成 ``sleep 120 & wait``：dash 对单条简单命令会直接
    ``exec`` 掉自己，cmdline 变成 ``sleep 120``、marker 消失，靶子就失去意义了。
    """
    argv: list[str]
    if shell:
        argv = ["/bin/sh", "-c", "sleep 120 & wait", marker]
    else:
        argv = [sys.executable, "-c", "import time; time.sleep(120)", marker]
    return subprocess.Popen(
        argv,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def _terminate(proc: subprocess.Popen) -> None:
    """按**进程组**收干净：``sh -c`` 起的靶子会留下后台 ``sleep`` 子进程。"""
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except OSError:
        if proc.poll() is None:
            proc.kill()
    proc.wait(timeout=10)


def test_kill_stale_minters_only_targets_this_project() -> None:
    engine = CollectorEngine(_settings())
    ours = _spawn(CollectorEngine.MINTER_CMDLINE_MARK)
    # 参考项目的 minter：cmdline 里是 cookie_minter，但**不含**本项目的包路径
    theirs = _spawn("apple-go-buy-crawler/cookie_minter.py")
    try:
        time.sleep(0.6)
        found = engine._iter_minter_pids()
        assert ours.pid in found
        assert theirs.pid not in found, "绝不能把参考项目的 minter 认成本项目的"
        assert engine._pid_is_our_minter(ours.pid) is True
        assert engine._pid_is_our_minter(theirs.pid) is False

        engine._kill_pids([ours.pid])

        # ★ 不能用 poll() 立刻断言：进程收到 SIGTERM 后，内核在 do_exit → exit_mm
        #   阶段就已释放地址空间（/proc/<pid>/cmdline 读出来是空的），但任务此刻
        #   仍是 'R' 状态、还没变僵尸，waitpid(WNOHANG) 会返回 None。
        #   _pid_is_our_minter 把「cmdline 空」判为已消失是对的（进程正在退出），
        #   测试则要按行为断言：在超时内真正退出。
        assert ours.wait(timeout=10) is not None, "本项目 minter 必须被收掉"
        assert theirs.poll() is None, "参考项目 minter 必须活得好好的"
    finally:
        for proc in (ours, theirs):
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=10)


def test_pid_is_our_minter_rejects_dead_and_unrelated_pids() -> None:
    engine = CollectorEngine(_settings())
    assert engine._pid_is_our_minter(0) is False
    assert engine._pid_is_our_minter(-1) is False
    # 当前测试进程自己的 cmdline 不含 minter 标记
    assert engine._pid_is_our_minter(os.getpid()) is False
    # 已退出的 pid → /proc 读不到 → False（不会因 pid 复用误杀）
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait(timeout=10)
    assert engine._pid_is_our_minter(proc.pid) is False


def test_is_minter_argv_requires_python_interpreter_and_exact_argument() -> None:
    """argv 判定：必须是 python 解释器 + 标记为**完整** argv 元素。

    ★ 回归实测事故：早期用「子串 in cmdline」判定，一个正跑着
      ``grep -F "iphone_duo_stock.engine.cookie_minter"`` 的 shell 被当成遗留 minter
      SIGTERM 掉了（主日志留下「清理遗留铸票进程 pid=[...]」）。
    """
    mark = CollectorEngine.MINTER_CMDLINE_MARK

    # 真 minter 的两种命令行形态：--once 预热 / 常驻
    assert CollectorEngine._is_minter_argv([sys.executable, "-m", mark, "--once"]) is True
    assert CollectorEngine._is_minter_argv(["/usr/bin/python3.14", "-m", mark]) is True

    # argv[0] 不是 python：即便 cmdline 里明晃晃写着模块名也不能杀
    assert CollectorEngine._is_minter_argv(["/bin/sh", "-c", f"grep -F {mark}"]) is False
    assert CollectorEngine._is_minter_argv(["grep", "-F", mark]) is False
    assert CollectorEngine._is_minter_argv(["/usr/bin/code", f"src/{mark}.py"]) is False
    # 隔壁参考项目：文件名撞车但包路径不同
    assert CollectorEngine._is_minter_argv(
        [sys.executable, "apple-go-buy-crawler/cookie_minter.py"]
    ) is False

    # 是 python，但标记只是某个长 argv 元素的一部分
    assert CollectorEngine._is_minter_argv([sys.executable, "-c", f"open('{mark}.py')"]) is False
    assert CollectorEngine._is_minter_argv([sys.executable, "-m", "iphone_duo_stock.cli"]) is False

    # 空 argv：进程已死 / 内核已释放地址空间
    assert CollectorEngine._is_minter_argv([]) is False


def test_iter_minter_pids_ignores_processes_that_merely_mention_the_mark() -> None:
    """起真实「只是提到模块名」的进程做靶子，确认它们不会被认成 minter。"""
    engine = CollectorEngine(_settings())
    mark = CollectorEngine.MINTER_CMDLINE_MARK
    decoys = [
        # 事故现场：shell 里 grep 这个模块名（`sh -c CMD ARG` 把 ARG 当成 $0 留在 cmdline）
        _spawn(f"grep -F {mark}", shell=True),
        # python 进程，但模块名只是长字符串的一部分
        _spawn(f"path=src/{mark}.py"),
        # 参考项目的 minter
        _spawn("apple-go-buy-crawler/cookie_minter.py"),
    ]
    try:
        time.sleep(0.6)
        found = engine._iter_minter_pids()
        for proc in decoys:
            assert proc.pid not in found, f"无关进程 {proc.pid} 被误认成 minter"
            assert engine._pid_is_our_minter(proc.pid) is False
        # 对照组：真 minter 形态必须被认出来
        ours = _spawn(mark)
        try:
            time.sleep(0.6)
            assert ours.pid in engine._iter_minter_pids()
            assert engine._pid_is_our_minter(ours.pid) is True
        finally:
            _terminate(ours)
        # 靶子全程没被碰过
        for proc in decoys:
            assert proc.poll() is None, f"无关进程 {proc.pid} 竟然收到了信号"
    finally:
        for proc in decoys:
            _terminate(proc)
