# -*- coding: utf-8 -*-
"""
ByteDance / Douyin X-Medusa Dynamic Challenge Signature Implementation
=====================================================================
Reverse-engineered from ByteDance libmetasec.so (v04.06.04-ml-android):
- Encapsulates multi-dimensional hardware telemetry into Protobuf v3
- Computes SM3 digests of normalized query string and request body
- Multi-round nonlinear permutation (XMXOR state schedule)
- Dynamic AES_V3 block encryption with temporal Khronos key schedule
- Emits standard Base64 encoded X-Medusa header
"""

import base64
import random
import time
from typing import Any, Dict, Optional, Tuple, Union

try:
    from .protobuf_models import (
        Device,
        Env,
        Medusa,
        MedushaAlgorithmCount,
        Report,
    )
    from .assets.extra_tables import (
        AES_V3,
        SM3,
        get_key_hash,
        hash_f13,
        md5sum,
        rl8,
    )
    from .xgorgon_signer import compute_xssstub_md5
except ImportError:
    from protobuf_models import (
        Device,
        Env,
        Medusa,
        MedushaAlgorithmCount,
        Report,
    )
    from assets.extra_tables import (
        AES_V3,
        SM3,
        get_key_hash,
        hash_f13,
        md5sum,
        rl8,
    )
    from xgorgon_signer import compute_xssstub_md5


def _xmxor_round_two(data: bytearray, key: bytes) -> bytearray:
    enc_data = bytearray(len(data))
    for i in range(len(data)):
        index = (i * 4) & 28
        d0 = key[index]
        d1 = key[index + 1]
        d2 = (rl8(data[i], 4) + d0) ^ d1
        d2 = ~d2
        d2 = (rl8(d2 & 0xFF, 3)) & 0xFF
        d2 += d1
        d2 = (d2 & 0xFF) ^ d0
        enc_data[-i - 1] = ~d2 & 0xFF
    return enc_data


def _xmxor_schedule(data: bytearray, key: bytes) -> bytearray:
    data = _xmxor_round_two(data, key)
    last_flag = data[-1] ^ data[-2]
    data0 = data[0]
    data[0] = (~last_flag + data[0]) & 0xFF
    data[1] = ((data[0] ^ data[-1] ^ 254) + data[1]) & 0xFF
    data[2] = (data[2] + ((last_flag - data0) ^ rl8(data[1], 3) ^ 2)) & 0xFF
    for i in range(len(data) - 4):
        temp = (rl8(data[i + 2], 3)) ^ data[i + 1] ^ (i + 3)
        data[i + 3] = (~temp + data[i + 3]) & 0xFF
    data[-1] ^= data[-2]
    s = sum(int(data[i + 1]) for i in range(len(data) - 1))
    data[0] = ((data[0] ^ data[1]) + s) & 0xFF
    return data


MEDUSA_CONFIG = {
    "fix": bytes([0x35]),
    "aes_key": b"\xf1Y3vvn\xa9\x8d4\xf3\x1b\x05z\x9d[\xe4",
    "aes_iv": b"\x1f\xe1\t\xa4\x12R\x83\xf4\x18\xde\x9e\x05\x1a\x96\x9e\x12",
    "signKey": b'\x8e\xbd\xfa8\x06\xec\xc5\xce\xe7\x94#\xe6\x02\x9e\xd8%@\xbc"\x18\xbb~\xae\xf7\x1c\xb6\x91\xf7\xaa\x8a\xa2\xf5',
}


def _build_medusa_protobuf(
    url: str,
    url_params: Dict[str, Any],
    devices: Dict[str, Any],
    data: Optional[Union[bytes, str, dict]],
    khronos: int,
    lanusk: str = "",
    data_type: Optional[str] = None
) -> Tuple[bytes, bytes, bytes]:
    body_md5 = compute_xssstub_md5(data=data, data_type=data_type).lower() if data else ""
    body_md5_bytes = bytes.fromhex(body_md5) if body_md5 else bytes(16)
    ts_bytes = khronos.to_bytes(4, "little")

    query_str = url.split("?")[1] if "?" in url else ""
    query_sm3 = SM3(query_str).digest()

    if lanusk and len(lanusk) > 0:
        lanusk_sm3 = SM3(bytes.fromhex(lanusk) + ts_bytes).digest()
        lanusk_hash = md5sum(
            lanusk_sm3 + body_md5_bytes + bytes.fromhex("84 96 77 9d db 6d bc b6 d4 15 0b f8 80 01 00 00")
        )
        psk_version = "1"
        query_body_hash_sm3 = SM3(query_str.encode("utf-8") + body_md5_bytes + b"1").digest()
    else:
        lanusk_hash = b""
        psk_version = "none"
        query_body_hash_sm3 = SM3(query_str.encode("utf-8") + body_md5_bytes + b"none").digest()

    did_str = str(devices.get("device_id", url_params.get("device_id", url_params.get("did", ""))))
    ver_name = str(devices.get("version_name", url_params.get("version_name", "40.5.0")))

    proto_data = Medusa(
        magic=bytearray(b"\xf7\xe8_\xfa\xd7\xd7\xdc;\xd6*\xc8pW\xcfa\x18"),
        version=3,
        rand=int(random.randint(0, 0xFFFFFFFF)),
        ms_app_id="1128",
        device_id=did_str,
        license_id="1588093228",
        app_version=ver_name,
        sdk_version_str="v04.06.04-ml-android",
        sdk_version=67503104,
        xg_seed_bytes=int(320).to_bytes(8, "little"),
        time=khronos,
        query_body_ts_hash=hash_f13(query_sm3, body_md5_bytes, ts_bytes, khronos),
        query_sm3=bytearray(query_sm3[:6]),
        request=MedushaAlgorithmCount(sign_count=111, report_count=10, setting_count=694367, unknown4=0, unknown5=586952199),
        sec_device_token="AXYQOS6n2m60x1fVZHIrH3iol",
        time2=khronos,
        lanusk_hash=lanusk_hash,
        query_body_hash_sm3=query_body_hash_sm3,
        psk_version=psk_version,
        call_type=312,
        env=Env(
            launch_time=random.randint(100, 120),
            unknown2=146331399,
            unknown3=146331396,
            unknown5=7,
            version="v04.06.04.03-bugfix",
            pid=random.randint(10001, 12000),
            device=Device(
                d1=1,
                collect_stat=2,
                aid="1128",
                device_id=did_str,
                sec_device_token="Ai6svO3PyrwDOUSmO6ZcResxu",
                app_version="!noperm!",
                battery=-888888,
                battery2=-888888,
                battery_health=3,
                battery_changed=-888888,
                network="!notset!",
                tz="Asia/Shanghai,8",
                lan="zh_CN",
                cpu=4,
                sdcard=255.25,
                sdcard_used=35.59,
                memory=3.47,
                memory2=3.47,
                data=255.18,
                data_used=42.18,
                os_version=str(devices.get("os_version", url_params.get("os_version", "12"))),
                brightness=41,
                volume=36,
                ts=int(time.time() * 1000),
                ts2=int(time.time() * 1000),
                ts3=int(time.time() * 1000),
                ts4=int(time.time() * 1000) + 2,
                usb=-1,
                hw_version=str(devices.get("device_model", url_params.get("device_type", "ALN-AL00"))),
                brand=str(devices.get("device_brand", url_params.get("device_brand", "HUAWEI"))),
                board=str(devices.get("device_model", url_params.get("device_type", "ALN-AL00"))),
                product_name=str(devices.get("device_model", url_params.get("device_type", "ALN-AL00"))),
                product_device=str(devices.get("device_manufacturer", devices.get("device_brand", "HUAWEI"))),
                product_manufacturer=str(devices.get("device_brand", "HUAWEI")),
                hardware=str(devices.get("device_brand", "HUAWEI")),
                unknown38=31,
            ),
            report=Report(
                time=devices.get("report_time", int(time.time())),
                state=-2,
                code=200,
                times=0,
                unknown6=0,
            ),
            app_version=ver_name,
        ),
        unknown24='{"cmr":16777216,"cmr2":16777216,"un_h":1879194040,"vpn":0,"kd":0,"fkd":3672518972,"pd":-1872573247,"dyn":"","do":0,"tk":true}',
    )
    return bytes(proto_data), query_sm3, proto_data.query_body_ts_hash


def encrypt_medusa(
    url: str,
    url_params: Dict[str, Any],
    device_context: Dict[str, Any],
    data: Optional[Union[bytes, str, dict]] = None,
    khronos: Optional[int] = None,
    lanusk: str = "",
    hash_rand: int = 0,
    xm_rand: int = 0,
    data_type: Optional[str] = None
) -> str:
    """
    Generates authentic X-Medusa dynamic challenge signature header.

    Args:
        url: Full URL string.
        url_params: Dictionary of parsed query parameters.
        device_context: Active hardware & version context.
        data: Optional request payload.
        khronos: Unix timestamp in seconds matching X-Khronos.
        lanusk: Optional session challenge salt.
        hash_rand: Optional random salt.
        xm_rand: Optional random salt.
        data_type: Content type string.

    Returns:
        Base64-encoded string representing authentic X-Medusa signature.
    """
    if khronos is None:
        khronos = int(time.time())

    proto_bytes, query_sm3, body_sm3 = _build_medusa_protobuf(
        url=url,
        url_params=url_params,
        devices=device_context,
        data=data,
        khronos=khronos,
        lanusk=lanusk,
        data_type=data_type,
    )

    hash_rand = hash_rand or int(random.randint(0, 0xFFFFFFFF))
    xm_rand = xm_rand or int(random.randint(0, 0xFFFFFFFF))

    key, seed = get_key_hash(MEDUSA_CONFIG["signKey"], hash_rand)
    scrambled = _xmxor_schedule(bytearray(proto_bytes), key)

    xg_seed = 320
    scrambled = xg_seed.to_bytes(8, "little") + scrambled
    scrambled = bytearray(scrambled[::-1])
    for i in range(len(scrambled)):
        scrambled[i] = scrambled[i] ^ seed[~i & 3]

    hash_rand_bytes = hash_rand.to_bytes(4, "little")
    check_bit = (query_sm3[0] & 63) << 14
    check_bit |= 0x18000001
    check_bit |= (body_sm3[0] & 63) << 8

    assembled = (
        MEDUSA_CONFIG["fix"]
        + xm_rand.to_bytes(4, "little")
        + check_bit.to_bytes(4, "little")
        + scrambled
        + hash_rand_bytes[2:]
    )

    encrypted = AES_V3(MEDUSA_CONFIG["aes_key"], khronos).encrypt(assembled, MEDUSA_CONFIG["aes_iv"])

    version_or = bytes()
    version = bytes.fromhex("03 00 00 00 f7 e8 5f fa d7 d7 dc 3b d6 2a c8 70 57 cf 61 18")
    for i in range(0, 20, 4):
        d = int.from_bytes(version[i : i + 4], "little")
        d ^= khronos
        version_or += d.to_bytes(4, "little")

    final_block = version_or + hash_rand_bytes[:2] + int(256).to_bytes(2, "little") + encrypted
    return base64.b64encode(final_block).decode("utf-8")


# Backward compatibility alias
gen_medusa = encrypt_medusa


if __name__ == "__main__":
    test_url = "https://aweme.snssdk.com/aweme/v1/aweme/detail/?aweme_id=7418611054483082546"
    test_params = {"aweme_id": "7418611054483082546", "device_id": "498537529423177"}
    test_dev = {"device_id": "498537529423177", "version_name": "40.5.0", "os_version": "12"}
    medusa_val = encrypt_medusa(test_url, test_params, test_dev, khronos=1789720000)
    print(f"[+] X-Medusa: {medusa_val[:40]}... (len: {len(medusa_val)})")
    assert len(medusa_val) > 100
    print("[+] X-Medusa Self-Test PASSED!")
