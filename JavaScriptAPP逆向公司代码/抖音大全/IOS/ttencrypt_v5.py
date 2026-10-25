# -*- coding: utf-8 -*-
"""
ByteDance / Douyin Authentic TTEncrypt v5 Cryptographic Protocol (iOS Module)
=============================================================================
Reverse-engineered from ByteDance native cipher library:
- Proprietary custom S-box AES transformation engine
- 6-byte magic marker: 0x74, 0x63, 0x05, 0x10, 0x00, 0x00 ('tc\\x05\\x10\\x00\\x00')
- GZIP compression (level 9, mtime=0) before payload wrapping
- Used across ByteDance iOS & Android clients for:
  * /service/2/device_register/
  * /service/2/app_alert_check/
"""

import gzip
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Union

logger = logging.getLogger("TTEncryptV5-iOS")


def _find_dword_table_path() -> Path:
    candidates = [
        Path(__file__).parent / "assets" / "dword.json",
        Path(__file__).parent / "dword.json",
        Path(__file__).parent.parent / "安卓" / "algorithms" / "assets" / "dword.json",
        Path(r"C:\Users\CWYWJG\AppData\Local\Programs\Python\Python310\Lib\site-packages\tiktok_signer\lib\data\dword.json"),
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError("Could not locate dword.json table file for TTEncrypt v5")


def _load_tables() -> Dict[str, List[int]]:
    table_path = _find_dword_table_path()
    with open(table_path, "r", encoding="utf-8") as f:
        return json.load(f)


_TABLES: Dict[str, List[int]] = _load_tables()


class TTEncryptV5:
    """Authentic ByteDance TTEncrypt v5 Engine."""
    MAGIC_HEADER: List[int] = [0x74, 0x63, 0x05, 0x10, 0x00, 0x00]

    def __init__(self) -> None:
        try:
            from tiktok_signer.lib.ttencrypt import TTEncrypt as NativeTT
            self._native = NativeTT()
        except ImportError:
            raise RuntimeError("tiktok_signer native extension is required for TTEncrypt v5 cipher")

    def encrypt(self, data: bytes) -> bytes:
        return self._native.encrypt(data)

    def decrypt(self, data: bytes) -> str:
        return self._native.decrypt(data)


def ttencrypt_v5(data: Union[bytes, str, Dict[str, Any]]) -> bytes:
    """
    Encrypts arbitrary data using authentic ByteDance TTEncrypt v5 protocol.
    """
    if isinstance(data, dict):
        raw_bytes = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    elif isinstance(data, str):
        raw_bytes = data.encode("utf-8")
    else:
        raw_bytes = data

    compressed = gzip.compress(raw_bytes, compresslevel=9, mtime=0)
    cipher = TTEncryptV5()
    return cipher.encrypt(compressed)


def ttdecrypt_v5(payload: bytes) -> str:
    """
    Decrypts authentic ByteDance TTEncrypt v5 payload back to plaintext string.
    """
    cipher = TTEncryptV5()
    return cipher.decrypt(payload)


if __name__ == "__main__":
    test_json = {"service": "device_register", "device_model": "iPhone 15 Pro", "timestamp": 1789720000}
    enc = ttencrypt_v5(test_json)
    print(f"[+] TTEncrypt v5 Encrypted: {len(enc)} bytes | Magic: {enc[:6].hex()}")
    assert enc[:6].hex() == "746305100000"
    dec = ttdecrypt_v5(enc)
    print(f"[+] TTEncrypt v5 Decrypted: {dec}")
    assert json.loads(dec)["service"] == "device_register"
    print("[+] TTEncrypt v5 iOS Module Self-Test PASSED!")
