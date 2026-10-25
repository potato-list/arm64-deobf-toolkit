from __future__ import annotations

import argparse
from pathlib import Path

from douyin_398_sign import (
    Douyin398PureSigner,
    PureAlgorithmUnavailableError,
    parse_capture_file,
    print_report,
)


DEFAULT_CAPTURE = Path(r"C:\Users\Administrator\.cursor\projects\e\terminals\12.txt")


def main() -> None:
    parser = argparse.ArgumentParser(description="解析并校验抖音 39.8.0 原生签名输出")
    parser.add_argument(
        "capture",
        nargs="?",
        type=Path,
        default=DEFAULT_CAPTURE,
        help="包含 Frida cURL 输出的 UTF-8 文本文件",
    )
    parser.add_argument(
        "--show-curl",
        action="store_true",
        help="重新打印解析后的 cURL",
    )
    parser.add_argument(
        "--try-pure-sign",
        action="store_true",
        help="调用当前纯算入口，明确显示仍缺少的原生核心环节",
    )
    args = parser.parse_args()

    capture = parse_capture_file(args.capture)
    print_report(capture)

    if args.show_curl:
        print("\n" + capture.build_curl())

    if args.try_pure_sign:
        signer = Douyin398PureSigner()
        try:
            signer.sign(
                method=capture.method,
                url=capture.url,
                body=capture.body,
                headers=capture.headers,
                timestamp=int(capture.signatures.khronos),
            )
        except PureAlgorithmUnavailableError as exc:
            print(f"\n纯算状态: {exc}")


if __name__ == "__main__":
    main()
