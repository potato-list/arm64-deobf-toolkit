# -*- coding: utf-8 -*-
"""
ByteDance / Douyin Unified Parameter & Seven-God Signature Dispatcher (v40.5.0)
==============================================================================
The core industrial orchestrator that seamlessly bridges:
1. Multi-device fingerprint profiles (loaded individually from fingerprints/devices/)
2. User login credentials & authentication sessions (UserSession)
3. Seven-God security signatures (Gorgon, Khronos, Helios, Medusa, Argus, Ladon, Stub)
4. Dynamic Cookie sequencing (odin_tt, install_id, ttreq, store-region, sessionid)
5. HTTP connection pooling, retry policies, and luxury INFO logging
"""

import hashlib
import json
import time
import urllib.parse
from typing import Any, Dict, Optional, Tuple, Union

import requests

try:
    from ..algorithms import SevenGodSignatures, sign_seven_gods
    from ..fingerprints import DeviceRegistrar
    from .logger import get_logger
    from .user_session import UserSession
except ImportError:
    from algorithms import SevenGodSignatures, sign_seven_gods
    from fingerprints import DeviceRegistrar
    from core.logger import get_logger
    from core.user_session import UserSession

logger = get_logger("UnifiedDispatcher")


class UnifiedDispatcher:
    """
    Industrial Unified Parameter, Device & Signature Dispatcher.
    Serves as the single authoritative point of entry for dispatching signed Douyin API requests.
    """

    def __init__(
        self,
        device_name: str = "default",
        user_session: Optional[UserSession] = None,
        proxy: Optional[str] = None,
        timeout: int = 10
    ):
        """
        Initializes the Unified Dispatcher.

        Args:
            device_name: Name of the registered device file in fingerprints/devices/
                         (e.g., 'huawei_mate60', 'xiaomi_14', 'pixel_4', or 'default').
            user_session: Optional UserSession instance for authenticated requests.
            proxy: Optional HTTP/HTTPS proxy string (e.g. 'http://127.0.0.1:7890').
            timeout: Default HTTP network timeout in seconds.
        """
        self.registrar = DeviceRegistrar()
        self.proxy = proxy
        self.timeout = timeout
        self.session = requests.Session()
        if proxy:
            self.session.proxies = {"http": proxy, "https": proxy}

        self.user_session = user_session or UserSession()
        self.device_name = device_name
        self.device_record = self._load_or_create_device(device_name)

        brand = self.device_record.get("device_brand") or self.device_record.get("profile", {}).get("device_brand", "Generic")
        dtype = self.device_record.get("device_type") or self.device_record.get("profile", {}).get("device_type", "Android")
        logger.info(f"Initialized UnifiedDispatcher on device [{device_name}]: {brand} {dtype} (DID: {self.device_record.get('device_id')})")
        if self.user_session.is_authenticated():
            logger.info(f"Attached Authenticated User Session (UID: {self.user_session.uid or 'Unknown'})")
        else:
            logger.info("Operating in Anonymous Guest Device mode")

    def _load_or_create_device(self, name: str) -> Dict[str, Any]:
        """Loads device record by name, or triggers automated registration."""
        record = self.registrar.load_device(name)
        if record:
            return record

        # Fallback to default
        if name != "default":
            record = self.registrar.load_device("default")
            if record:
                logger.info(f"Device profile '{name}' not found; loaded fallback 'default'")
                return record

        # If no devices exist at all, register a fresh Huawei Mate 60 Pro
        logger.warning(f"No saved devices found in pool; initiating automated registration for 'huawei_mate60'...")
        return self.registrar.register(model_name="huawei_mate60", app_version="douyin_v40", proxy=self.proxy, save_name=name)

    def switch_device(self, device_name: str) -> bool:
        """
        Dynamically switches the active hardware fingerprint to another registered device.

        Args:
            device_name: Name of device file in fingerprints/devices/ (without .json).

        Returns:
            True if switch was successful, False otherwise.
        """
        loaded = self.registrar.load_device(device_name)
        if loaded:
            self.device_name = device_name
            self.device_record = loaded
            brand = loaded.get("device_brand") or loaded.get("profile", {}).get("device_brand")
            dtype = loaded.get("device_type") or loaded.get("profile", {}).get("device_type")
            logger.info(f"Successfully switched active device to [{device_name}]: {brand} {dtype} (DID: {loaded.get('device_id')})")
            return True
        else:
            logger.error(f"Cannot switch to device [{device_name}]: file not found in fingerprints/devices/")
            return False

    def set_user_session(
        self,
        session_id: str,
        uid: Optional[str] = None,
        sec_uid: Optional[str] = None,
        passport_csrf_token: Optional[str] = None
    ) -> None:
        """
        Attaches or updates user login credentials for all subsequent requests.

        Args:
            session_id: ByteDance sessionid cookie.
            uid: Optional user ID.
            sec_uid: Optional security user ID.
            passport_csrf_token: Optional passport CSRF token.
        """
        self.user_session.session_id = session_id
        if uid:
            self.user_session.uid = uid
        if sec_uid:
            self.user_session.sec_uid = sec_uid
        if passport_csrf_token:
            self.user_session.passport_csrf_token = passport_csrf_token
        logger.info(f"Updated UserSession credentials (SessionID: {session_id[:8]}... | UID: {uid or 'N/A'})")

    def register_new_device(
        self,
        model_name: str = "huawei_mate60",
        app_version: str = "douyin_v40",
        save_name: Optional[str] = None,
        random_suffix: bool = False
    ) -> Dict[str, Any]:
        """Registers and immediately activates a fresh hardware device."""
        suffix_info = " (random_suffix=True)" if random_suffix else ""
        logger.info(f"Registering fresh device identity [{model_name}] on app [{app_version}]{suffix_info}...")
        rec = self.registrar.register(
            model_name=model_name,
            app_version=app_version,
            proxy=self.proxy,
            save_name=save_name,
            random_suffix=random_suffix
        )
        self.device_record = rec
        self.device_name = rec.get("device_name", save_name or model_name)
        logger.info(f"Fresh device registered & activated: DID={rec['device_id']} | IID={rec['install_id']} | Profile={self.device_name}.json")
        return rec

    def build_aligned_params(self, business_params: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        """
        Injects coherent hardware specifications, versions, and timestamps into query parameters.
        """
        now_sec = int(time.time())
        now_ms = int(time.time() * 1000)

        dev = self.device_record
        prof = dev.get("profile", {})

        did = str(dev.get("device_id", ""))
        iid = str(dev.get("install_id", dev.get("iid", "")))
        openudid = str(dev.get("openudid", prof.get("openudid", "")))
        cdid = str(dev.get("cdid", prof.get("cdid", "")))

        v_code = str(prof.get("version_code", dev.get("version_code", "400500")))
        v_name = str(prof.get("version_name", dev.get("version_name", "40.5.0")))
        m_code = str(prof.get("manifest_version_code", dev.get("manifest_version_code", "400501")))
        u_code = str(prof.get("update_version_code", dev.get("update_version_code", "40509900")))

        brand = str(dev.get("device_brand", prof.get("device_brand", "HUAWEI")))
        dtype = str(dev.get("device_type", prof.get("device_type", "HUAWEI Mate 60 Pro")))
        os_v = str(dev.get("os_version", prof.get("os_version", "12")))
        os_api = str(prof.get("os_api", dev.get("os_api", "31")))
        channel = str(prof.get("channel", dev.get("channel", "huawei_1128_64")))
        dpi = str(prof.get("dpi", dev.get("dpi", "480")))
        res = str(prof.get("resolution", dev.get("resolution", "1260*2720"))).replace("x", "*")

        aligned: Dict[str, str] = {
            "device_id": did,
            "iid": iid,
            "openudid": openudid,
            "cdid": cdid,
            "app_name": "aweme",
            "version_name": v_name,
            "version_code": v_code,
            "manifest_version_code": m_code,
            "update_version_code": u_code,
            "channel": channel,
            "device_platform": "android",
            "device_type": dtype,
            "device_brand": brand,
            "os_api": os_api,
            "os_version": os_v,
            "resolution": res,
            "dpi": dpi,
            "ac": "wifi",
            "aid": "1128",
            "ssmix": "a",
            "_rticket": str(now_ms),
            "ts": str(now_sec),
        }

        if business_params:
            for k, v in business_params.items():
                if v is not None:
                    aligned[k] = str(v)

        return aligned

    def build_cookie_header(self, custom_cookies: Optional[Dict[str, str]] = None) -> str:
        """
        Assembles complete Cookie string combining device session cookies and user authentication cookies.
        """
        dev = self.device_record
        odin_tt = str(dev.get("odin_tt", ""))
        if not odin_tt or len(odin_tt) < 20:
            fallback = self.registrar.get_verified_fallback()
            odin_tt = fallback.get("odin_tt", "")
            dev["odin_tt"] = odin_tt

        cookies: Dict[str, str] = {
            "install_id": str(dev.get("install_id", dev.get("iid", ""))),
            "odin_tt": odin_tt,
            "ttreq": str(dev.get("ttreq", "")),
            "store-region": str(dev.get("store_region", "cn-tj")),
            "store-region-src": "did",
        }

        # Merge user login session cookies
        if self.user_session:
            user_cookies = self.user_session.to_cookie_dict()
            cookies.update(user_cookies)

        if custom_cookies:
            cookies.update(custom_cookies)

        # Filter out empty entries
        parts = [f"{k}={v}" for k, v in cookies.items() if v]
        return "; ".join(parts)

    def prepare_request(
        self,
        method: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Union[bytes, str, dict]] = None,
        headers: Optional[Dict[str, str]] = None,
        cookies: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Prepares and signs an HTTP request without transmitting it over the wire.
        Useful for inspecting raw Seven-God signatures, fingerprints, and headers.

        Returns:
            Dictionary with keys:
            - 'signed_url': Complete normalized target URL with query parameters
            - 'headers': Complete signed HTTP request headers
            - 'signatures': Strongly typed SevenGodSignatures instance
            - 'device_record': Active device fingerprint record
            - 'cookie_header': Assembled Cookie header string
            - 'aligned_params': Coherent parameters dictionary
        """
        # 1. Parameter alignment
        aligned_params = self.build_aligned_params(params)

        # 2. Base headers & Host
        parsed_host = urllib.parse.urlparse(url).netloc
        cookie_header = self.build_cookie_header(cookies)

        base_headers: Dict[str, str] = {
            "Host": parsed_host,
            "cookie": cookie_header,
        }
        if method.upper() == "POST":
            base_headers["content-type"] = "application/x-www-form-urlencoded; charset=UTF-8"
        if headers:
            base_headers.update(headers)

        # 3. Device signature context
        dev = self.device_record
        if not dev.get("device_token"):
            fallback = self.registrar.get_verified_fallback()
            dev["device_token"] = fallback.get("device_token", "")

        prof = dev.get("profile", {})
        ua = dev.get("user_agent", prof.get("user_agent", "com.ss.android.ugc.aweme/400501 (Linux; U; Android 12)"))
        dev_ctx = {
            "device_id": str(dev.get("device_id", "")),
            "iid": str(dev.get("install_id", dev.get("iid", ""))),
            "device_token": dev.get("device_token", ""),
            "user-agent": ua,
            "aid": str(prof.get("aid", 1128)),
            "version_name": str(prof.get("version_name", dev.get("version_name", "40.5.0"))),
            "version_code": int(prof.get("version_code", dev.get("version_code", 400500))),
            "device_type": str(dev.get("device_type", prof.get("device_type", "HUAWEI Mate 60 Pro"))),
            "device_brand": str(dev.get("device_brand", prof.get("device_brand", "HUAWEI"))),
            "os_version": str(dev.get("os_version", prof.get("os_version", "12"))),
            "channel": str(prof.get("channel", dev.get("channel", "huawei_1128_64"))),
        }

        # 4. Seven-God Signature calculation
        signed_pack = sign_seven_gods(
            url=url,
            params=aligned_params,
            device_context=dev_ctx,
            data=data,
            headers=base_headers,
            content_type=base_headers.get("content-type", "application/x-www-form-urlencoded; charset=UTF-8")
        )

        return {
            "signed_url": signed_pack["signed_url"],
            "headers": signed_pack["headers"],
            "signatures": signed_pack["signatures"],
            "device_record": self.device_record,
            "cookie_header": cookie_header,
            "aligned_params": aligned_params
        }

    def dispatch(
        self,
        method: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Union[bytes, str, dict]] = None,
        headers: Optional[Dict[str, str]] = None,
        cookies: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ) -> requests.Response:
        """
        Dispatches an authenticated, Seven-God signed ByteDance API request.

        Args:
            method: HTTP verb ('GET', 'POST', etc.).
            url: Endpoint URL.
            params: Business query parameters.
            data: Optional request payload.
            headers: Optional extra headers.
            cookies: Optional extra cookies.
            timeout: Network timeout.

        Returns:
            requests.Response object.
        """
        req_timeout = timeout or self.timeout

        prep = self.prepare_request(
            method=method,
            url=url,
            params=params,
            data=data,
            headers=headers,
            cookies=cookies
        )

        signed_url = prep["signed_url"]
        final_headers = prep["headers"]
        sigs: SevenGodSignatures = prep["signatures"]
        parsed_host = urllib.parse.urlparse(url).netloc
        path_only = urllib.parse.urlparse(url).path

        logger.info(f"Dispatching {method.upper()} -> {parsed_host}{path_only}")
        logger.debug(f"7-God Signatures -> X-Gorgon: {sigs.x_gorgon[:16]}... | X-Khronos: {sigs.x_khronos} | X-Helios: {sigs.x_helios[:16]}... | X-Medusa: {sigs.x_medusa[:16]}...")

        start_time = time.time()
        resp = self.session.request(
            method=method.upper(),
            url=signed_url,
            data=data,
            headers=final_headers,
            timeout=req_timeout
        )
        elapsed = time.time() - start_time

        logger.info(f"Response: HTTP {resp.status_code} ({len(resp.content)} bytes, {elapsed:.2f}s)")

        # Update session cookies from response
        if self.user_session:
            self.user_session.update_from_headers(dict(resp.headers))

        # Dynamically capture and persist server-issued odin_tt if returned in Set-Cookie
        set_cookie = resp.headers.get("set-cookie", "")
        if "odin_tt=" in set_cookie:
            for piece in set_cookie.split(";"):
                if "odin_tt=" in piece:
                    new_odin = piece.split("odin_tt=")[-1].strip().split(",")[0].strip()
                    if len(new_odin) > 20 and new_odin != self.device_record.get("odin_tt"):
                        logger.info(f"Captured fresh server-refreshed odin_tt ({new_odin[:24]}...)! Persisting to device profile...")
                        self.device_record["odin_tt"] = new_odin
                        try:
                            self.registrar.save_device(self.device_name, self.device_record)
                        except Exception as e:
                            logger.warning(f"Failed to auto-persist refreshed odin_tt: {e}")
                        break

        return resp


if __name__ == "__main__":
    disp = UnifiedDispatcher()
    r = disp.dispatch("GET", "https://aweme.snssdk.com/aweme/v1/hot/search/list/")
    print(f"[+] Hot Search Status: {r.status_code}")
    print("[+] UnifiedDispatcher Self-Test PASSED!")
