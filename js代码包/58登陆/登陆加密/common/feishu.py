"""飞书群机器人推送薄适配层：委托 feishu-bots，webhook 地址从 common/.env 读取。

爬虫脚本统一使用 ``from common.feishu import get_feishu_bot``。

feishu-bots 是团队共用的 pip 包，刻意不内置任何机器人地址，也不自己去磁盘上翻 ``.env``；
「地址从哪读」是应用层的选择。本模块按项目约定读 ``common/.env`` 的
``FEISHU_WEBHOOK_URL`` / ``FEISHU_WEBHOOK_SECRET`` / ``FEISHU_AT_USER_IDS`` 并显式注入 SDK。

签名、重试（默认 3 次、间隔递增）、结果收敛全部由 SDK 提供。默认失败**不抛异常**
（告警不能把主流程带崩），靠 ``bool(result)`` 判断成败。

用法:
    from common.feishu import get_feishu_bot

    bot = get_feishu_bot()                      # 默认已带上 .env 里的@人
    bot.send_info("抓取完成", "共 128 条 SKU 有货")
    bot.send_error("抓取失败", "退出码 1", at_all=True)
    bot.send_text("不@任何人", at_open_ids=[])   # 单次调用覆盖默认@人

    # 发往别的群时显式传地址，不必改 .env
    build_feishu_bot("https://open.feishu.cn/open-apis/bot/v2/hook/yyyy").send_text("hi")
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from feishu_bots import FeishuBot

__all__ = [
    "FEISHU_AT_USER_IDS",
    "FEISHU_WEBHOOK_SECRET",
    "FEISHU_WEBHOOK_URL",
    "build_feishu_bot",
    "get_feishu_bot",
]


ENV_PATH = Path(__file__).parent / ".env"


# =========================================================
# 飞书机器人配置（从 common/.env 读取）
# ★ 换群只动 .env 的 FEISHU_WEBHOOK_URL，不必碰代码
# =========================================================
def _load_env(path: Path) -> dict[str, str]:
    cfg: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        # 跳过空行、#注释行；匹配包含=的行
        if line and not line.startswith("#") and "=" in line:
            # maxsplit=1，避免 value 内带等号拆分失败
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip()
    return cfg


_env = _load_env(ENV_PATH)

#: 自定义机器人 webhook 完整地址；缺失时 build_feishu_bot() 会抛 FeishuConfigError
FEISHU_WEBHOOK_URL = _env.get("FEISHU_WEBHOOK_URL", "")
#: 机器人「安全设置 → 签名校验」的密钥；没开签名校验则为空
FEISHU_WEBHOOK_SECRET = _env.get("FEISHU_WEBHOOK_SECRET", "")
#: 每条消息默认@的人（User ID / open_id，逗号分隔）；空表示不@，单次调用可覆盖
FEISHU_AT_USER_IDS = _env.get("FEISHU_AT_USER_IDS", "")


_bot: FeishuBot | None = None


def build_feishu_bot(
    webhook_url: str | None = None,
    secret: str | None = None,
    **kwargs: Any,
) -> FeishuBot:
    """组装注入 SDK 的机器人：显式传参优先，缺省回退 common/.env。

    :param webhook_url: 目标群的 webhook 地址，缺省用 :data:`FEISHU_WEBHOOK_URL`。
        两处都为空时由 SDK 抛 FeishuConfigError。
    :param secret: 签名校验密钥，缺省用 :data:`FEISHU_WEBHOOK_SECRET`；空表示不签名。
    :param kwargs: 透传给 :class:`~feishu_bots.FeishuBot`，如 ``timeout`` / ``max_retries`` /
        ``at_open_ids`` / ``at_all`` / ``raise_on_error``。未显式给 ``at_open_ids`` 时
        用 :data:`FEISHU_AT_USER_IDS` 作默认@人。
    """
    kwargs.setdefault("at_open_ids", FEISHU_AT_USER_IDS or None)
    return FeishuBot(
        webhook_url or FEISHU_WEBHOOK_URL or None,
        secret if secret is not None else FEISHU_WEBHOOK_SECRET or None,
        **kwargs,
    )


def get_feishu_bot(**kwargs: Any) -> FeishuBot:
    """返回共享的 FeishuBot 单例（复用同一个连接池）。

    :param kwargs: 仅在首次创建时生效，透传给 :func:`build_feishu_bot`；
        单例已建好时被忽略——要发往别的群或改参数请自行调 :func:`build_feishu_bot`。
    """
    global _bot
    if _bot is None:
        _bot = build_feishu_bot(**kwargs)
    return _bot
