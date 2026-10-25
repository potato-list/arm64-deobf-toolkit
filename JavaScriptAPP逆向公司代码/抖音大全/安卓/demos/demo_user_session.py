# -*- coding: utf-8 -*-
"""
Demo: User Authentication & Session Credential Injection
========================================================
Demonstrates how to attach user credentials (sessionid, uid, CSRF tokens)
to upgrade requests to logged-in user state.
"""

import sys
from pathlib import Path

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from client import DouyinClient
from core import UserSession, get_logger

logger = get_logger("DemoUserSession")


def run() -> None:
    logger.info("Initializing client with explicit UserSession credentials...")

    # Method 1: Instantiate UserSession object directly
    session = UserSession(
        session_id="79a5b3c4d5e6f7a8b9c0d1e2f3a4b5c6",
        uid="3966676391429863",
        passport_csrf_token="48d7c6b5a4f3e2d1c0b9a8f7e6d5c4b3"
    )

    client = DouyinClient(device_name="huawei_mate60", user_session=session)

    # Method 2: Update session dynamically on an existing client
    client.set_user_session(
        session_id="99a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4",
        uid="1008611",
        passport_csrf_token="csrf_token_example_123"
    )

    print("\n" + "=" * 70)
    print(">>> 用户登录凭证自动装配与 Cookie 链注入演示 <<<")
    print("=" * 70)
    cookie_header = client.dispatcher.build_cookie_header()
    print("[*] 调度器自动组装的完整 Cookie 链:")
    for item in cookie_header.split("; "):
        print(f"  * {item}")
    print("=" * 70 + "\n")

    # Run signed request with session injected
    logger.info("Dispatching authenticated request to hot search...")
    res = client.get_hot_search()
    if res:
        logger.info("Authenticated request dispatched successfully!")


if __name__ == "__main__":
    run()
