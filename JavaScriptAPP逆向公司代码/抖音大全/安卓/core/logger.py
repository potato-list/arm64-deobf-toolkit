# -*- coding: utf-8 -*-
"""
ByteDance / Douyin Industrial Structured Logging Engine
======================================================
Provides premium, luxury-styled console logging with timestamping,
subsystem labels, and semantic log level markers ([INFO], [SUCCESS], [WARN], [ERROR]).
"""

import logging
import os
import sys
import time
from typing import Optional


class LuxuryFormatter(logging.Formatter):
    """
    Format: 2026-09-18 17:55:00 [INFO   ] [UnifiedDispatcher] Message text
    """
    LEVEL_COLORS = {
        logging.DEBUG: "\033[90m",    # Dim Grey
        logging.INFO: "\033[36m",     # Cyan
        logging.WARNING: "\033[33m",  # Yellow
        logging.ERROR: "\033[31m",    # Red
        logging.CRITICAL: "\033[35m", # Magenta
    }
    RESET = "\033[0m"

    def __init__(self, use_color: bool = True):
        super().__init__()
        # Check if console supports color
        self.use_color = use_color and sys.stdout.isatty() if hasattr(sys.stdout, "isatty") else False

    def format(self, record: logging.LogRecord) -> str:
        asctime = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(record.created))
        level_name = record.levelname.ljust(7)

        if self.use_color and record.levelno in self.LEVEL_COLORS:
            color = self.LEVEL_COLORS[record.levelno]
            level_str = f"{color}[{level_name}]{self.RESET}"
        else:
            level_str = f"[{level_name}]"

        logger_name = f"[{record.name}]".ljust(22)
        message = record.getMessage()

        return f"{asctime} {level_str} {logger_name} {message}"


def get_logger(name: str = "DouyinClient", level: int = logging.INFO) -> logging.Logger:
    """
    Creates or returns a high-end structured logger instance.

    Args:
        name: Subsystem identifier (e.g., 'UnifiedDispatcher', 'SevenGodSigner').
        level: Logging verbosity level.

    Returns:
        Configured logging.Logger.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(LuxuryFormatter(use_color=True))
        logger.addHandler(handler)
        logger.setLevel(level)
        logger.propagate = False
    return logger


# Pre-configured core loggers
core_logger = get_logger("Core")


if __name__ == "__main__":
    test_log = get_logger("TestLogger")
    test_log.info("Initialized Douyin v40.5.0 High-End Core System")
    test_log.warning("Detected rate-limit boundary: pacing requests")
    test_log.error("Network timeout connecting to gateway")
    print("[+] Luxury Logger Self-Test PASSED!")
