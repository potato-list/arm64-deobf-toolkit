#!/usr/bin/env python3
"""抖音 38.8.0 六神纯算入口（转发到 data/douyin_sign_pure.py）。"""

from __future__ import annotations

import os
import sys

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "data"))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from douyin_sign_pure import (  # noqa: E402
    SignProfile,
    SignRequest,
    build_demo_request,
    main,
    merge_headers,
    sign_six,
)

if __name__ == "__main__":
    main()
