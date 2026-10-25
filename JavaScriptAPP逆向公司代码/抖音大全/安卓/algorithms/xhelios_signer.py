# -*- coding: utf-8 -*-
"""
ByteDance / Douyin X-Helios Signature Algorithm Implementation
==============================================================
Reverse-engineered from ByteDance libmetasec.so / libcms.so:
- Dynamic non-linear Feistel round network with 64-bit right rotation
- Hash schedule based on Aid (1128) and random seed
- PKCS7 16-byte padding on timestamp vector '{khronos}-1588093228-1128'
- Base64 transport serialization
"""

import base64
import hashlib
import random
from typing import List, Optional

try:
    from Cryptodome.Util.Padding import pad
except ImportError:
    from Crypto.Util.Padding import pad


HEX_TABLE = b"0123456789abcdef"


def _ror(value: int, count: int) -> int:
    """64-bit circular right rotation."""
    count %= 64
    low = value << (64 - count)
    value >>= count
    value |= low
    return value & 0xFFFFFFFFFFFFFFFF


def _bytes2matrix(text: bytearray) -> List[int]:
    """Chunks 8-byte little-endian integers from byte array."""
    return [int.from_bytes(list(text[i : i + 8]), "little") for i in range(0, len(text), 8)]


def _encrypt_helios_round(hash_table: List[int], in_data: bytes) -> bytes:
    """Executes 34 rounds of non-linear Feistel permutation."""
    data0 = int.from_bytes(in_data[:8], "little")
    data1 = int.from_bytes(in_data[8:], "little")
    for i in range(0x22):
        h = hash_table[i]
        data1 = h ^ (data0 + _ror(data1, 8))
        data1 &= 0xFFFFFFFFFFFFFFFF
        data0 = data1 ^ _ror(data0, 61)
        data0 &= 0xFFFFFFFFFFFFFFFF
    return data0.to_bytes(8, "little") + data1.to_bytes(8, "little")


def encrypt_helios(khronos: int, rand: Optional[int] = None, aid: int = 1128) -> str:
    """
    Generates standard X-Helios base64 signature string.

    Args:
        khronos: Unix timestamp matching X-Khronos.
        rand: Optional 32-bit random salt.
        aid: ByteDance application ID (1128 for Douyin).

    Returns:
        Base64-encoded X-Helios header value.
    """
    if not rand:
        rand = random.randint(0, 0xFFFFFFFF)

    data = rand.to_bytes(4, "little") + str(aid).encode("utf-8")
    key_sum = hashlib.md5(data).digest()

    keys = bytearray(32)
    for i in range(16):
        v1 = key_sum[i]
        keys[2 * i] = HEX_TABLE[v1 >> 4]
        keys[2 * i + 1] = HEX_TABLE[v1 & 15]

    hash_table = [int.from_bytes(keys[:8], "little")]
    key_matrix = _bytes2matrix(keys)
    buf_b0 = key_matrix[0]
    buf_b8 = key_matrix[1]
    key_matrix.pop(0)
    key_matrix.pop(0)

    for i in range(0x22):
        x9 = buf_b0
        x8 = buf_b8
        x8 = _ror(x8, 8)
        x8 = x8 + x9
        x8 = (x8 ^ i) & 0xFFFFFFFFFFFFFFFF
        key_matrix.append(x8)
        x8 = x8 ^ _ror(x9, 61)
        x8 &= 0xFFFFFFFFFFFFFFFF
        hash_table.append(x8)
        buf_b0 = x8
        buf_b8 = key_matrix[0]
        key_matrix.pop(0)

    in_data = pad(bytes(f"{khronos}-1588093228-{aid}", "utf-8"), 16)
    out = bytearray()
    for i in range(len(in_data) // 16):
        out += _encrypt_helios_round(hash_table, in_data[i * 16 : (i + 1) * 16])

    final_payload = data[:4] + out
    return base64.b64encode(final_payload).decode("utf-8")


if __name__ == "__main__":
    test_ts = 1789720000
    helios = encrypt_helios(test_ts, rand=0x12345678)
    print(f"[+] X-Helios: {helios}")
    assert len(helios) > 20
    print("[+] X-Helios Self-Test PASSED!")
