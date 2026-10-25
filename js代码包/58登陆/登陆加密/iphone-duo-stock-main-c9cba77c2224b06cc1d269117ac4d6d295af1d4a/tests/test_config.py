from __future__ import annotations

import pytest

from iphone_duo_stock import config
from iphone_duo_stock.config import (
    CN_LOCATIONS,
    HK_LOCATIONS,
    REGIONS,
    KafkaSettings,
    Settings,
    env_series,
    page_slug,
)


KAFKA_ENV_NAMES = (
    "KAFKA_BOOTSTRAP_SERVERS",
    "KAFKA_USERNAME",
    "KAFKA_PASSWORD",
    "KAFKA_SECURITY_PROTOCOL",
    "KAFKA_SASL_MECHANISM",
    "KAFKA_CLIENT_ID",
    "KAFKA_SSL_CA_LOCATION",
    "KAFKA_TOPIC",
    "KAFKA_TTL_SECONDS",
    "KAFKA_FLUSH_TIMEOUT_SECONDS",
)


@pytest.fixture(autouse=True)
def _isolate_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """屏蔽仓库里的 .env，避免本地配置覆盖测试注入的环境变量。

    ★ ``engine.proxy_pool`` 在模块导入期就会把 .env 灌进 ``os.environ``（早于 fixture），
      所以影响断言的键还得显式 ``delenv``，让「代码默认值」可测。
    """
    monkeypatch.setattr(config, "load_env_file", lambda *args, **kwargs: None)
    monkeypatch.delenv("TARGET_REGIONS", raising=False)


def test_all_business_locations_are_configured() -> None:
    # ★ 2026-10-24 情况演变：只采 iphone-duo，定位锚点收敛为
    #   CN 8 个（省/市/区三级，Apple 地理编码 complete=true）+ HK 5 个（区域级）= 13。
    #   这 13 个锚点的并集必须覆盖 CN 25 家 + HK 6 家直营店（见下方门店清单测试）。
    assert len(CN_LOCATIONS) == 8
    assert len(HK_LOCATIONS) == 5
    assert REGIONS["CN"].locations == CN_LOCATIONS
    assert REGIONS["HK"].locations == HK_LOCATIONS
    assert len(CN_LOCATIONS) + len(HK_LOCATIONS) == 13
    assert len(set(CN_LOCATIONS)) == len(CN_LOCATIONS)
    assert len(set(HK_LOCATIONS)) == len(HK_LOCATIONS)


def test_cn_locations_are_three_segment_and_verbatim() -> None:
    # CN 锚点必须是「省 市 区」三段（直辖市用「市 市 区」），且逐字取自线上定位结果：
    # 少一段或简写（"广西" vs "广西壮族自治区"）都会让 Apple 地理编码失败、返回 0 家门店。
    for location in CN_LOCATIONS:
        assert location.split() == location.split(" ")
        assert len(location.split(" ")) == 3, f"CN 锚点必须三段：{location}"
    assert "广西壮族自治区 南宁 青秀区" in CN_LOCATIONS


def test_duo_store_catalog_matches_expected_coverage() -> None:
    # 门店清单是「跑完是否拿全」的核验基准：CN 25 家 / HK 6 家，storeNumber 唯一。
    assert len(config.CN_DUO_STORES) == 25
    assert len(config.HK_DUO_STORES) == 6
    assert all(no.startswith("R") and no[1:].isdigit() for no in config.CN_DUO_STORES)
    assert all(no.startswith("R") and no[1:].isdigit() for no in config.HK_DUO_STORES)
    assert not (set(config.CN_DUO_STORES) & set(config.HK_DUO_STORES))
    assert set(config.DUO_STORES_BY_REGION) == {"CN", "HK"}
    assert config.DUO_STORES_BY_REGION["CN"] is config.CN_DUO_STORES
    assert config.DUO_STORES_BY_REGION["HK"] is config.HK_DUO_STORES


def test_region_product_url_supports_multiple_series() -> None:
    assert (
        REGIONS["CN"].product_url("iphone-duo")
        == "https://www.apple.com.cn/shop/buy-iphone/iphone-duo"
    )
    assert (
        REGIONS["CN"].product_url("iphone-18-pro")
        == "https://www.apple.com.cn/shop/buy-iphone/iphone-18-pro"
    )
    assert (
        REGIONS["HK"].product_url("iphone-18-pro")
        == "https://www.apple.com/hk-zh/shop/buy-iphone/iphone-18-pro"
    )


def test_pro_max_folds_into_pro_buy_page() -> None:
    # Apple 没有 /buy-iphone/iphone-18-pro-max（实测 404），SKU 藏在 pro 页里。
    assert page_slug("iphone-18-pro-max") == "iphone-18-pro"
    assert page_slug("iphone-18-pro") == "iphone-18-pro"
    assert page_slug("iphone-duo") == "iphone-duo"
    assert (
        REGIONS["CN"].product_url("iphone-18-pro-max")
        == REGIONS["CN"].product_url("iphone-18-pro")
    )
    assert (
        REGIONS["HK"].product_url("iphone-18-pro-max")
        == "https://www.apple.com/hk-zh/shop/buy-iphone/iphone-18-pro"
    )


def test_query_address_prefixes_hk_only() -> None:
    # CN 商圈本身就是「省 市 区」，HK 商圈（中環/銅鑼灣…）前拼「香港」与 CN 对齐。
    assert REGIONS["CN"].query_address("广东 深圳 宝安区") == "广东 深圳 宝安区"
    assert REGIONS["HK"].query_address("中環") == "香港 中環"
    assert REGIONS["HK"].query_address("銅鑼灣") == "香港 銅鑼灣"


def test_cookie_domain_is_region_scoped() -> None:
    # cookie 域按 path_prefix 判定，绝不能跨域复用 session。
    assert REGIONS["CN"].cookie_domain == ".apple.com.cn"
    assert REGIONS["HK"].cookie_domain == ".apple.com"
    # HK 只接受 ua_class="s"（Safari 系）票。
    assert REGIONS["HK"].ua_class == "s"
    assert REGIONS["CN"].ua_class is None


def test_env_series_parses_comma_separated_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TARGET_SERIES", " iphone-duo, iphone-18-pro ,iphone-duo")
    assert env_series("TARGET_SERIES", "iphone-duo") == ("iphone-duo", "iphone-18-pro")

    monkeypatch.setenv("TARGET_SERIES", " , ")
    assert env_series("TARGET_SERIES", "iphone-duo") == ("iphone-duo",)

    monkeypatch.setenv(
        "TARGET_SERIES", "iphone-duo,iphone-18-pro,iphone-18-pro-max"
    )
    assert env_series("TARGET_SERIES", "iphone-duo") == (
        "iphone-duo",
        "iphone-18-pro",
        "iphone-18-pro-max",
    )


def test_kafka_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in KAFKA_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("KAFKA_BOOTSTRAP_SERVERS", " tdq.in.yangjibao.com:9092 ")
    monkeypatch.setenv("KAFKA_PASSWORD", "secret ")

    settings = KafkaSettings.from_env()

    assert settings.bootstrap_servers == "tdq.in.yangjibao.com:9092"
    assert settings.topic == "stock-report"
    assert settings.ttl_seconds == 180
    assert settings.flush_timeout_seconds == 30.0
    assert settings.sasl_mechanism == "PLAIN"
    assert settings.client_id == "iphone-duo-stock"
    assert settings.username == ""
    assert settings.security_protocol == ""
    # 密码不做 strip，真实密码可能以空格结尾。
    assert settings.password == "secret "


def test_kafka_settings_requires_bootstrap_servers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in KAFKA_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(ValueError, match="KAFKA_BOOTSTRAP_SERVERS"):
        KafkaSettings.from_env()


def test_settings_degrades_when_kafka_unconfigured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in KAFKA_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("TARGET_SERIES", "iphone-duo,iphone-18-pro")

    settings = Settings.from_env(write_csv=False, write_kafka=True)

    assert settings.kafka is None
    assert "KAFKA_BOOTSTRAP_SERVERS" in settings.kafka_error
    assert settings.csv is None
    assert settings.target_series == ("iphone-duo", "iphone-18-pro")


def test_settings_skips_kafka_when_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in KAFKA_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("KAFKA_BOOTSTRAP_SERVERS", "tdq.in.yangjibao.com:9092")
    monkeypatch.setenv("TARGET_SERIES", "iphone-duo")

    settings = Settings.from_env(write_csv=False, write_kafka=False)

    assert settings.kafka is None
    assert settings.kafka_error == ""
    assert settings.target_series == ("iphone-duo",)


def test_settings_engine_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """反封控引擎的关键默认值：并发、批大小硬上限、两阶段波数、硬截止宽限。"""
    for name in KAFKA_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CRAWLER_MAX_WORKERS", "0")   # 应被抬回 1
    monkeypatch.setenv("PICKUP_BATCH_SIZE", "50")    # 应被 max(1, .) 收下，但正确性靠调用方
    monkeypatch.setenv("CRAWLER_PHASE1_MAX_ROUNDS", "0")  # 应被抬回 1

    settings = Settings.from_env(write_csv=False, write_kafka=False)

    assert settings.max_workers >= 1
    assert settings.phase1_max_rounds >= 1
    assert settings.phase2_max_rounds >= 1
    assert settings.use_proxy_pool is True
    assert settings.auto_start_minter is True
    assert settings.pickup_batch_size >= 1
    assert settings.budget_seconds > 0
    assert settings.hard_deadline_grace >= 0


def test_settings_location_limit_toggle(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in KAFKA_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LOCATION_LIMIT", "3")
    assert Settings.from_env(write_csv=False, write_kafka=False).location_limit == 3

    monkeypatch.setenv("LOCATION_LIMIT", "0")
    assert Settings.from_env(write_csv=False, write_kafka=False).location_limit is None
