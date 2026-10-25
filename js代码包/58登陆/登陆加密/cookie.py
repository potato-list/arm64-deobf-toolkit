from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _load_env_file(path: Path = PROJECT_ROOT / ".env") -> None:
    """极简 .env 解析：只处理 KEY=VALUE 与 # 注释，不覆盖已存在的真实环境变量。

    python-dotenv 未安装，company_mq_sdk.load_env_file() 会因 ImportError 返回 None，
    故此处自实现；真实环境变量优先，便于容器/systemd 注入覆盖 .env。
    """
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


# 必须在任何 os.getenv 之前执行，否则 .env 里的值永远读不到。
_load_env_file()


COOKIE_PATH = PROJECT_ROOT / "apple_cookie.txt"
MINI_COOKIE_PATH = PROJECT_ROOT / "mini_cookie.txt"
DEFAULT_CSV_PATH = PROJECT_ROOT / "stock_poll.csv"
MINI_DEFAULT_CSV_PATH = PROJECT_ROOT / "mini_stock_poll.csv"
WEB_ALERT_CSV_PATH = PROJECT_ROOT / "web_stock_available.csv"
MINI_ALERT_CSV_PATH = PROJECT_ROOT / "mini_stock_available.csv"
WEB_ALERT_STATE_PATH = PROJECT_ROOT / "web_alert_state.json"
MINI_ALERT_STATE_PATH = PROJECT_ROOT / "mini_alert_state.json"
STORE_MAP_PATH = PROJECT_ROOT / "region_stores_all16.json"

BASE_URL = "https://www.apple.com.cn/shop/fulfillment-messages"
PRODUCT_URL = "https://www.apple.com.cn/shop/buy-iphone/iphone-duo"
FEISHU_WEBHOOK_URL = os.getenv(
    "FEISHU_WEBHOOK_URL",
    "https://open.feishu.cn/open-apis/bot/v2/hook/f86c2e31-4095-42c4-b2af-25ffa81e2db9",
)
FEISHU_TIMEOUT = float(os.getenv("FEISHU_TIMEOUT_MS", "10000")) / 1000
MINI_BASE_URL = (
    "https://web.mmap.apple.com/26.07.0-MAIN/"
    "miniprogram-merch/p/wechat/product-locator/quotes"
)
MINI_REFERER = (
    "https://web.mmap.apple.com/26.07.0-MAIN/"
    "miniprogram-merch/p/wechat/pdp/MK2P4CH/A"
)
MINI_X_CID = "37bf75eb-ec22-4d3e-84bd-87385e50b31b"
MINI_USER_AGENT = (
    "Mozilla/5.0 (Phone; OpenHarmony 6.1) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36 "
    "ArkWeb/6.0.0.46SP3 Mobile miniProgram/wxbc25a7df24ae0e6a "
    "MicroMessenger/8.0.22.39(0xf3801627) Weixin NetType/WIFI "
    "Language/zh_CN MMWEBID/4163 MMWEBSDK/202609080003 XWEB/1320235"
)
MINI_STORE_CHUNK_SIZE = 12

DEFAULT_REQUEST_GAP = 0.0
DEFAULT_BATCH_SIZE = 8
DEFAULT_BATCH_PAUSE = 0.1
DEFAULT_ROUND_INTERVAL = 20.0
DEFAULT_TIMEOUT = 20.0
BAN_STATUSES = frozenset({403, 429, 541})
X_AOS_UI_FETCH_CALL = "ivzbbrwk7u-mvlxisfy"

# 本项目只采集 iPhone Duo 系列（models.SKUS 的 8 个 partNumber），不实现多系列发现。
SERIES_IPHONE_DUO = "iphone-duo"
SHANGHAI = ZoneInfo("Asia/Shanghai")

REGIONS = (
    "北京 北京 东城区",
    "上海 上海 黄浦区",
    "天津 天津 和平区",
    "重庆 重庆 渝中区",
    "安徽 合肥 蜀山区",
    "福建 福州 鼓楼区",
    "福建 厦门 思明区",
    "广东 广州 天河区",
    "广东 深圳 宝安区",
    "广西壮族自治区 南宁 青秀区",
    "河南 郑州 金水区",
    "湖北 武汉 江岸区",
    "湖南 长沙 天心区",
    "江苏 南京 玄武区",
    "江苏 无锡 梁溪区",
    "江苏 苏州 姑苏区",
)
WEB_REGIONS = REGIONS[:8]
MINI_REGIONS = REGIONS[8:]


def load_cookie() -> str:
    cookie = os.getenv("APPLE_COOKIE", "").strip()
    if cookie:
        return cookie
    if COOKIE_PATH.exists():
        cookie = COOKIE_PATH.read_text(encoding="utf-8").strip()
    if not cookie:
        raise SystemExit("缺少 Cookie：请设置 APPLE_COOKIE 或创建 apple_cookie.txt")
    return cookie


def load_mini_cookie() -> str:
    cookie = os.getenv("APPLE_MINI_COOKIE", "").strip()
    if cookie:
        return cookie
    if MINI_COOKIE_PATH.exists():
        cookie = MINI_COOKIE_PATH.read_text(encoding="utf-8").strip()
    if not cookie:
        raise SystemExit("缺少小程序 Cookie：请设置 APPLE_MINI_COOKIE 或创建 mini_cookie.txt")
    return cookie


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class MongoSettings:
    """字段名严格对齐 repository.MongoRepository.connect() 的属性访问。"""

    host: str
    port: int
    username: str
    password: str
    database: str
    auth_source: str
    timeout_ms: int


@dataclass(frozen=True)
class KafkaSettings:
    """前 7 个字段供 kafka.build_mq_config()，其余供主流程与 envelope 构建器。"""

    bootstrap_servers: str
    username: str
    password: str
    security_protocol: str
    client_id: str
    sasl_mechanism: str
    ssl_ca_location: str
    topic: str
    flush_timeout: float
    ttl_seconds: int


def load_mongo_settings() -> MongoSettings:
    return MongoSettings(
        host=os.getenv("MONGODB_HOST", "127.0.0.1").strip(),
        port=_env_int("MONGODB_PORT", 27017),
        username=os.getenv("MONGODB_USERNAME", "").strip(),
        password=os.getenv("MONGODB_PASSWORD", "").strip(),
        database=os.getenv("MONGODB_DATABASE", "apple_crawler").strip(),
        auth_source=os.getenv("MONGODB_AUTH_SOURCE", "admin").strip(),
        timeout_ms=_env_int("MONGODB_TIMEOUT_MS", 5000),
    )


def load_kafka_settings() -> KafkaSettings:
    # username / password / security_protocol 留空，交给 MqConfig._coalesce() 兜底。
    return KafkaSettings(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "127.0.0.1:9092").strip(),
        username=os.getenv("KAFKA_USERNAME", "").strip(),
        password=os.getenv("KAFKA_PASSWORD", "").strip(),
        security_protocol=os.getenv("KAFKA_SECURITY_PROTOCOL", "").strip(),
        client_id=os.getenv("KAFKA_CLIENT_ID", "").strip(),
        sasl_mechanism=os.getenv("KAFKA_SASL_MECHANISM", "PLAIN").strip(),
        ssl_ca_location=os.getenv("KAFKA_SSL_CA_LOCATION", "").strip(),
        topic=os.getenv("KAFKA_TOPIC", "stock-report").strip(),
        flush_timeout=_env_float("KAFKA_FLUSH_TIMEOUT_SECONDS", 30.0),
        ttl_seconds=_env_int("KAFKA_TTL_SECONDS", 180),
    )






