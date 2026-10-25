"""``TARGET_REGIONS``：地区开关（2026-10-24 情况再演变 → 只采 HK，去掉 CN）。

三条硬不变量：

1. **地区开关只在 ``Settings.target_regions``**：``REGIONS`` 永远是全量目录（配置 + 测试基准），
   ``_target_locations`` 才是「本轮要跑哪些地区」的唯一出口。
2. **``env_regions`` 必须容错**：拼错/留空一律回落到全量，绝不静默变成「一个地区都不采」
   （那会产出一个 complete=true 但 0 数据的假成功 run）。
3. **收窄地区必须清票**：票池是跨 run 复用的磁盘目录，上一轮的 CN 票会把水位撑满 →
   minter 不补 HK 票 + 预热被跳过 → HK 热路径 ``acquire(storefront="HK")`` 永远拿不到票。
"""

from __future__ import annotations

import dataclasses
import os

import pytest

from iphone_duo_stock import config
from iphone_duo_stock.config import REGIONS, Settings, env_regions
from iphone_duo_stock.engine import cookie_pool as cp
from iphone_duo_stock.engine.collector import CollectorEngine
from iphone_duo_stock.runner import _target_locations


@pytest.fixture(autouse=True)
def _isolate_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """屏蔽仓库 .env。

    ★ 光 monkeypatch ``config.load_env_file`` 不够：``engine.proxy_pool`` 在**模块导入期**
      就会把自己的 ``_load_env_file()`` 结果灌进 ``os.environ``（早于任何 fixture），
      于是 .env 里的 ``TARGET_REGIONS=HK`` 会污染断言。显式 delenv 让测试与 .env 解耦。
    """
    monkeypatch.setattr(config, "load_env_file", lambda *args, **kwargs: None)
    monkeypatch.delenv("TARGET_REGIONS", raising=False)


def _settings(**overrides) -> Settings:
    base = Settings.from_env(write_csv=False, write_kafka=False, dry_run=True)
    return dataclasses.replace(base, **overrides) if overrides else base


# =========================================================
# 1. env_regions 解析
# =========================================================
def test_env_regions_parses_and_uppercases(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TARGET_REGIONS", " hk ")
    assert env_regions("TARGET_REGIONS", "CN,HK") == ("HK",)

    monkeypatch.setenv("TARGET_REGIONS", "CN,HK")
    assert env_regions("TARGET_REGIONS", "CN,HK") == ("CN", "HK")

    monkeypatch.setenv("TARGET_REGIONS", "hk,hk,cn")  # 去重且保序
    assert env_regions("TARGET_REGIONS", "CN,HK") == ("HK", "CN")


def test_env_regions_falls_back_to_all_on_garbage(monkeypatch: pytest.MonkeyPatch) -> None:
    """拼错/留空 → 回落全量，绝不静默变成 0 个地区。"""
    for raw in ("", "  ", "US", "CN,HK,US", ",,"):
        monkeypatch.setenv("TARGET_REGIONS", raw)
        got = env_regions("TARGET_REGIONS", "CN,HK")
        assert got, f"TARGET_REGIONS={raw!r} 不该解析成空"
    monkeypatch.setenv("TARGET_REGIONS", "US")
    assert env_regions("TARGET_REGIONS", "CN,HK") == tuple(REGIONS)


def test_settings_target_regions_default_is_all(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _settings().target_regions == tuple(REGIONS)
    monkeypatch.setenv("TARGET_REGIONS", "HK")
    assert _settings().target_regions == ("HK",)


# =========================================================
# 2. _target_locations 只返回开关内的地区
# =========================================================
def test_target_locations_hk_only() -> None:
    got = _target_locations(_settings(target_regions=("HK",)))
    assert list(got) == ["HK"]
    assert got["HK"] == list(REGIONS["HK"].locations)
    assert len(got["HK"]) == 5


def test_target_locations_respects_limit_and_full_scope() -> None:
    both = _target_locations(_settings())
    assert set(both) == set(REGIONS)
    assert len(both["CN"]) == len(REGIONS["CN"].locations)

    limited = _target_locations(_settings(target_regions=("HK",), location_limit=2))
    assert limited == {"HK": list(REGIONS["HK"].locations[:2])}


# =========================================================
# 3. 收窄地区 → 清掉范围外存量票
# =========================================================
def _seed_pool(tmp_path, cn: int = 4, hk: int = 3) -> tuple[str, cp.CookiePool]:
    pool_dir = str(tmp_path / "active")
    os.makedirs(pool_dir, exist_ok=True)
    for i in range(cn):
        cp.save_ticket(cp.make_fake_ticket(i, storefront="CN"), pool_dir)
    for i in range(hk):
        cp.save_ticket(cp.make_fake_ticket(i, storefront="HK"), pool_dir)
    pool = cp.CookiePool(pool_dir=pool_dir, auto_start=False)
    pool.refresh(force=True)
    return pool_dir, pool


def test_purge_offscope_tickets_keeps_only_target_region(tmp_path) -> None:
    pool_dir, pool = _seed_pool(tmp_path)
    assert pool.size() == 7

    engine = CollectorEngine(
        _settings(target_regions=("HK",), auto_start_minter=False, use_proxy_pool=False)
    )
    engine._purge_offscope_tickets(pool)

    assert pool.size() == 3
    remaining = [cp.load_ticket(t, pool_dir) for t in cp.list_ticket_ids(pool_dir)]
    assert remaining and all(t is not None and t.storefront == "HK" for t in remaining)
    # acquire(storefront="HK") 现在必然命中（清票前会被 CN 票挤占轮转）
    assert pool.acquire(storefront="HK") is not None
    assert pool.acquire(storefront="CN") is None


def test_purge_is_noop_when_all_regions_in_scope(tmp_path) -> None:
    pool_dir, pool = _seed_pool(tmp_path)
    engine = CollectorEngine(
        _settings(target_regions=("CN", "HK"), auto_start_minter=False, use_proxy_pool=False)
    )
    engine._purge_offscope_tickets(pool)
    assert pool.size() == 7
    assert len(cp.list_ticket_ids(pool_dir)) == 7


def test_purge_survives_empty_pool(tmp_path) -> None:
    pool_dir = str(tmp_path / "active")
    os.makedirs(pool_dir, exist_ok=True)
    pool = cp.CookiePool(pool_dir=pool_dir, auto_start=False)
    engine = CollectorEngine(
        _settings(target_regions=("HK",), auto_start_minter=False, use_proxy_pool=False)
    )
    engine._purge_offscope_tickets(pool)  # 不该抛
    assert pool.size() == 0
