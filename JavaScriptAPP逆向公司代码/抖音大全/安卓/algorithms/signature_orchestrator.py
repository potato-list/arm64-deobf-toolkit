# -*- coding: utf-8 -*-
"""
ByteDance / Douyin Seven-God (七神) Signature Orchestrator
=========================================================
Industrial-grade orchestrator that consolidates all 7 ByteDance security signatures:
1. X-Gorgon: 8404 proprietary stream cipher checksum
2. X-Khronos: Real-time Unix timestamp in seconds
3. X-Helios: 34-round non-linear Feistel dynamic hash
4. X-Medusa: Multi-dimensional environment protobuf challenge
5. X-Argus: Cross-platform SDK security certificate
6. X-Ladon: License validation token
7. X-SS-Stub: Uppercase 32-hex MD5 digest of request body

In addition, orchestrates essential distributed tracing headers:
- X-SS-Req-Ticket: High-precision millisecond timestamp
- X-TT-Trace-Id: W3C distributed trace context
- X-TT-DT: Hardware device token
"""

import hashlib
import json
import random
import time
from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional, Tuple, Union
from urllib.parse import unquote, urlencode

try:
    from .xargus_ladon_signer import generate_argus_token, generate_ladon_token
    from .xgorgon_signer import compute_xssstub_md5, encrypt_gorgon_v8404
    from .xhelios_signer import encrypt_helios
    from .xmedusa_signer import encrypt_medusa
except ImportError:
    from xargus_ladon_signer import generate_argus_token, generate_ladon_token
    from xgorgon_signer import compute_xssstub_md5, encrypt_gorgon_v8404
    from xhelios_signer import encrypt_helios
    from xmedusa_signer import encrypt_medusa


@dataclass
class SevenGodSignatures:
    """Strongly typed container for ByteDance 7-God security headers."""
    x_gorgon: str
    x_khronos: str
    x_helios: str
    x_medusa: str
    x_argus: str
    x_ladon: str
    x_ss_stub: str
    x_ss_req_ticket: str
    x_tt_trace_id: str

    def to_headers(self, uppercase_keys: bool = False) -> Dict[str, str]:
        """Converts signatures to HTTP header dictionary."""
        if uppercase_keys:
            hdrs = {
                "X-Gorgon": self.x_gorgon,
                "X-Khronos": self.x_khronos,
                "X-Helios": self.x_helios,
                "X-Medusa": self.x_medusa,
                "X-Argus": self.x_argus,
                "X-Ladon": self.x_ladon,
                "X-SS-Req-Ticket": self.x_ss_req_ticket,
                "X-TT-Trace-Id": self.x_tt_trace_id,
            }
            if self.x_ss_stub:
                hdrs["X-SS-Stub"] = self.x_ss_stub
            return hdrs
        else:
            hdrs = {
                "x-gorgon": self.x_gorgon,
                "x-khronos": self.x_khronos,
                "x-helios": self.x_helios,
                "x-medusa": self.x_medusa,
                "x-argus": self.x_argus,
                "x-ladon": self.x_ladon,
                "x-ss-req-ticket": self.x_ss_req_ticket,
                "x-tt-trace-id": self.x_tt_trace_id,
            }
            if self.x_ss_stub:
                hdrs["x-ss-stub"] = self.x_ss_stub
            return hdrs


def generate_trace_id() -> str:
    """Generates standard ByteDance W3C compliant trace identifier."""
    now_ms = int(time.time() * 1000)
    seed = hex(now_ms & 0xFFFFFFFF)[2:].zfill(8) + "10" + "".join(random.choices("0123456789abcdef", k=16))
    return f"00-{seed}-{seed[:16]}-01"


def normalize_query_string(params: Dict[str, Any]) -> str:
    """
    Sorts dictionary keys alphabetically and encodes to standard URL query format.
    Ensures '+' is replaced with '%20' and '*' is unescaped to match Cronet/TTNet.
    """
    sorted_items = sorted(params.items(), key=lambda x: str(x[0]))
    encoded = urlencode(sorted_items)
    encoded = encoded.replace("+", "%20").replace("%2A", "*")
    return encoded


def sign_seven_gods(
    url: str,
    params: Dict[str, Any],
    device_context: Optional[Dict[str, Any]] = None,
    data: Optional[Union[bytes, str, dict]] = None,
    headers: Optional[Dict[str, str]] = None,
    content_type: str = "application/x-www-form-urlencoded; charset=UTF-8",
    khronos: Optional[int] = None,
    is_registration: bool = False
) -> Dict[str, Any]:
    """
    Unified entry point to generate authentic ByteDance Seven-God signatures.

    Args:
        url: Full URL endpoint.
        params: Query parameters dictionary.
        device_context: Device hardware fingerprint context.
        data: Request body payload (bytes, str, or dict).
        headers: Baseline HTTP headers.
        content_type: Request Content-Type.
        khronos: Optional override timestamp in seconds.
        is_registration: Set True for /service/2/device_register/ to emit clean gateway headers.

    Returns:
        Dictionary containing:
        - 'signed_url': Full URL with normalized query string
        - 'headers': Complete signed HTTP headers
        - 'signatures': Strongly typed SevenGodSignatures object
    """
    if khronos is None:
        khronos = int(time.time())
    now_ms = int(time.time() * 1000)
    req_ticket = str(now_ms)
    trace_id = generate_trace_id()

    dev_ctx = device_context or {}

    # 1. Normalize query parameters
    query_str = normalize_query_string(params)
    base_url = url.split("?")[0]
    signed_url = f"{base_url}?{query_str}" if query_str else base_url

    # 2. X-SS-Stub computation
    body_md5 = compute_xssstub_md5(data=data, data_type=content_type)

    # 3. X-Gorgon (8404)
    xg_rand = random.randint(0, 0xFFFF)
    gorgon = encrypt_gorgon_v8404(
        body=data,
        query=query_str,
        khronos=khronos,
        xg_rand=xg_rand,
        data_type=content_type
    )

    # 4. Device registration gateway uses clean minimal header set
    if is_registration:
        out_headers = dict(headers or {})
        out_headers.update({
            "X-SS-Stub": body_md5,
            "X-Khronos": str(khronos),
            "X-Gorgon": gorgon,
            "X-SS-Req-Ticket": req_ticket,
            "X-TT-Trace-Id": trace_id,
            "Accept-Encoding": "gzip"
        })
        sig_obj = SevenGodSignatures(
            x_gorgon=gorgon,
            x_khronos=str(khronos),
            x_helios="",
            x_medusa="",
            x_argus="",
            x_ladon="",
            x_ss_stub=body_md5,
            x_ss_req_ticket=req_ticket,
            x_tt_trace_id=trace_id
        )
        return {
            "signed_url": signed_url,
            "headers": out_headers,
            "signatures": sig_obj
        }

    # 5. Full 7-God signatures for business endpoints
    helios = encrypt_helios(khronos=khronos, aid=int(dev_ctx.get("aid", 1128)))
    medusa = encrypt_medusa(
        url=signed_url,
        url_params=params,
        device_context=dev_ctx,
        data=data,
        khronos=khronos,
        data_type=content_type
    )
    ladon = generate_ladon_token(khronos=khronos, aid=int(dev_ctx.get("aid", 1128)))
    argus = generate_argus_token(
        query=query_str,
        khronos=khronos,
        body=data if isinstance(data, bytes) else None,
        device_id=str(dev_ctx.get("device_id", "0")),
        aid=int(dev_ctx.get("aid", 1128)),
        version_name=str(dev_ctx.get("version_name", "40.5.0")),
        version_code=int(dev_ctx.get("version_code", 400500)),
        device_type=str(dev_ctx.get("device_type", "HUAWEI Mate 60 Pro")),
        os_version=str(dev_ctx.get("os_version", "12")),
        channel=str(dev_ctx.get("channel", "huawei_1128_64"))
    )

    sig_obj = SevenGodSignatures(
        x_gorgon=gorgon,
        x_khronos=str(khronos),
        x_helios=helios,
        x_medusa=medusa,
        x_argus=argus,
        x_ladon=ladon,
        x_ss_stub=body_md5,
        x_ss_req_ticket=req_ticket,
        x_tt_trace_id=trace_id
    )

    out_headers = dict(headers or {})
    out_headers.update(sig_obj.to_headers(uppercase_keys=False))

    # Inject hardware device token and User-Agent if provided
    if "device_token" in dev_ctx and dev_ctx["device_token"]:
        out_headers["x-tt-dt"] = dev_ctx["device_token"]
    if "user-agent" in dev_ctx and dev_ctx["user-agent"]:
        out_headers["user-agent"] = dev_ctx["user-agent"]

    return {
        "signed_url": signed_url,
        "headers": out_headers,
        "signatures": sig_obj
    }


if __name__ == "__main__":
    t_url = "https://aweme.snssdk.com/aweme/v1/aweme/detail/"
    t_params = {"aweme_id": "7418611054483082546", "aid": "1128"}
    t_dev = {"device_id": "498537529423177", "version_name": "40.5.0"}
    res = sign_seven_gods(t_url, t_params, t_dev)
    print(f"[+] Signed URL: {res['signed_url']}")
    print(f"[+] 7-God Signatures generated:")
    for k, v in res['headers'].items():
        if k.startswith("x-"):
            print(f"  * {k}: {v[:32]}...")
    assert "x-gorgon" in res["headers"]
    assert "x-helios" in res["headers"]
    assert "x-medusa" in res["headers"]
    print("[+] Seven-God Signature Orchestrator PASSED!")
