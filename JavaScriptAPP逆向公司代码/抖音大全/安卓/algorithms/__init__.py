# -*- coding: utf-8 -*-
"""
ByteDance / Douyin Algorithm Layer Package (v40.5.0)
===================================================
Exports:
- ttencrypt_v5, ttdecrypt_v5
- encrypt_gorgon_v8404, compute_xssstub_md5
- encrypt_helios
- encrypt_medusa
- generate_argus_token, generate_ladon_token
- sign_seven_gods, SevenGodSignatures
"""

from .ttencrypt_v5 import ttdecrypt_v5, ttencrypt_v5
from .xgorgon_signer import compute_xssstub_md5, encrypt_gorgon_v8404
from .xhelios_signer import encrypt_helios
from .xmedusa_signer import encrypt_medusa
from .xargus_ladon_signer import generate_argus_token, generate_ladon_token
from .signature_orchestrator import SevenGodSignatures, normalize_query_string, sign_seven_gods
from .passport_signer import (
    encrypt_mix_mode_1,
    decrypt_mix_mode_1,
    generate_passport_csrf_token,
    build_passport_headers,
    build_passport_cookies,
)

__all__ = [
    "ttencrypt_v5",
    "ttdecrypt_v5",
    "encrypt_gorgon_v8404",
    "compute_xssstub_md5",
    "encrypt_helios",
    "encrypt_medusa",
    "generate_argus_token",
    "generate_ladon_token",
    "sign_seven_gods",
    "SevenGodSignatures",
    "normalize_query_string",
    "encrypt_mix_mode_1",
    "decrypt_mix_mode_1",
    "generate_passport_csrf_token",
    "build_passport_headers",
    "build_passport_cookies",
]
