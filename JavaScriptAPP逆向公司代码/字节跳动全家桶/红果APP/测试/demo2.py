import base64
import json
import mimetypes
import random
import sys
import time
from pathlib import Path

import requests

from header import url_encode, xssstub_hash_md5_hex
from xgEncrypt import encrypt_gorgon
from xhEncrypt import encrypt_helios
from xmEncrypt import gen_medusa

UPLOAD_URL = "https://effect-platform-api.douyin.com/file/cam/v2/upload"
UPLOAD_PARAMS = {
    "ac": "WIFI",
    "iid": "2965853298528842",
    "device_id": "2965853298524746",
    "build_number": "16.3.0.2",
    "app_name": "effectcam",
    "channel": "App Store",
    "app_version": "16.3.0",
    "device_platform": "iphone",
    "app_language": "zh-Hans",
    "device_type": "iPhone9,1",
    "language": "zh-Hans",
    "sys_region": "US",
    "version_code": "16.3.0",
    "os_version": "15.8.2",
    "screen_width": "750",
    "aid": "1347",
    "mcc_mnc": "",
}
FIXED_HEADERS = {
    "User-Agent": "EffectCam 16.3.0 rv:16.3.0.2 (iPhone; iOS 15.8.2; zh-Hans_US) Cronet",
    "Accept-Encoding": "gzip, deflate",
    "bd-ticket-guard-version": "3",
    "bd-ticket-guard-iteration-version": "3",
    "bd-ticket-guard-client-data": "eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInJlcV9zaWduX3JlZSI6ImpSaDVjK2t2QzcxSFVxTGdCS1U1TE83ell2eWoxXC85UHMydUt4WWxPODRRPSIsInRpbWVzdGFtcCI6MTc3NTgyNjE2MCwidHNfc2lnbl9yZWUiOiJ0cy4xLjlmYzFlZTU0ZTIxOGFjY2Q5ZGU1MDVjMjQ0NmQ0ZGZiOWIxODhmYjhhNzQ5ZTEyMTc1MWQ2NDgxMDNlZTQ4NjVjNGZiZTg3ZDIzMTljZjA1MzE4NjI0Y2VkYTE0OTExY2E0MDZkZWRiZWJlZGRiMmUzMGZjZThkNGZhMDI1NzVkIn0=",
    "sdk-version": "2",
    "x-tt-token": "00f7ab5d80cd274b21719f288ca575c35204bc1c82c5d82676ae20e2362572c710425fb2fb0728604d070417f8273dc55ca09a41e7f91676da71e9455e9de281a0d766f693dbc671ff1bf508f4859a614afdf8a11bcca27876e7c8df181aadff20f90--0a490a202d38d8bce3008703b70c90fc1665546be5e235fac89bc7ad544c190e0ba06f8a1220d009a50ace2e1467b9ecb9b9a8e30c21d27ae53b37f7f9ecb4adc3313237fb7f18f6b4d309-3.0.1",
    "x-vc-bdturing-sdk-version": "3.7.4",
    "passport-sdk-version": "7.2.1-alpha.17-aweme",
    "bd-ticket-guard-ree-public-key": "BKGq+h1phtq1/IGSBvJaPwtn3eqRXRGn1ZnKEuAgCAEyBzfTpFFRgJYKH25dWOY3mFPcVRouuSvLVjgtq7DpFlc=",
    "x-tt-passport-mfa-token": "CjSnQLGWh4XfQjB/mzUMWc8ditphMIxQyX3WD1JUPnXTpVPo9bIOyHpAyuS22R+8JypN9MuXGkoKPAAAAAAAAAAAAABQSQsP+sycyvijCVe6QArzoGmOmkpzi1lpjaw9vgIu037VH62lZ3IkimM6MbBmCEkiBxD8to4OGPax0WwgAiIBA+c5aYw=",
    "x-bd-kmsv": "1",
    "x-tt-trace-id": "00-777cccc60da896d8850824aa7a3a0543-777cccc60da896d8-01",
    "Cookie": "d_ticket=2644eec5f822f6215ea78389c9f47146c3b6a; has_biz_token=false; is_staff_user=false; n_mh=pUcGn9NOGett3inVxmcGhTmQY2qyyuoLBF9wG8_80zU; odin_tt=fc83942b6ab9738d17d67feb38f507a55dda6f52a5a2bcbacd36a5d9bee73f3b72e9a624b740d74ca03a58bea17850df16578a150ae896db8245c80117b1d9c687f3f61a0139fd8e0fe98d9b9361034e; passport_assist_user=Cj35nSqO2qs9mxgnlYTQHUrjUWensE-XkuNlknr9-nNtWdbtZMc07lpQyanabpf5hhVVp0JiBB9jhpC69Z_JGkoKPAAAAAAAAAAAAABQScesa3oQsBx9Bf8LJ_hEc_AGddgNKupXdIquu_8c-GMTfWXQR8e5AYAqzCUW-nAVgRD8to4OGImv1lQgASIBAyCrK4I%3D; passport_csrf_token=629c8d2f1d8f9afb8f396d2f535a678e; passport_csrf_token_default=629c8d2f1d8f9afb8f396d2f535a678e; passport_mfa_token=CjSnQLGWh4XfQjB%2FmzUMWc8ditphMIxQyX3WD1JUPnXTpVPo9bIOyHpAyuS22R%2B8JypN9MuXGkoKPAAAAAAAAAAAAABQSQsP%2BsycyvijCVe6QArzoGmOmkpzi1lpjaw9vgIu037VH62lZ3IkimM6MbBmCEkiBxD8to4OGPax0WwgAiIBA%2Bc5aYw%3D; session_tlb_tag=sttt%7C19%7C96tdgM0nSyFxnyiMpXXDUv________-hfUk7n00K4qI5rPNnGNkLv-yRBSIL4EVhg4rNVMX3uHw%3D; sessionid=f7ab5d80cd274b21719f288ca575c352; sessionid_ss=f7ab5d80cd274b21719f288ca575c352; sid_guard=f7ab5d80cd274b21719f288ca575c352%7C1775797562%7C5184000%7CTue%2C+09-Jun-2026+05%3A06%3A02+GMT; sid_tt=f7ab5d80cd274b21719f288ca575c352; uid_tt=9bc61b5db4ccea88294accc5f6043d7c; uid_tt_ss=9bc61b5db4ccea88294accc5f6043d7c",
}
SIGNING_DEVICES = {
    "device_id": UPLOAD_PARAMS["device_id"],
    "iid": UPLOAD_PARAMS["iid"],
    "os_version": UPLOAD_PARAMS["os_version"],
    "version_name": UPLOAD_PARAMS["app_version"],
    "device_model": UPLOAD_PARAMS["device_type"],
    "device_type": UPLOAD_PARAMS["device_type"],
    "device_brand": "Apple",
    "device_manufacturer": "Apple",
}
HELIOS_CONTEXT = {
    "aid": "1128",
    "license_id": "1588093228",
}
MEDUSA_CONTEXT = {
    "ms_app_id": "1128",
    "license_id": "1588093228",
    "sdk_version_str": "v04.06.04-ml-android",
    "device_aid": "1128",
}


def build_request_url():
    return f"{UPLOAD_URL}?{url_encode(UPLOAD_PARAMS)}"


def parse_cli(argv):
    debug = False
    args = argv[1:]
    if args[:1] == ["--debug"]:
        debug = True
        args = args[1:]
    if len(args) != 1:
        raise ValueError("用法: python demo2.py [--debug] <file_path>")
    file_path = Path(args[0]).expanduser()
    if not file_path.exists() or not file_path.is_file():
        raise FileNotFoundError(f"文件不存在: {file_path}")
    return debug, file_path


def prepare_upload_request(file_path):
    content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    request = requests.Request(
        method="POST",
        url=build_request_url(),
        headers=FIXED_HEADERS.copy(),
        data={"type": "1"},
        files={"file": (file_path.name, file_path.read_bytes(), content_type)},
    )
    return request.prepare()


# demo2.py
def build_signature_headers(body, content_type):
    if isinstance(body, str):
        body = body.encode("utf-8")
    xg_rand = random.randint(0, 0xFFFF)
    khronos = int(time.time())
    ladon = base64.b64encode(khronos.to_bytes(4, "big")).decode()
    argus = base64.b64encode(khronos.to_bytes(4, "little")).decode()
    query = url_encode(UPLOAD_PARAMS)
    signed_url = build_request_url()
    
    req_aid = UPLOAD_PARAMS.get("aid", "1128")
    platform = UPLOAD_PARAMS.get("device_platform", "android")
    sdk_version_str = MEDUSA_CONTEXT["sdk_version_str"]
    if platform == "iphone":
        sdk_version_str = sdk_version_str.replace("-android", "-ios")

    return {
        "x-khronos": str(khronos),
        "x-gorgon": encrypt_gorgon(body, query, khronos, xg_rand, content_type),
        "x-ladon": ladon,
        "x-argus": argus,
        "x-helios": encrypt_helios(khronos, rand=0, aid=req_aid, license_id=HELIOS_CONTEXT["license_id"]),
        "x-medusa": gen_medusa(
            signed_url,
            UPLOAD_PARAMS,
            SIGNING_DEVICES,
            body,
            khronos=khronos,
            lanusk="",
            dataType=content_type,
            aid=req_aid,
            license_id=MEDUSA_CONTEXT["license_id"],
            sdk_version_str=sdk_version_str
        ),
        "x-ss-stub": xssstub_hash_md5_hex(body, dataType=content_type),
    }


def print_response(response):
    print(f"HTTP {response.status_code}")
    try:
        print(json.dumps(response.json(), ensure_ascii=False, indent=2))
    except ValueError:
        print(response.text)


def decode_bd_ticket_guard_client_data():
    raw = FIXED_HEADERS["bd-ticket-guard-client-data"]
    payload = json.loads(base64.b64decode(raw))
    timestamp = payload.get("timestamp")
    current = int(time.time())
    return {
        "timestamp": timestamp,
        "current_timestamp": current,
        "age_seconds": None if timestamp is None else current - int(timestamp),
        "payload": payload,
    }


def build_debug_report(file_path):
    prepared = prepare_upload_request(file_path)
    signature_headers = build_signature_headers(prepared.body, prepared.headers["Content-Type"])
    bd_ticket = decode_bd_ticket_guard_client_data()
    request_aid = UPLOAD_PARAMS["aid"]
    mismatches = []
    if HELIOS_CONTEXT["aid"] != request_aid:
        mismatches.append("x-helios aid mismatch")
    if MEDUSA_CONTEXT["ms_app_id"] != request_aid:
        mismatches.append("x-medusa ms_app_id mismatch")
    if MEDUSA_CONTEXT["device_aid"] != request_aid:
        mismatches.append("x-medusa device aid mismatch")
    if "android" in MEDUSA_CONTEXT["sdk_version_str"] and UPLOAD_PARAMS["device_platform"] != "android":
        mismatches.append("x-medusa sdk_version_str platform mismatch")
    if bd_ticket["age_seconds"] is not None and bd_ticket["age_seconds"] > 300:
        mismatches.append("bd-ticket-guard-client-data timestamp stale")
    return {
        "request": {
            "url": prepared.url,
            "content_type": prepared.headers["Content-Type"],
            "body_length": len(prepared.body or b""),
            "x_ss_stub": xssstub_hash_md5_hex(prepared.body, dataType=prepared.headers["Content-Type"]),
        },
        "signature_headers": signature_headers,
        "bd_ticket_guard_client_data": bd_ticket,
        "hardcoded_context": {
            "request_aid": request_aid,
            "request_platform": UPLOAD_PARAMS["device_platform"],
            "helios": HELIOS_CONTEXT,
            "medusa": MEDUSA_CONTEXT,
        },
        "mismatches": mismatches,
    }


def send_upload(file_path, session=None):
    prepared = prepare_upload_request(file_path)
    prepared.headers.update(build_signature_headers(prepared.body, prepared.headers["Content-Type"]))
    client = session or requests.Session()
    response = client.send(prepared, timeout=30)
    return response


def main(argv=None):
    argv = argv or sys.argv
    try:
        debug, file_path = parse_cli(argv)
    except (ValueError, FileNotFoundError) as exc:
        print(str(exc))
        return 1
    if debug:
        print(json.dumps(build_debug_report(file_path), ensure_ascii=False, indent=2))
        return 0
    response = send_upload(file_path)
    print_response(response)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
# E:\so文件大合集\字节跳动产品\抖音  40.1.0
# python demo2.py E:\so文件大合集\字节跳动产品\抖音  40.1.0\libmetasec_ml.so