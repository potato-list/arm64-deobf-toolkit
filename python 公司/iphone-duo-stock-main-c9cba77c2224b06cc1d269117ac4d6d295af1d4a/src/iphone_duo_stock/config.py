from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_env_file(path: Path = PROJECT_ROOT / ".env") -> None:
    """加载本地 .env，但不覆盖已经显式设置的环境变量。"""
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("'").strip('"'))


def env_str(name: str, default: str = "") -> str:
    value = os.getenv(name)
    return value.strip() if value and value.strip() else default


def env_int(name: str, default: int) -> int:
    try:
        return int(env_str(name, str(default)))
    except ValueError:
        return default


def env_float(name: str, default: float) -> float:
    try:
        return float(env_str(name, str(default)))
    except ValueError:
        return default


def env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_series(name: str, default: str) -> tuple[str, ...]:
    """解析逗号分隔的系列 slug 列表，例如 `iphone-duo,iphone-18-pro`。"""
    raw = env_str(name, default)
    items = tuple(dict.fromkeys(part.strip() for part in raw.split(",") if part.strip()))
    return items or (default.strip(),)


def env_regions(name: str, default: str) -> tuple[str, ...]:
    """解析逗号分隔的地区码列表（``TARGET_REGIONS=HK`` / ``CN,HK``）。

    ★ 必须在 :meth:`Settings.from_env` 里调用，**不能**放模块级：``config`` 先于
      ``engine.proxy_pool`` 被导入，而 ``.env`` 是 proxy_pool 导入时才灌进
      ``os.environ`` 的 —— 模块级读取永远看不到 ``.env`` 的值。
    未知地区码直接丢弃（拼错就回落到全量，避免静默采不到任何数据）。
    """
    raw = env_str(name, default)
    items = tuple(
        dict.fromkeys(part.strip().upper() for part in raw.split(",") if part.strip())
    )
    known = tuple(code for code in items if code in REGIONS)
    return known or tuple(REGIONS)


@dataclass(frozen=True)
class CsvSettings:
    """本地 CSV 落库配置：四张表就是 ``directory`` 下的四个同名 ``.csv`` 文件。"""

    directory: Path

    @classmethod
    def from_env(cls) -> "CsvSettings":
        path = Path(env_str("CSV_DATA_DIR", "data")).expanduser()
        # 相对路径一律按项目根解析：常驻进程可能从任意 cwd 启动，落库目录不能跟着漂。
        return cls(directory=path if path.is_absolute() else PROJECT_ROOT / path)


@dataclass(frozen=True)
class KafkaSettings:
    bootstrap_servers: str
    username: str
    password: str
    security_protocol: str
    sasl_mechanism: str
    client_id: str
    ssl_ca_location: str
    topic: str
    ttl_seconds: int
    flush_timeout_seconds: float

    @classmethod
    def from_env(cls) -> "KafkaSettings":
        bootstrap_servers = env_str("KAFKA_BOOTSTRAP_SERVERS")
        if not bootstrap_servers:
            raise ValueError("缺少 KAFKA_BOOTSTRAP_SERVERS")
        return cls(
            bootstrap_servers=bootstrap_servers,
            username=env_str("KAFKA_USERNAME"),
            # 密码不做 strip，真实密码可能以空格结尾。
            password=os.getenv("KAFKA_PASSWORD", ""),
            security_protocol=env_str("KAFKA_SECURITY_PROTOCOL"),
            sasl_mechanism=env_str("KAFKA_SASL_MECHANISM", "PLAIN"),
            client_id=env_str("KAFKA_CLIENT_ID", "iphone-duo-stock"),
            ssl_ca_location=env_str("KAFKA_SSL_CA_LOCATION"),
            topic=env_str("KAFKA_TOPIC", "stock-report"),
            ttl_seconds=env_int("KAFKA_TTL_SECONDS", 180),
            flush_timeout_seconds=env_float("KAFKA_FLUSH_TIMEOUT_SECONDS", 30.0),
        )


# 部分系列没有独立购买页，SKU 挂在同代机型的页面里。
SERIES_PAGE_SLUG = {"iphone-18-pro-max": "iphone-18-pro"}


def page_slug(series: str) -> str:
    """返回系列对应的购买页路径片段。"""
    return SERIES_PAGE_SLUG.get(series, series)


@dataclass(frozen=True)
class Region:
    """地区配置，字段与参考实现 `list_正式.py` 的 REGIONS 一一对应。"""

    code: str
    base_url: str
    path_prefix: str
    sku_suffix: str
    locale: str
    timezone_id: str
    accept_language: str
    locations: tuple[str, ...]
    display_location: str
    # HK 只能用 ua_class="s"（Safari 系）的票：桌面 Chrome 票在 apple.com 国际站恒 541。
    ua_class: str | None = None
    # 是否允许直连（参考实现已把 HK 的 no_proxy 撤销：CN / HK 都走代理池）。
    no_proxy: bool = False
    headers: tuple[tuple[str, str], ...] = ()

    @property
    def buy_path(self) -> str:
        return f"{self.path_prefix}/shop/buy-iphone"

    @property
    def api_path(self) -> str:
        return f"{self.path_prefix}/shop/fulfillment-messages"

    @property
    def summary_path(self) -> str:
        return f"{self.path_prefix}/shop/updateSummary"

    @property
    def entrance_url(self) -> str:
        return f"{self.base_url}{self.buy_path}"

    @property
    def fulfillment_url(self) -> str:
        return f"{self.base_url}{self.api_path}"

    @property
    def summary_url(self) -> str:
        return f"{self.base_url}{self.summary_path}"

    @property
    def cookie_domain(self) -> str:
        # 与参考实现一致：cookie 域按 path_prefix 判定，绝不能跨域复用 session。
        return ".apple.com" if "hk" in self.path_prefix else ".apple.com.cn"

    def header_items(self) -> dict[str, str]:
        return dict(self.headers)

    def product_url(self, series: str) -> str:
        return f"{self.entrance_url}/{page_slug(series)}"

    def query_address(self, location: str) -> str:
        """HK 商圈前拼「香港」，与 CN 的「省 市 区」格式对齐。"""
        return f"香港 {location}" if self.code == "HK" else location


CN_LOCATIONS = (
    # ★ 2026-10-24 情况演变：机型收敛为 iphone-duo，CN 门店只需这 8 个定位锚点。
    #   这 8 个锚点（Apple 地理编码 complete=true）并集覆盖 25 家直营店（见 CN_DUO_STORES）：
    #   Apple 每个锚点会连带返回临近城市的门店（如「宝安区」锚点带回广州珠江新城/天环广场）。
    #   锚点字符串逐字取自线上 complete=true 的定位结果，不能改写（"广西壮族自治区" 不能简写成 "广西"）。
    "广东 深圳 宝安区",
    "广西壮族自治区 南宁 青秀区",
    "河南 郑州 金水区",
    "湖北 武汉 江岸区",
    "湖南 长沙 天心区",
    "江苏 南京 玄武区",
    "江苏 无锡 梁溪区",
    "江苏 苏州 姑苏区",
)

HK_LOCATIONS = ("中環", "銅鑼灣", "九龍塘", "尖沙咀", "沙田")

# =========================================================
# iphone-duo 门店覆盖清单（仅用于「跑完核验是否拿全」，不参与采集调度）
#   CN：上面 8 个锚点并集返回的 25 家直营店；HK：5 个锚点并集返回的 6 家直营店。
#   storeNumber → storeName 逐条取自线上 complete=true 结果 / 参考实现产出。
# =========================================================
CN_DUO_STORES: dict[str, str] = {
    "R359": "南京东路", "R389": "浦东", "R390": "香港广场", "R401": "上海环贸 iapm",
    "R471": "西湖", "R484": "深圳益田假日广场", "R493": "新街口", "R532": "杭州万象城",
    "R571": "南宁万象城", "R572": "郑州万象城", "R574": "无锡恒隆广场", "R575": "武汉",
    "R577": "天环广场", "R581": "五角场", "R617": "长沙", "R639": "珠江新城",
    "R643": "虹悦城", "R678": "静安", "R683": "环球港", "R688": "苏州",
    "R703": "玄武湖", "R705": "七宝", "R761": "深圳万象城", "R765": "合肥万象城",
    "R793": "前海壹方城",
}

HK_DUO_STORES: dict[str, str] = {
    "R409": "Causeway Bay", "R428": "ifc mall", "R485": "Festival Walk",
    "R499": "Canton Road", "R610": "New Town Plaza", "R673": "apm Hong Kong",
}

# 每个地区应覆盖的门店集合（核验用）
DUO_STORES_BY_REGION: dict[str, dict[str, str]] = {
    "CN": CN_DUO_STORES,
    "HK": HK_DUO_STORES,
}

REGIONS: dict[str, Region] = {
    "CN": Region(
        code="CN",
        base_url="https://www.apple.com.cn",
        path_prefix="",
        sku_suffix="CH/A",
        locale="zh-CN",
        timezone_id="Asia/Shanghai",
        accept_language="zh-CN,zh-Hans;q=0.9",
        locations=CN_LOCATIONS,
        display_location="全国直营店",
    ),
    "HK": Region(
        code="HK",
        base_url="https://www.apple.com",
        path_prefix="/hk-zh",
        sku_suffix="ZA/A",
        locale="zh-HK",
        timezone_id="Asia/Hong_Kong",
        accept_language="zh-CN,zh-Hans;q=0.9",
        locations=HK_LOCATIONS,
        display_location="香港全域直营店",
        ua_class="s",
    ),
}


@dataclass(frozen=True)
class Settings:
    csv: CsvSettings | None
    kafka: KafkaSettings | None
    budget_seconds: float
    target_series: tuple[str, ...]
    # ---- 反封控引擎 ----
    max_workers: int
    use_proxy_pool: bool
    auto_start_minter: bool
    minter_warmup_timeout: float
    minter_warmup_min_tickets: int
    minter_storefront_mix: str
    minter_concurrency: int
    minter_target: int
    proxy_acquire_timeout: float
    proxy_wait_interval: float
    proxy_wait_max: int
    # ---- 请求形态与缓存 ----
    pickup_batch_size: int
    request_timeout: float
    discovery_retries: int
    sku_cache_ttl: float
    summary_cache_ttl: float
    phase1_max_rounds: int
    phase2_max_rounds: int
    hard_deadline_grace: float
    # ---- 运行控制 ----
    location_limit: int | None
    feishu_webhook_url: str
    feishu_timeout_ms: int
    write_csv: bool
    write_kafka: bool
    dry_run: bool
    # 本轮要采的地区码（``TARGET_REGIONS``）；REGIONS 始终是全量目录，这里才是开关。
    target_regions: tuple[str, ...] = tuple(REGIONS)
    kafka_error: str = ""

    @classmethod
    def from_env(
        cls,
        *,
        write_csv: bool = True,
        write_kafka: bool = True,
        dry_run: bool = False,
    ) -> "Settings":
        load_env_file()
        raw_location_limit = env_int("LOCATION_LIMIT", 0)
        target_regions = env_regions("TARGET_REGIONS", ",".join(REGIONS))
        kafka: KafkaSettings | None = None
        kafka_error = ""
        if write_kafka and not dry_run:
            try:
                kafka = KafkaSettings.from_env()
            except ValueError as exc:
                kafka_error = str(exc)
        return cls(
            csv=None if dry_run or not write_csv else CsvSettings.from_env(),
            kafka=kafka,
            budget_seconds=env_float("BUDGET_SECONDS", 600.0),
            target_series=env_series(
                "TARGET_SERIES", "iphone-duo,iphone-18-pro,iphone-18-pro-max"
            ),
            max_workers=max(1, env_int("CRAWLER_MAX_WORKERS", 64)),
            use_proxy_pool=env_bool("CRAWLER_USE_PROXY_POOL", True),
            auto_start_minter=env_bool("CRAWLER_AUTO_START_MINTER", True),
            minter_warmup_timeout=env_float("CRAWLER_MINTER_WARMUP_TIMEOUT", 240.0),
            minter_warmup_min_tickets=max(0, env_int("CRAWLER_MINTER_WARMUP_MIN_TICKETS", 4)),
            minter_storefront_mix=env_str(
                "COOKIE_MINTER_STOREFRONT_MIX", "CN=0.85,HK=0.15"
            ),
            minter_concurrency=max(1, env_int("COOKIE_MINT_CONCURRENCY", 6)),
            minter_target=max(1, env_int("COOKIE_POOL_TARGET", 24)),
            proxy_acquire_timeout=env_float("CRAWLER_PROXY_TIMEOUT", 6.0),
            proxy_wait_interval=env_float("CRAWLER_PROXY_WAIT_INTERVAL", 0.5),
            proxy_wait_max=max(1, env_int("CRAWLER_PROXY_WAIT_MAX", 12)),
            # 20 是「正确性硬上限」：Apple 只回答 parts.0..parts.19，超出部分被静默丢弃。
            pickup_batch_size=max(1, env_int("PICKUP_BATCH_SIZE", 20)),
            request_timeout=env_float("CRAWLER_REQUEST_TIMEOUT", 15.0),
            discovery_retries=max(1, env_int("CRAWLER_DISCOVERY_RETRIES", 3)),
            sku_cache_ttl=env_float("CRAWLER_SKU_CACHE_TTL", 1800.0),
            summary_cache_ttl=env_float("CRAWLER_SUMMARY_CACHE_TTL", 1800.0),
            phase1_max_rounds=max(1, env_int("CRAWLER_PHASE1_MAX_ROUNDS", 4)),
            phase2_max_rounds=max(1, env_int("CRAWLER_PHASE2_MAX_ROUNDS", 8)),
            hard_deadline_grace=env_float("CRAWLER_HARD_DEADLINE_GRACE", 900.0),
            location_limit=raw_location_limit if raw_location_limit > 0 else None,
            feishu_webhook_url=env_str("FEISHU_WEBHOOK_URL"),
            feishu_timeout_ms=env_int("FEISHU_TIMEOUT_MS", 5000),
            write_csv=write_csv,
            write_kafka=write_kafka,
            dry_run=dry_run,
            target_regions=target_regions,
            kafka_error=kafka_error,
        )
