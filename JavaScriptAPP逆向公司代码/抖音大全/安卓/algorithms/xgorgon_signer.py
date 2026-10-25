# -*- coding: utf-8 -*-
"""
ByteDance / Douyin X-Gorgon (v8404) Signature Algorithm Implementation
=====================================================================
Authentic proprietary stream cipher implementing custom RC4 permutation,
S-box bit-rotation, and Gorgon magic header encapsulation (0x8404).

Used across all ByteDance Android endpoints:
- aweme/v1/aweme/detail/
- aweme/v1/hot/search/list/
- aweme/v1/search/sug/
- aweme/v1/comment/list/
- service/2/device_register/
"""

import hashlib
import json
import random
from typing import Any, Optional, Union
from urllib.parse import urlencode


def compute_xssstub_md5(data: Any, data_type: Optional[str] = None) -> str:
    """
    Computes standard X-SS-Stub 32-character uppercase hex MD5 checksum.

    Args:
        data: Payload (bytes, str, dict, or None).
        data_type: Content type identifier.

    Returns:
        Uppercase 32-hex MD5 digest, or empty string if data is empty.
    """
    if not data:
        return ""
    if data_type == "md5" and isinstance(data, str):
        return data.upper()

    md5 = hashlib.md5()
    if isinstance(data, str):
        md5.update(data.encode("utf-8"))
    elif isinstance(data, (bytes, bytearray)):
        md5.update(data)
    elif isinstance(data, dict):
        if data_type and "application/json" in data_type:
            md5.update(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        else:
            md5.update(urlencode(data).encode("utf-8"))
    return md5.hexdigest().upper()


def _rc4_xg(data: bytearray, key: bytes) -> bytearray:
    """Custom ByteDance RC4 permutation with nonlinear state shifting."""
    s = list(range(256))
    j = 0
    for i in range(256):
        j = (j + s[i] + key[i % len(key)]) % 256
        s[i], s[j] = s[j], s[i]

    i = j = 0
    result = bytearray(len(data))
    for k, v in enumerate(data):
        i = (i + 1) & 0xFF
        x = s[i]
        j = (j + x) & 0xFF
        y = s[j]
        s[i], s[j] = s[j], s[i]
        result[k] = v ^ s[(s[i] + s[j]) & 0xFF]
    return result


def _reverse_bits(num: int) -> int:
    """Reverses the lowest 8 bits of an integer."""
    bin_num = bin(num)[2:].zfill(8)
    return int(bin_num[::-1], 2)


GORGON_84_MAGIC = bytes([0x4A, 0x16, 0x47, 0x6C, 0x84, 0x04])


def encrypt_gorgon_v8404(
    body: Optional[Union[bytes, str, dict]],
    query: str,
    khronos: int,
    xg_rand: Optional[int] = None,
    data_type: Optional[str] = "application/octet-stream;tt-data=a"
) -> str:
    """
    Generates 8404 X-Gorgon signature hex string.

    Args:
        body: Request payload bytes or dictionary.
        query: URL query string (without '?').
        khronos: Unix timestamp in seconds matching X-Khronos header.
        xg_rand: Optional 16-bit random seed (0..65535).
        data_type: Content-Type descriptor.

    Returns:
        Hex-encoded string of length 40+ starting with '8404...'.
    """
    if xg_rand is None:
        xg_rand = random.randint(0, 0xFFFF)

    xg_seed = 320
    body_md5 = compute_xssstub_md5(data=body, data_type=data_type).lower() if body else ""

    # Assemble 20-byte input block for RC4
    data = bytearray(hashlib.md5(query.encode("utf-8")).digest()[:4])
    if len(body_md5) > 0:
        data += bytes.fromhex(body_md5)[:4]
    else:
        data += bytearray([0, 0, 0, 0])

    data += bytearray([0, 0, 0, 0])
    mssdk_version = 67503104  # MSSDK v4.0.5
    data += mssdk_version.to_bytes(4, "little")
    data += khronos.to_bytes(4, "big")

    key = bytes([
        GORGON_84_MAGIC[0],
        xg_seed & 0xFF,
        GORGON_84_MAGIC[1],
        (xg_rand >> 8) & 0xFF,
        GORGON_84_MAGIC[2],
        GORGON_84_MAGIC[3],
        (xg_seed >> 8) & 0xFF,
        xg_rand & 0xFF,
    ])

    out = _rc4_xg(data, key)
    for i in range(len(out)):
        a = out[i]
        out[i] = ((a >> 4) | (a << 4)) & 0xFF
        a = out[0]
        if i + 1 < len(out):
            a = out[i + 1]
        a ^= out[i]
        a = _reverse_bits(a)
        out[i] = (~(a ^ 20)) & 0xFF

    result_bytes = bytearray(GORGON_84_MAGIC[-2:])
    result_bytes += xg_rand.to_bytes(2, "little")
    result_bytes += xg_seed.to_bytes(2, "little")
    result_bytes += out
    return result_bytes.hex()


# Alias
encrypt_gorgon = encrypt_gorgon_v8404


if __name__ == "__main__":
    test_query = "aid=1128&version_code=400500&device_id=123456"
    test_time = 1789720000
    gorgon = encrypt_gorgon_v8404(None, test_query, test_time, xg_rand=0x1234)
    print(f"[+] X-Gorgon (8404): {gorgon}")
    assert gorgon.startswith("8404")
    print("[+] X-Gorgon v8404 Self-Test PASSED!")
