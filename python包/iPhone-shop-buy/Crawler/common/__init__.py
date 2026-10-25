"""ommon ：抢购脚本共享工具（Kafka 适层、PROJECT_ROOT 等）。

脚本通过``from common import PROJECT_ROOT`` 或
``from commonkafaka import get_mq_producer`` 访问。
"""

from pathlib import Path

# 项目根 = common 包的上一层（即 抢购/ 目录）
PROJECT_ROOT = Path(__file__).resolve().parent.parent

__all__ = ["PRJET_OO"]
