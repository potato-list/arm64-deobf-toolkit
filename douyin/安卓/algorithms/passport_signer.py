# -*- coding: utf-8 -*-
"""
ByteDance Passport Security & Cryptographic Protocol Suite
==========================================================
Reversed from ByteDance Passport SDK (Android v60592):
1. mix_mode=1 Parameter Obfuscator:
   Byte-wise XOR with constant 0x05 followed by lowercase hexadecimal encoding.
   Used for sensitive parameters like 'mobile', 'password', 'captcha', and 'sms_code'.
2. Passport SDK Distributed Tracing & CSRF Token Engine.
3. Gateway Security & Session Token Assembler.
"""

import hashlib
import random
import time
from typing import Any, Dict, Optional, Tuple, Union


def encrypt_mix_mode_1(plaintext: str) -> str:
    """
    ByteDance mix_mode=1 parameter obfuscation algorithm.
    XOR each character with constant 0x05 and format as lowercase hex string.

    Args:
        plaintext: Plain text string (e.g. "+8615514997703", "123456").

    Returns:
        Hex-encoded cipher string (e.g. "2e3d3334303034313c3c32323536").
    """
    if not plaintext:
        return ""
    # Ensure Chinese phone numbers have country code prefix +86 if not present
    if plaintext.isdigit() and len(plaintext) == 11:
        normalized = f"+86{plaintext}"
    else:
        normalized = plaintext
    return bytes([ord(c) ^ 0x05 for c in normalized]).hex()


def decrypt_mix_mode_1(ciphertext_hex: str) -> str:
    """
    Decrypts a ByteDance mix_mode=1 hex-encoded string back to ASCII plaintext.

    Args:
        ciphertext_hex: Hexadecimal string produced by encrypt_mix_mode_1.

    Returns:
        Recovered ASCII plaintext string.
    """
    if not ciphertext_hex:
        return ""
    raw_bytes = bytes.fromhex(ciphertext_hex)
    return bytes([b ^ 0x05 for b in raw_bytes]).decode("ascii", errors="ignore")


def generate_passport_csrf_token() -> str:
    """
    Generates a 32-character hexadecimal CSRF token for ByteDance Passport requests.
    """
    seed = f"{time.time()}_{random.randint(10000000, 99999999)}"
    return hashlib.md5(seed.encode("utf-8")).hexdigest()


def build_passport_headers(
    csrf_token: Optional[str] = None,
    passport_sdk_version: str = "60592",
    user_agent: Optional[str] = None,
    host: Optional[str] = None
) -> Dict[str, str]:
    """
    Builds the baseline HTTP header bundle strictly enforced by ByteDance Passport SDK.

    Args:
        csrf_token: 32-hex CSRF token string. If None, generates dynamically.
        passport_sdk_version: ByteDance Passport SDK internal version code.
        user_agent: Authentic Cronet/TTNet user-agent string.
        host: Target authority host header (e.g. 'api5-normal-lf.doubao.com').

    Returns:
        Dictionary of required passport HTTP headers.
    """
    token = csrf_token or generate_passport_csrf_token()
    headers: Dict[str, str] = {
        "passport-sdk-version": passport_sdk_version,
        "passport-sdk-settings": "x-tt-token,sec_user_id,device_transfer_s_0,device_transfer_ab_0",
        "passport-sdk-sign": "x-tt-token,sec_user_id",
        "x-tt-passport-csrf-token": token,
        "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
        "accept-encoding": "gzip, deflate, br",
    }
    if host:
        headers["Host"] = host
    if user_agent:
        headers["user-agent"] = user_agent
    return headers


def build_passport_cookies(
    csrf_token: str,
    odin_tt: Optional[str] = None,
    odin_tt_v2: Optional[str] = None
) -> Dict[str, str]:
    """
    Constructs cookies required by the ByteDance Passport gateway.
    """
    cookies = {
        "passport_csrf_token": csrf_token,
        "passport_csrf_token_default": csrf_token,
    }
    if odin_tt:
        cookies["odin_tt"] = odin_tt
    if odin_tt_v2:
        cookies["odin_tt_v2"] = odin_tt_v2
    return cookies
