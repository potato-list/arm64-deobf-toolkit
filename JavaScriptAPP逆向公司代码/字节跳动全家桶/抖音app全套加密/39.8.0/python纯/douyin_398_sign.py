from __future__ import annotations

import base64
import hashlib
import json
import re
import shlex
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


ALGORITHM_HEADER_ORDER = (
    "X-Perseus",
    "X-Medusa",
    "X-Argus",
    "X-Gorgon",
    "X-Helios",
    "X-Ladon",
    "X-Khronos",
)

BASE64_HEADERS = {
    "X-Perseus",
    "X-Medusa",
    "X-Argus",
    "X-Helios",
    "X-Ladon",
}

HEX_HEADERS = {"X-Gorgon"}


class SignatureError(ValueError):
    pass


class PureAlgorithmUnavailableError(NotImplementedError):
    pass


@dataclass(frozen=True)
class SignatureBundle:
    perseus: str
    medusa: str
    argus: str
    gorgon: str
    helios: str
    ladon: str
    khronos: str

    @classmethod
    def from_headers(cls, headers: Mapping[str, str]) -> "SignatureBundle":
        normalized = {key.lower(): value for key, value in headers.items()}
        missing = [name for name in ALGORITHM_HEADER_ORDER if name.lower() not in normalized]
        if missing:
            raise SignatureError(f"缺少算法头: {', '.join(missing)}")
        bundle = cls(
            perseus=normalized["x-perseus"],
            medusa=normalized["x-medusa"],
            argus=normalized["x-argus"],
            gorgon=normalized["x-gorgon"],
            helios=normalized["x-helios"],
            ladon=normalized["x-ladon"],
            khronos=normalized["x-khronos"],
        )
        bundle.validate()
        return bundle

    def as_headers(self) -> OrderedDict[str, str]:
        return OrderedDict(
            (
                ("X-Perseus", self.perseus),
                ("X-Medusa", self.medusa),
                ("X-Argus", self.argus),
                ("X-Gorgon", self.gorgon),
                ("X-Helios", self.helios),
                ("X-Ladon", self.ladon),
                ("X-Khronos", self.khronos),
            )
        )

    def validate(self) -> None:
        for name, value in self.as_headers().items():
            if not value:
                raise SignatureError(f"{name} 不能为空")
            if "\r" in value or "\n" in value:
                raise SignatureError(f"{name} 中不能包含换行")

        if not self.khronos.isdigit():
            raise SignatureError("X-Khronos 必须为十进制秒级时间戳")
        if len(self.khronos) < 10:
            raise SignatureError("X-Khronos 长度异常")
        if not re.fullmatch(r"[0-9a-fA-F]+", self.gorgon):
            raise SignatureError("X-Gorgon 必须为十六进制字符串")
        if len(self.gorgon) % 2:
            raise SignatureError("X-Gorgon 的十六进制长度必须为偶数")

        for name in BASE64_HEADERS:
            value = self.as_headers()[name]
            try:
                base64.b64decode(value, validate=True)
            except (ValueError, TypeError) as exc:
                raise SignatureError(f"{name} 不是有效 Base64") from exc

    def decoded_lengths(self) -> dict[str, int]:
        lengths: dict[str, int] = {}
        for name, value in self.as_headers().items():
            if name in BASE64_HEADERS:
                lengths[name] = len(base64.b64decode(value, validate=True))
            elif name in HEX_HEADERS:
                lengths[name] = len(bytes.fromhex(value))
            else:
                lengths[name] = len(value.encode("ascii"))
        return lengths


@dataclass(frozen=True)
class CapturedRequest:
    method: str
    url: str
    headers: OrderedDict[str, str]
    body: bytes
    signatures: SignatureBundle

    @property
    def ss_stub(self) -> str | None:
        return find_header(self.headers, "x-ss-stub")

    @property
    def calculated_ss_stub(self) -> str:
        return calculate_ss_stub(self.body)

    def stub_matches_body(self) -> bool:
        return bool(self.ss_stub) and self.ss_stub.upper() == self.calculated_ss_stub

    def validate_timestamps(self) -> dict[str, int | bool | None]:
        query = dict(parse_qsl(urlsplit(self.url).query, keep_blank_values=True))
        ticket = find_header(self.headers, "x-ss-req-ticket")
        khronos = int(self.signatures.khronos)
        ticket_ms = int(ticket) if ticket and ticket.isdigit() else None
        rticket = int(query["_rticket"]) if query.get("_rticket", "").isdigit() else None
        query_ts = int(query["ts"]) if query.get("ts", "").isdigit() else None
        return {
            "khronos": khronos,
            "query_ts": query_ts,
            "request_ticket_ms": ticket_ms,
            "query_rticket_ms": rticket,
            "query_ts_matches_khronos": query_ts == khronos if query_ts is not None else None,
            "ticket_second_matches_khronos": ticket_ms // 1000 == khronos if ticket_ms else None,
        }

    def build_curl(self) -> str:
        lines = [f"curl -X {self.method} {shlex.quote(self.url)}"]
        for key, value in self.headers.items():
            lines.append(f"  -H {shlex.quote(f'{key}: {value}')}")
        if self.body:
            lines.append(f"  --data-raw {shlex.quote(self.body.decode('utf-8'))}")
        lines.append("  --http2")
        return " \\\n".join(lines)


class Douyin398PureSigner:
    """39.8.0 的纯 Python 外壳。

    当前已由运行样本验证的纯算部分包括 Body MD5、请求规范化、算法头
    解析、格式检查和原生 key/value Header 块序列化。六个设备绑定的核心
    密文仍需继续从 libmetasec_ml.so 的运行时虚表方法中还原。
    """

    @staticmethod
    def calculate_ss_stub(body: bytes | str) -> str:
        return calculate_ss_stub(body)

    @staticmethod
    def serialize_native_header_block(headers: Mapping[str, str]) -> bytes:
        return serialize_native_header_block(headers)

    @staticmethod
    def parse_native_header_block(raw: bytes | str) -> OrderedDict[str, str]:
        return parse_native_header_block(raw)

    @staticmethod
    def canonicalize_url(url: str, common_params: Iterable[tuple[str, str]] = ()) -> str:
        parts = urlsplit(url)
        pairs = parse_qsl(parts.query, keep_blank_values=True)
        pairs.extend(common_params)
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(pairs), parts.fragment))

    def sign(
        self,
        *,
        method: str,
        url: str,
        body: bytes | str = b"",
        headers: Mapping[str, str] | None = None,
        timestamp: int | None = None,
    ) -> SignatureBundle:
        del method, url, headers, timestamp
        body_bytes = body.encode("utf-8") if isinstance(body, str) else body
        stub = self.calculate_ss_stub(body_bytes)
        raise PureAlgorithmUnavailableError(
            "目前只能纯算 X-SS-STUB，尚不能诚实地生成 39.8.0 六个设备绑定密文。"
            f"当前 Body 的 X-SS-STUB={stub}。需要继续捕获 0x2DE6B4 的实际 X9 目标、"
            "目标方法输入缓冲区及 unk_465EA8 写入链后，才能完成一比一实现。"
        )


def calculate_ss_stub(body: bytes | str) -> str:
    body_bytes = body.encode("utf-8") if isinstance(body, str) else body
    return hashlib.md5(body_bytes).hexdigest().upper()


def find_header(headers: Mapping[str, str], name: str) -> str | None:
    target = name.lower()
    for key, value in headers.items():
        if key.lower() == target:
            return value
    return None


def serialize_native_header_block(headers: Mapping[str, str]) -> bytes:
    chunks: list[bytes] = []
    for key, value in headers.items():
        chunks.extend((key.encode("utf-8"), b"\r\n", value.encode("utf-8"), b"\r\n"))
    return b"".join(chunks)


def parse_native_header_block(raw: bytes | str) -> OrderedDict[str, str]:
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    parts = text.split("\r\n")
    if parts and parts[-1] == "":
        parts.pop()
    if len(parts) % 2:
        raise SignatureError("原生 Header 块不是完整的 key/value 对")
    return OrderedDict((parts[index], parts[index + 1]) for index in range(0, len(parts), 2))


def _join_shell_continuations(text: str) -> str:
    return re.sub(r"\\\s*\r?\n\s*", " ", text)


def parse_curl_capture(text: str) -> CapturedRequest:
    match = re.search(r"curl\s+-X\s+(GET|POST|PUT|PATCH|DELETE)\s+'([^']+)'", text, re.I)
    if not match:
        raise SignatureError("没有在文本中找到 cURL 请求起始行")

    method = match.group(1).upper()
    url = match.group(2)
    headers: OrderedDict[str, str] = OrderedDict()
    joined = _join_shell_continuations(text)

    for raw_header in re.findall(r"-H\s+'((?:'\\''|[^'])*)'", joined):
        header = raw_header.replace("'\\''", "'")
        if ":" not in header:
            headers[header.strip()] = ""
            continue
        key, value = header.split(":", 1)
        headers[key.strip()] = value.strip()

    body_match = re.search(r"--data-raw\s+'((?:'\\''|[^'])*)'", joined)
    body = b""
    if body_match:
        body = body_match.group(1).replace("'\\''", "'").encode("utf-8")

    signatures = SignatureBundle.from_headers(headers)
    return CapturedRequest(method=method, url=url, headers=headers, body=body, signatures=signatures)


def parse_capture_file(path: str | Path) -> CapturedRequest:
    return parse_curl_capture(Path(path).read_text(encoding="utf-8"))


def build_report(capture: CapturedRequest) -> dict[str, object]:
    return {
        "method": capture.method,
        "url": capture.url,
        "body_length": len(capture.body),
        "captured_ss_stub": capture.ss_stub,
        "calculated_ss_stub": capture.calculated_ss_stub,
        "ss_stub_matches_body": capture.stub_matches_body(),
        "signature_lengths": capture.signatures.decoded_lengths(),
        "timestamps": capture.validate_timestamps(),
    }


def print_report(capture: CapturedRequest) -> None:
    print(json.dumps(build_report(capture), ensure_ascii=False, indent=2))
