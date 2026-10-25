# -*- coding: utf-8 -*-
"""
ByteDance Doubao AI (Nova) Industrial-Grade SMS Verification Engine
===================================================================
Production-ready client implementing the full ByteDance mobile SMS flow:
1. Hardware Fingerprint & Identity Binding (Pixel 4 / Mate 60)
2. MixMode-1 XOR-0x05 Phone Number & Credential Cipher
3. Seven-God Signature Orchestration (Gorgon 8404, Khronos, SS-Stub, Helios, Medusa, Argus, Ladon)
4. Passport SDK v60592 Handshake Protocol (CSRF token, odin_tt session)
5. Comprehensive Error Classification & Telemetry Dispatch
"""

import hashlib
import json
import logging
import os
import random
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union
from urllib.parse import parse_qs, urlencode, urlparse

import requests

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from algorithms import (
    SevenGodSignatures,
    build_passport_cookies,
    build_passport_headers,
    compute_xssstub_md5,
    decrypt_mix_mode_1,
    encrypt_mix_mode_1,
    generate_passport_csrf_token,
    normalize_query_string,
    sign_seven_gods,
)
from fingerprints.device_registrar import DeviceRegistrar
from fingerprints.profile_generator import generate_hardware_profile

logger = logging.getLogger("DoubaoSMSClient")


# ByteDance Passport Error Code Mapping
ERROR_CODE_MAP = {
    0: "成功 (Success)",
    7: "操作太频繁，请稍后再试 (Rate Limited / Cool-down Active)",
    14: "请使用官方SDK发送 (Unauthorized SDK / Invalid Passport Headers)",
    1001: "手机号格式不正确 (Invalid Phone Format)",
    1002: "手机号已被绑定 (Phone Already Bound)",
    1003: "验证码已发送，请注意查收 (Code Already Sent)",
    1101: "验证码已失效或已过期 (Verification Code Expired)",
    1102: "验证码错误 (Incorrect Verification Code)",
    1201: "需要完成滑块安全验证 (Captcha Verification Required)",
}


@dataclass
class SMSDispatchResult:
    """Strongly typed response for SMS dispatch operations."""
    success: bool
    status_code: int
    error_code: int
    error_description: str
    log_id: str
    retry_time: int
    mobile_ticket: str
    raw_response: Dict[str, Any]
    latency_ms: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "status_code": self.status_code,
            "error_code": self.error_code,
            "error_description": self.error_description,
            "log_id": self.log_id,
            "retry_time": self.retry_time,
            "mobile_ticket": self.mobile_ticket,
            "latency_ms": self.latency_ms,
            "raw_response": self.raw_response,
        }


class DoubaoSMSClient:
    """
    Industrial-grade SMS Verification & Login Client for Doubao AI.
    """

    BASE_URL = "https://saveu5-normal-lf.zijieapi.com/passport/mobile/send_code/v1/"
    LOGIN_URL = "https://saveu5-normal-lf.zijieapi.com/passport/mobile/sms_login/v2/"
    AID = 482431
    APP_NAME = "nova_ai"
    APP_VERSION = "15.1.0"
    VERSION_CODE = 15010001
    MANIFEST_VERSION = 15010040
    PASSPORT_SDK_VERSION = "60592"

    def __init__(
        self,
        device_profile_name: str = "doubao_pixel4",
        proxy: Optional[str] = None
    ) -> None:
        """
        Initializes the Doubao SMS client with a persistent device identity.
        """
        self.device_profile_name = device_profile_name
        self.proxy = proxy
        self.session = requests.Session()
        if proxy:
            self.session.proxies = {"http": proxy, "https": proxy}

        self.device_info = self._load_or_create_device(device_profile_name)

    def _load_or_create_device(self, profile_name: str) -> Dict[str, Any]:
        """Loads existing device identity or performs live device registration."""
        dev_path = PROJECT_ROOT / "fingerprints" / "devices" / f"{profile_name}.json"
        if dev_path.exists():
            try:
                with open(dev_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data.get("device_id") and data.get("install_id"):
                        logger.info(f"Loaded existing Doubao device '{profile_name}': DID={data['device_id']}")
                        return data
            except Exception as e:
                logger.warning(f"Failed to read device file {dev_path}: {e}")

        # If not present or incomplete, register a fresh identity
        logger.info(f"Registering fresh Doubao device identity: '{profile_name}'...")
        registrar = DeviceRegistrar()
        registered = registrar.register(
            model_name="pixel_4",
            app_version="doubao_v15",
            proxy=self.proxy,
            save_name=profile_name
        )
        return registered

    def _build_query_params(self, now_ms: int) -> Dict[str, Any]:
        """Constructs authentic query parameters matching Nova AI mobile telemetry."""
        profile = self.device_info.get("hardware_profile", self.device_info)
        did = str(self.device_info.get("device_id", "1167041005626857"))
        iid = str(self.device_info.get("install_id", "1167041005630953"))
        cdid = str(self.device_info.get("cdid", profile.get("cdid", "e1982c2a-4669-457d-bca3-1fd34f34bc69")))

        return {
            "passport-sdk-version": self.PASSPORT_SDK_VERSION,
            "use_new_token_expire_rule": "true",
            "request_from_account_sdk": "1",
            "is_from_ttaccountsdk": "1",
            "device_platform": "android",
            "os": "android",
            "ssmix": "a",
            "_rticket": str(now_ms),
            "cdid": cdid,
            "channel": f"huawei_{self.AID}_64",
            "aid": str(self.AID),
            "app_name": self.APP_NAME,
            "version_code": str(self.VERSION_CODE),
            "version_name": self.APP_VERSION,
            "manifest_version_code": str(self.MANIFEST_VERSION),
            "update_version_code": str(self.MANIFEST_VERSION),
            "resolution": profile.get("resolution", "1080*2214"),
            "dpi": str(profile.get("dpi", 440)),
            "device_type": profile.get("device_type", "Pixel 4"),
            "device_brand": profile.get("device_brand", "google"),
            "language": "zh",
            "os_api": str(profile.get("os_api", 33)),
            "os_version": str(profile.get("os_version", 13)),
            "ac": "wifi",
            "dora_status": "0",
            "app_language": "zh",
            "flow_app_variant": "doubao",
            "user_is_login": "0",
            "uid": "0",
            "sys_region": "CN",
            "tz_name": "Asia/Shanghai",
            "system_language_detail": "zh-CN",
            "is_new_user": "0",
            "region": "CN",
            "lang": "zh",
            "dora_bond_count": "0",
            "has_dora_device": "0",
            "pkg_type": "release_version",
            "iid": iid,
            "device_id": did,
            "doubao_account_sdk_version": "1.0.1-alpha.19",
            "os_type": "4",
            "terminal_type": "3",
        }

    def send_verification_code(
        self,
        phone: str,
        unbind_exist: int = 35,
        multi_login: int = 1,
        dry_run: bool = False
    ) -> SMSDispatchResult:
        """
        Dispatches SMS verification code to the target phone number.

        Args:
            phone: Target phone number (e.g. "15514997703" or "+8615514997703").
            unbind_exist: Protocol control flag (default 35).
            multi_login: Multi-login support flag (default 1).
            dry_run: If True, skips network call and returns calculated parameters.

        Returns:
            SMSDispatchResult containing parsed error status and server metadata.
        """
        start_time = time.time()
        now_sec = int(start_time)
        now_ms = int(start_time * 1000)

        # 1. Obfuscate phone number using mix_mode=1 XOR 5
        encrypted_phone = encrypt_mix_mode_1(phone)

        # 2. Build form payload
        payload_dict = {
            "app_name": self.APP_NAME,
            "auto_read": "0",
            "account_sdk_source": "app",
            "passport_support_flow": "captcha,passport_user_ban,verify",
            "unbind_exist": str(unbind_exist),
            "mix_mode": "1",
            "mobile": encrypted_phone,
            "is6Digits": "1",
            "multi_login": str(multi_login),
            "type": "3731",
        }
        body_encoded = urlencode(payload_dict)

        # 3. Construct URL & Query parameters
        query_params = self._build_query_params(now_ms)

        # 4. Generate 7-God Signatures (X-Gorgon, X-Khronos, X-SS-Stub, X-Helios, X-Medusa, X-Argus, X-Ladon)
        sig_bundle = sign_seven_gods(
            url=self.BASE_URL,
            params=query_params,
            data=body_encoded,
            content_type="application/x-www-form-urlencoded; charset=UTF-8",
            khronos=now_sec,
        )

        signed_url = sig_bundle["signed_url"]
        headers = sig_bundle["headers"]

        # 5. Build Passport Protocol Headers & Cookies
        csrf_token = generate_passport_csrf_token()
        profile = self.device_info.get("hardware_profile", self.device_info)
        build_display = profile.get("build_display", "TP1A.221005.002.B2")
        dev_type = profile.get("device_type", "Pixel 4")
        os_ver = profile.get("os_version", "13")
        ua = f"com.larus.nova/{self.MANIFEST_VERSION} (Linux; U; Android {os_ver}; zh_CN_#Hans; {dev_type}; Build/{build_display}; Cronet/TTNetVersion:ec4fb9b9 2026-09-07 QuicVersion:eeb9c233 2026-09-03)"

        passport_hdrs = build_passport_headers(
            csrf_token=csrf_token,
            passport_sdk_version=self.PASSPORT_SDK_VERSION,
            user_agent=ua,
            host="api5-normal-lf.doubao.com"
        )
        headers.update(passport_hdrs)

        odin_cookie = self.device_info.get("odin_tt") or self.device_info.get("cookies", {}).get("odin_tt", "")
        if not odin_cookie:
            odin_cookie = "e74dca987c5b8fb3233a8912ab12c29bea8b04dd6a8db64d707c73ba41d2fc392010216bc004abb439d7b8b181915026e54cc52b0ae848cfa97983a289cd6d539ab15245654360a04a07fe3adffecf91"

        cookies = build_passport_cookies(csrf_token=csrf_token, odin_tt=odin_cookie)

        if dry_run:
            latency = (time.time() - start_time) * 1000
            return SMSDispatchResult(
                success=True,
                status_code=200,
                error_code=0,
                error_description="DRY_RUN (Simulated)",
                log_id="DRY_RUN_LOG_ID",
                retry_time=60,
                mobile_ticket="",
                latency_ms=round(latency, 2),
                raw_response={
                    "mode": "dry_run",
                    "signed_url": signed_url,
                    "headers": headers,
                    "cookies": cookies,
                    "body": body_encoded,
                    "encrypted_phone": encrypted_phone,
                    "original_phone": phone,
                }
            )

        # 6. Execute live HTTP POST request
        try:
            resp = self.session.post(
                signed_url,
                headers=headers,
                cookies=cookies,
                data=body_encoded,
                timeout=12
            )
            latency = (time.time() - start_time) * 1000
            resp_data = resp.json()

            code = resp_data.get("data", {}).get("error_code", 0)
            msg_desc = resp_data.get("data", {}).get("description", "")
            if not msg_desc:
                msg_desc = ERROR_CODE_MAP.get(code, resp_data.get("message", "未知响应"))

            data_sec = resp_data.get("data", {})
            success = (code == 0 and resp_data.get("message") == "success")

            return SMSDispatchResult(
                success=success,
                status_code=resp.status_code,
                error_code=code,
                error_description=msg_desc,
                log_id=data_sec.get("log_id", resp.headers.get("x-tt-logid", "")),
                retry_time=data_sec.get("retry_time", 0),
                mobile_ticket=data_sec.get("mobile_ticket", ""),
                latency_ms=round(latency, 2),
                raw_response=resp_data
            )
        except Exception as e:
            latency = (time.time() - start_time) * 1000
            return SMSDispatchResult(
                success=False,
                status_code=0,
                error_code=-1,
                error_description=f"网络请求异常: {e}",
                log_id="",
                retry_time=0,
                mobile_ticket="",
                latency_ms=round(latency, 2),
                raw_response={"error": str(e)}
            )
