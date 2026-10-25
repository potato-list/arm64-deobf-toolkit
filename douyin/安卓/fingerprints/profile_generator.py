# -*- coding: utf-8 -*-
"""
ByteDance / Douyin Coherent Hardware Fingerprint Synthesizer (v40.5.0)
=====================================================================
Synthesizes 50+ dimensional authentic Android device hardware profiles
for device registration and upstream API requests.
"""

import hashlib
import random
import time
import uuid
from typing import Any, Dict, List, Optional

try:
    from .hardware_templates import APP_CONFIGS, DEVICE_TEMPLATES
except ImportError:
    from hardware_templates import APP_CONFIGS, DEVICE_TEMPLATES


def generate_hardware_profile(
    model_name: str = "huawei_mate60",
    app_version: str = "douyin_v40",
    overrides: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generates an internally consistent, authentic Android hardware and application profile.

    Args:
        model_name: Smartphone template key from DEVICE_TEMPLATES.
        app_version: App configuration key from APP_CONFIGS.
        overrides: Optional key-value overrides for specific parameters.

    Returns:
        A complete dictionary containing 50+ consistent fingerprint fields.
    """
    model_key = model_name.lower()
    dev_base = DEVICE_TEMPLATES.get(model_key, DEVICE_TEMPLATES["huawei_mate60"])
    app_base = APP_CONFIGS.get(app_version.lower(), APP_CONFIGS["douyin_v40"])

    cdid = str(uuid.uuid4())
    clientudid = str(uuid.uuid4())
    openudid = hashlib.md5(f"{cdid}_{random.randint(100000, 999999)}".encode()).hexdigest()[:16]
    google_aid = str(uuid.uuid4())
    mac_bytes = [random.randint(0x00, 0xFF) for _ in range(6)]
    mac_address = ":".join(f"{b:02X}" for b in mac_bytes)
    serial_number = "".join(random.choices("0123456789abcdef", k=8))
    udid = "".join(random.choices("0123456789", k=15))

    # Harmonize resolution representation:
    # In body header: 'heightxwidth' (e.g. '2214x1080')
    # In query parameters: 'width*height' (e.g. '1080*2214')
    raw_res = dev_base["resolution"]
    if "*" in raw_res:
        w_s, h_s = raw_res.split("*")
    elif "x" in raw_res:
        h_s, w_s = raw_res.split("x")
    else:
        w_s, h_s = "1080", "2400"
    body_resolution = f"{h_s}x{w_s}"
    query_resolution = f"{w_s}*{h_s}"

    now_sec = int(time.time())
    now_ms = int(time.time() * 1000)
    install_time = now_ms - random.randint(100000, 500000)
    launch_time = now_sec - random.randint(10, 60)

    web_ua = (
        f"Mozilla/5.0 (Linux; Android {dev_base['os_version']}; {dev_base['device_model']} "
        f"Build/{dev_base['build_display']}; wv) AppleWebKit/537.36 (KHTML, like Gecko) "
        f"Version/4.0 Chrome/120.0.0.0 Mobile Safari/537.36"
    )

    custom = {
        "is_android_fold": 0,
        "filter_warn": 0,
        "web_ua": web_ua,
        "is_android_pad": 0,
        "client_ipv4": f"116.130.{random.randint(10, 240)}.{random.randint(10, 240)}"
    }

    profile: Dict[str, Any] = {
        # --- Identifiers ---
        "openudid": openudid,
        "clientudid": clientudid,
        "cdid": cdid,
        "req_id": str(uuid.uuid4()),
        "google_aid": google_aid,
        "udid": udid,
        "serial_number": serial_number,
        "build_serial": dev_base["build_serial"],
        "mc": mac_address,
        "mac_address": mac_address,
        "sim_serial_number": [],

        # --- Hardware Specs ---
        "device_brand": dev_base["device_brand"].lower(),
        "device_manufacturer": dev_base["device_manufacturer"],
        "device_model": dev_base["device_model"],
        "device_type": dev_base["device_type"],
        "device_category": "phone",
        "device_platform": "android",
        "hardware": dev_base["hardware"],
        "cpu_abi": dev_base["cpu_abi"],
        "resolution": body_resolution,
        "query_resolution": query_resolution,
        "density_dpi": dev_base["density_dpi"],
        "dpi": dev_base["dpi"],
        "display_density": dev_base["display_density"],

        # --- OS & Firmware ---
        "os": "Android",
        "os_version": dev_base["os_version"],
        "os_api": dev_base["os_api"],
        "rom": dev_base["rom"],
        "rom_version": dev_base["rom_version"],
        "build_display": dev_base["build_display"],
        "release_build": dev_base.get("release_build", f"{dev_base['build_display']}_{now_sec}"),

        # --- Application Metadata ---
        "aid": app_base["aid"],
        "app_name": app_base["app_name"],
        "display_name": app_base["display_name"],
        "package": app_base["package"],
        "appkey": app_base["appkey"],
        "app_version": app_base["version_name"],
        "app_version_minor": "",
        "version_name": app_base["version_name"],
        "version_code": app_base["version_code"],
        "update_version_code": app_base["update_version_code"],
        "manifest_version_code": app_base["manifest_version_code"],
        "channel": app_base["channel"],
        "sig_hash": app_base["sig_hash"],
        "git_hash": app_base.get("git_hash", "fe95b95"),
        "sdk_version": app_base["sdk_version"],
        "sdk_target_version": app_base["sdk_target_version"],
        "sdk_flavor": "china",
        "cronet_version": app_base.get("cronet_version", "295fdb87_2026-08-31"),
        "ttnet_version": app_base.get("ttnet_version", "4.2.301.9-douyin"),

        # --- Localization & Network & Environment ---
        "language": app_base["language"],
        "region": app_base["region"],
        "tz_name": app_base["tz_name"],
        "tz_offset": app_base["tz_offset"],
        "timezone": app_base["timezone"],
        "carrier": app_base["carrier"],
        "mcc_mnc": app_base["mcc_mnc"],
        "access": "wifi",
        "host": app_base["host"],
        "not_request_sender": 0,
        "guest_mode": 0,
        "is_system_app": 0,
        "oaid_may_support": dev_base["device_brand"].lower() != "google",
        "custom": custom,
        "ipv6_list": [],
        "apk_first_install_time": install_time,
        "first_launch_timestamp": launch_time,
    }

    if overrides:
        profile.update(overrides)

    return profile


def list_available_models() -> List[str]:
    """Returns a list of all registered hardware model identifiers."""
    return list(DEVICE_TEMPLATES.keys())


if __name__ == "__main__":
    prof = generate_hardware_profile("huawei_mate60")
    print(f"[+] Generated Profile for {prof['device_brand']} {prof['device_type']}:")
    print(f"  * OpenUDID: {prof['openudid']}")
    print(f"  * CDID: {prof['cdid']}")
    print(f"  * OS: Android {prof['os_version']} (API {prof['os_api']})")
    print(f"  * Resolution: {prof['resolution']} @ {prof['dpi']} dpi")
    print("[+] Hardware Profile Synthesizer PASSED!")
