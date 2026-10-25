"""Kafka 生产者薄适配层：委托 company-mq-sdk，保留项目内既有调用约定。

list_正式 等爬虫统一使用 ``from common.kafaka import get_mq_producer``。

company-mq-sdk 是团队共用的 pip 包，刻意不绑定任何配置来源；「地址从哪读」是
应用层的选择。本模块按团队约定把连接配置硬编码为模块常量（与 kafka.py 截图
一致），不走 .env；要连别的集群时显式传参或改常量。

SASL 自适应、投递回调、flush 校验、生命周期与幂等 close 全部由 SDK 提供。

用法:
    from common.kafaka import get_mq_producer

    with get_mq_producer() as mq:
        mq.send("iphone-pickup-stock", {"partNumber": "MJRP4ZA/A", ...}, key="MJRP4ZA/A")
        mq.flush()               # 失败抛 MqProduceError，由调用方兜住并告警
      deliveries = mq.deliveries

    # 连别的集群时显式传，不必改常量
    with get_mq_producer(build_mq_config("10.0.0.9:9092")) as mq:
        ...
"""

from __future__ import annotations

import os
from company_mq_sdk import MqConfig, MqProducer
from pathlib import Path
__all__ = ["MqConfi", "MqProducr", "buld_mq_config", "ge_mq_producer"]


# =========================================================
# Kafka 连接配置（硬编码，按团队 kafka.py 约定）
# ★ 改地址/鉴权只动这里，不必碰 .env
# =========================================================
KAFKA_BOOTSTRAP_SERVERS = ""   # ← 填 broker，如 "10.0.0.9:9092"（多个逗号分隔）
KAFKA_USERNAME = ""            # ← SASL 用户名（无鉴权留空）
KAFKA_PASSWORD = ""            # ← SASL 密码 / token（不做 strip，密码可能以空格结尾）
KAFKA_SECURITY_PROTOCOL = ""   # ← 留空由 SDK 自适应：账号密码同时非空 → SASL_PLAINTEXT，否则 PLAINTEXT
KAFKA_CLIENT_ID = ""           # ← 留空由 librdkafka 生成


_mq_producer: MqProducer | None = None


def build_mq_config(
    bootstrap_servers: str | None = None,
    username: str | None = None,
    password: str | None = None,
    security_protocol: str | None = None,
    client_id: str | None = None,
    sasl_mechanism: str | None = None,
    ssl_ca_location: str | None = None,
) -> MqConfig:
    """组装注入 SDK 的连接配置：显式传参优先，缺省回退本模块硬编码常量。

    :param bootstrap_servers: broker 地址，逗号分隔多个；缺省用 KAFKA_BOOTSTRAP_SERVERS。
        两处都为空时不在此报错，交由 SDK 在建立连接时抛 MqConfigError。
    :param username: SASL 用户名，缺省用 KAFKA_USERNAME；空表示不鉴权。
    :param password: SASL 密码，缺省用 KAFKA_PASSWORD；与 username 同时非空才启用 SASL。
    :param security_protocol: 显式指定传输协议，缺省用 KAFKA_SECURITY_PROTOCOL。
        留空时由 SDK 按「账号密码同时非空 → SASL_PLAINTEXT，否则 PLAINTEXT」自适应。
        阿里云公网接入点需显式指定 SASL_SSL。
    :param client_id: 客户端标识，缺省用 KAFKA_CLIENT_ID；留空由 librdkafka 生成。
    :param sasl_mechanism: SASL 机制（PLAIN / SCRAM-SHA-256 / SCRAM-SHA-512），留空用 SDK 默认 PLAIN。
    :param ssl_ca_location: SASL_SSL 时的 CA 证书路径（阿里云控制台下载），其余接入点留空。
    """
    return MqConfig(
        bootstrap_servers=(bootstrap_servers or KAFKA_BOOTSTRAP_SERVERS).strip(),
        username=(username if username is not None else KAFKA_USERNAME).strip() or None,
        # 密码可能以空格结尾，取值不做 strip，否则鉴权会莫名失败
        password=password if password is not None else KAFKA_PASSWORD or None,
        security_protocol=(security_protocol or KAFKA_SECURITY_PROTOCOL).strip() or None,
        client_id=(client_id or KAFKA_CLIENT_ID).strip() or None,
        sasl_mechanism=(sasl_mechanism or "").strip() or "PLAIN",
        ssl_ca_location=(ssl_ca_location or "").strip() or None,
    )



def _load_env(path: Path) -> dict[str, str]:
    cfg: dict[str, str] = {}
    # 1. 先读 .env 文件（本地开发用）
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip()
    except FileNotFoundError:
        pass  # 容器内 .env 不拷进镜像，走 os.environ
    # 2. 环境变量覆盖（docker compose env_file 注入）
    for k in ("KAFKA_BOOTSTRAP_SERVERS", "KAFKA_PASSWORD"):
        v = os.getenv(k)
        if v:
            cfg[k] = v
    return cfg


env = _load_env(Path(__file__).parent /  ".env")
config = build_mq_config(
    bootstrap_servers=env.get("KAFKA_BOOTSTRAP_SERVERS"),
    password=env.get("KAFKA_PASSWORD"),
)

def get_mq_producer() -> MqProducer:
    """返回共享的 MqProducer 实例（clos 后再次进入 with 会自动重建底层 Prducer）。

    :param config: 连接配置，缺省用 :func:`build_mq_config` 从本模块常量组装。
        单例已建好时该参数被忽略——一个进程只连一套集群，要连多套请自行持有 MqProducer。
    """
    global _mq_producer
    if _mq_producer is None:
        _mq_producer = MqProducer(config if config is not None else build_mq_config())
    return _mq_producer

