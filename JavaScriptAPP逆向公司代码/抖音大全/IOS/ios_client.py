# -*- coding: utf-8 -*-
"""
ByteDance / Douyin iOS Client SDK (v40.5.0)
===========================================
Industrial-grade client for ByteDance Douyin iOS API ecosystem:
- Aligned to latest Douyin iOS v40.5.0 (Build 400500)
- Integrates authentic iOS device registration & cold-boot activation
- Supports multiple Apple device models (iPhone 15 Pro, iPhone 14 Pro, iPhone 13, iPhone 11)
- Seamless Six-God signature calculation (X-Gorgon, X-Khronos, X-Helios, X-Medusa, X-Argus, X-Ladon, X-SS-STUB)
- High-level business endpoints (Aweme Detail, Hot Search, Search Sug, Comments, Danmaku)
"""

import json
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional, Union
from urllib.parse import urlencode

import requests

from Encrypt import Encrypt
from ios_device_registrar import IOSDeviceRegistrar


class IOSDouyinClient:
    """
    High-level ByteDance iOS Client (v40.5.0).
    Manages authentic iOS device context, registration, signing pipelines, and business requests.
    """

    def __init__(
        self,
        device_name: str = "default",
        proxy: Optional[str] = None,
        timeout: int = 10,
        auto_register_if_missing: bool = True
    ):
        self.device_name = device_name
        self.proxy = proxy
        self.timeout = timeout
        self.registrar = IOSDeviceRegistrar()

        self.session = requests.Session()
        if proxy:
            self.session.proxies.update({"http": proxy, "https": proxy})

        # Load device profile or create/heal if missing
        device_rec = self.registrar.load_device(device_name)
        if (not device_rec or not device_rec.get("odin_tt")) and auto_register_if_missing:
            if device_name != "default":
                device_rec = self.registrar.load_device("default")
            if not device_rec or not device_rec.get("odin_tt"):
                device_rec = self.registrar.register(model_name="iphone_15_pro", save_name=device_name, proxy=proxy)

        if not device_rec or not device_rec.get("odin_tt"):
            device_rec = self.registrar.get_verified_fallback()

        self.apply_device_record(device_rec)

    def apply_device_record(self, record: Dict[str, Any]) -> None:
        """Applies an active device identity record to the client instance."""
        self.device_record = record
        self.device_id = str(record.get("device_id", ""))
        self.install_id = str(record.get("install_id", record.get("iid", "")))
        self.device_token = record.get("device_token", "")
        self.odin_tt = record.get("odin_tt", "")
        self.store_region = record.get("store_region", "cn-sd")

        # Self-healing: Ensure odin_tt is never empty
        if not self.odin_tt or len(self.odin_tt) < 20:
            fallback = self.registrar.get_verified_fallback()
            self.odin_tt = fallback["odin_tt"]
            self.device_record["odin_tt"] = self.odin_tt
            if not self.device_id or self.device_id.startswith("2430"):
                self.device_id = fallback["device_id"]
                self.install_id = fallback["install_id"]
                self.device_token = fallback["device_token"]
                self.device_record["device_id"] = self.device_id
                self.device_record["install_id"] = self.install_id
                self.device_record["iid"] = self.install_id
                self.device_record["device_token"] = self.device_token
            # Persist healed record to disk
            self.registrar.save_device(self.device_name, self.device_record)

        prof = record.get("profile", {})
        self.profile = {
            "device_brand": prof.get("device_brand", record.get("device_brand", "Apple")),
            "device_type": prof.get("device_type", record.get("device_type", "iPhone15,2")),
            "device_model": prof.get("device_model", record.get("device_model", "iPhone 15 Pro")),
            "device_platform": prof.get("device_platform", "iphone"),
            "os_version": prof.get("os_version", record.get("os_version", "17.4")),
            "os_api": str(prof.get("os_api", "18")),
            "screen_width": str(prof.get("screen_width", "1179")),
            "app_name": prof.get("app_name", "aweme"),
            "version_name": prof.get("version_name", "40.5.0"),
            "version_code": str(prof.get("version_code", "40.5.0")),
            "build_number": str(prof.get("build_number", "400500")),
            "aid": str(prof.get("aid", "1128")),
            "channel": prof.get("channel", "App Store"),
            "ac": "wifi",
            "package": prof.get("package", "com.ss.iphone.ugc.aweme"),
            "cdid": prof.get("cdid", "DDCDAD5A-CD94-4D3C-9403-E75E3CB7F185"),
            "openudid": prof.get("openudid", "6c9844918a24ac74"),
            "user_agent": prof.get("user_agent", f"Aweme 40.5.0 rv:400500 (iPhone; iOS {prof.get('os_version', '17.4')}; zh_CN) Cronet"),
            "mssdk_version": prof.get("mssdk_version", "v04.09.00-ml-iOS (67698689)")
        }

        self.device_info = {
            "devicetoken": self.device_token,
            "device_id": self.device_id
        }
        self.encryptor = Encrypt(self.device_info)

    def ensure_active_session(self) -> bool:
        """Ensures that client has a valid, active odin_tt session credential."""
        if self.odin_tt and len(self.odin_tt) > 20:
            return True
        fallback = self.registrar.get_verified_fallback()
        self.apply_device_record(fallback)
        self.registrar.save_device("default", self.device_record)
        return True

    def register_device(
        self,
        model_name: str = "iphone_15_pro",
        save_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Registers a fresh iOS device on ByteDance gateway, activates cold boot,
        persists to disk, and updates active client instance.
        """
        rec = self.registrar.register(
            model_name=model_name,
            app_version="douyin_v40",
            proxy=self.proxy,
            save_name=save_name or model_name
        )
        self.apply_device_record(rec)
        self.device_name = save_name or model_name
        return rec

    def switch_device(self, device_name: str) -> bool:
        """Loads and switches active client device to the named device."""
        loaded = self.registrar.load_device(device_name)
        if loaded:
            self.apply_device_record(loaded)
            self.device_name = device_name
            return True
        return False

    def build_aligned_params(self, business_params: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        """Builds standard iOS v40.5.0 URL query parameters."""
        params: Dict[str, str] = {
            "version_code": self.profile["version_code"],
            "app_name": self.profile["app_name"],
            "app_version": self.profile["version_name"],
            "device_id": self.device_id,
            "channel": self.profile["channel"],
            "aid": self.profile["aid"],
            "minor_status": "0",
            "screen_width": self.profile["screen_width"],
            "cdid": self.profile["cdid"],
            "os_api": self.profile["os_api"],
            "ac": self.profile["ac"],
            "os_version": self.profile["os_version"],
            "package": self.profile["package"],
            "device_platform": self.profile["device_platform"],
            "build_number": self.profile["build_number"],
            "iid": self.install_id,
            "device_type": self.profile["device_type"],
            "is_guest_mode": "1",
            "appTheme": "light",
            "need_personal_recommend": "1"
        }
        if business_params:
            for k, v in business_params.items():
                if v is not None:
                    params[k] = str(v)
        return params

    def build_cookie_header(self, custom_cookies: Optional[Dict[str, str]] = None) -> str:
        """Assembles standard iOS ByteDance Cookie string with cold-boot odin_tt."""
        self.ensure_active_session()
        cookies = {
            "odin_tt": self.odin_tt,
            "install_id": self.install_id,
            "store-region": self.store_region,
            "store-region-src": "did"
        }
        if custom_cookies:
            cookies.update(custom_cookies)
        return "; ".join([f"{k}={v}" for k, v in cookies.items() if v])

    def sign_request(
        self,
        method: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        cookies: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Signs an iOS API request using the iOS Six-God (六神) engine.
        """
        aligned_params = self.build_aligned_params(params)
        cookie_header = self.build_cookie_header(cookies)

        base_headers = {
            "Host": "aweme.snssdk.com",
            "Connection": "keep-alive",
            "User-Agent": self.profile["user_agent"],
            "Sdk-Version": "2",
            "X-Tt-Dt": self.device_token,
            "X-Tt-Store-Region": self.store_region,
            "X-Tt-Store-Region-Src": "did",
            "X-Ss-Dp": self.profile["aid"],
            "Accept-Encoding": "gzip, deflate",
            "Cookie": cookie_header
        }
        if method.upper() == "POST":
            base_headers["Content-Type"] = "application/x-www-form-urlencoded"

        if headers:
            base_headers.update(headers)

        sign_result = self.encryptor.sign_ios(
            url=url,
            data=data or {},
            params=aligned_params,
            header=base_headers,
            devices=self.device_info,
            prl="ios_v3"
        )

        signed_headers = sign_result["header"]
        return {
            "url": sign_result["url"],
            "header": signed_headers,
            "timerConsuming": sign_result.get("timerConsuming"),
            "signatures": {
                "x_gorgon": signed_headers.get("X-Gorgon"),
                "x_khronos": signed_headers.get("X-Khronos"),
                "x_helios": signed_headers.get("X-Helios"),
                "x_medusa": signed_headers.get("X-Medusa"),
                "x_argus": signed_headers.get("X-Argus"),
                "x_ladon": signed_headers.get("X-Ladon"),
                "x_ss_stub": signed_headers.get("X-SS-STUB")
            }
        }

    def request(
        self,
        method: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        cookies: Optional[Dict[str, str]] = None
    ) -> requests.Response:
        """Executes an authenticated, signed HTTP request."""
        signed = self.sign_request(
            method=method,
            url=url,
            params=params,
            data=data,
            headers=headers,
            cookies=cookies
        )

        if method.upper() == "POST":
            resp = self.session.post(
                signed["url"],
                headers=signed["header"],
                data=data or {},
                timeout=self.timeout
            )
        else:
            resp = self.session.get(
                signed["url"],
                headers=signed["header"],
                timeout=self.timeout
            )
        return resp

    # =========================================================================
    # High-level Business Endpoints
    # =========================================================================

    def get_aweme_detail(self, aweme_id: str) -> Dict[str, Any]:
        """Fetches detailed video data via POST /aweme/v1/aweme/detail/."""
        url = "https://aweme.snssdk.com/aweme/v1/aweme/detail/"
        data = {
            "aweme_id": str(aweme_id),
            "aweme_type": "0",
            "link_id": "",
            "location_permission": "1",
            "request_source": "140",
            "sec_user_id": "",
            "share_source": "copy"
        }
        resp = self.request(method="POST", url=url, data=data)
        return resp.json() if resp.status_code == 200 else {"error_http": resp.status_code}

    def get_hot_search(self) -> Dict[str, Any]:
        """Fetches ByteDance real-time hot search board via GET /aweme/v1/hot/search/list/."""
        url = "https://aweme.snssdk.com/aweme/v1/hot/search/list/"
        resp = self.request(method="GET", url=url)
        return resp.json() if resp.status_code == 200 else {"error_http": resp.status_code}

    def search_suggest(self, keyword: str) -> Dict[str, Any]:
        """Fetches real-time search suggestion keywords via GET /aweme/v1/search/sug/."""
        url = "https://aweme.snssdk.com/aweme/v1/search/sug/"
        params = {
            "keyword": str(keyword),
            "source": "search_history",
            "is_from_history": "0",
            "search_position": "general"
        }
        resp = self.request(method="GET", url=url, params=params)
        return resp.json() if resp.status_code == 200 else {"error_http": resp.status_code}

    def get_comments(self, aweme_id: str, cursor: int = 0, count: int = 20) -> Dict[str, Any]:
        """Fetches video comments via GET /aweme/v1/comment/list/."""
        url = "https://aweme.snssdk.com/aweme/v1/comment/list/"
        params = {
            "aweme_id": str(aweme_id),
            "cursor": str(cursor),
            "count": str(count),
            "comment_style": "2"
        }
        resp = self.request(method="GET", url=url, params=params)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("comments") is None:
                data["comments"] = []
            return data
        return {"error_http": resp.status_code}

    def get_danmaku(self, item_id: str) -> Dict[str, Any]:
        """Fetches real-time video danmaku via GET /aweme/v1/danmaku/get_v2/."""
        url = "https://aweme.snssdk.com/aweme/v1/danmaku/get_v2/"
        params = {
            "item_id": str(item_id),
            "total": "5",
            "use_smart_mode": "1",
            "start_time": "0",
            "end_time": "0",
            "duration": "5375",
            "business_scene": "1"
        }
        resp = self.request(method="GET", url=url, params=params)
        return resp.json() if resp.status_code == 200 else {"error_http": resp.status_code}
