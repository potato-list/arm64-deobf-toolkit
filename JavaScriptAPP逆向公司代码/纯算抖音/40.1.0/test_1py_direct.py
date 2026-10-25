# -*- coding: utf-8 -*-
"""决定性对照实验: 直接调用 正式.py 作者生产链路的 query_account (直连, 同设备数据)。
若作者链路也返回 error_code 7, 则说明问题在设备/IP 风控层, 而非签名算法。"""
import importlib
import io
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
# 正式.py 顶层 import tg_signer, 当前精简版 bd_ticket_guard.py 无此导出;
# query_account 链路不使用 ticket-guard, 补占位属性让导入通过
import bd_ticket_guard as _bd
if not hasattr(_bd, "tg_signer"):
    _bd.tg_signer = None

mod = importlib.import_module("1")

devices, dev = mod.build_device_from_data(mod.MANUAL_DEVICE_DATA)
devices, dev = mod.normalize_app_version(devices, dev)

print("[*] 调用 正式.py 生产 query_account (直连, 无代理)...")
result = mod.query_account(
    devices,
    dev,
    mobile="13797321993",
    area_code="86",
    proxys=None,
    request_shape="android",
)
print("[=] 正式.py 直连结果:", result)

