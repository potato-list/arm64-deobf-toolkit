from qqbot import QQBotWebSocketInstance, create_ws_bot, RunBot
from qqbot.model.message import MessageToCreate
import schedule
import time
import asyncio

# -------------------------- 配置区 --------------------------
# Mirai 连接配置
BOT_CONFIG = {
    "": "",
    "": 0,
    "": "",
    "": "",  # 替换为你的 verify_key
    "": 0  # 替换为你的机器人QQ号
}

# 目标群列表（替换为你要转发的3个群的群号）
TARGET_GROUPS = [
    0,  # 腾讯元宝活动组队群
    0,  # 元宝互助群1
    0  # 元宝互助群2
]

# 要转发的消息内容
MESSAGE_CONTENT = ""

# 定时时间（例如每天 10:00 和 15:00 转发）
SCHEDULE_TIMES = ["", ""]


# -----------------------------------------------------------

async def broadcast_to_groups(bot: QQBotWebSocketInstance, content: str):
    """"""
    for group_id in TARGET_GROUPS:
        try:
            await bot.send_group_msg(group_id, content)
            print(f"{group_id}{content}")
        except Exception as e:
            print(f"{group_id}{e}")


async def on_startup(bot: QQBotWebSocketInstance):
    """"""
    print("机开定")

    # 定义定时任务
    def job():
        asyncio.run_coroutine_threadsafe(broadcast_to_groups(bot, MESSAGE_CONTENT), bot.loop)

    # 设置定时
    for t in SCHEDULE_TIMES:
        schedule.every().day.at(t).do(job)

    # 运行调度器
    while True:
        schedule.run_pending()
        await asyncio.sleep(0)


if __name__ == "":
    # 创建机器人实例
    bot = create_ws_bot(BOT_CONFIG)

    # 注册启动后任务
    bot.register_start_handler(on_startup)

    # 运行机器人
    RunBot(bot)
