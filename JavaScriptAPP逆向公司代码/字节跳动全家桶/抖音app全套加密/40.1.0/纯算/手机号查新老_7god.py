# -*- encoding: utf-8 -*-
import time
import json
import os
import re
import argparse
import html
import hashlib
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from loguru import logger
from curl_cffi import requests

# 引入基础 6 签名算法与 Ticket-Guard 类
from demo import generate_signatures
from bd_ticket_guard import tg_signer

# 设备缓存文件路径
DEVICE_CACHE_FILE = "device_cache.json"
# 顺序消耗设备池：设备列表 JSON 文件路径和已用索引文件
DEVICE_FILE = os.getenv("DOUYIN_DEVICE_FILE", "")
DEVICE_INDEX_FILE = "device_index.json"

MANUAL_DEVICE_DATA = {
    "iid": "2838290851722867",
    "device_id": "2825063062062503",
    "secDeviceToken": "ApKZg6SVWs3lp58hXDeQQXhOD",
    "device_token": "AAA27NYRTJ67ZE4ARYFKFAXDIFL2CFSA2OAQAMZDF2M4MNREPDBKN7FGXPP2EO3MWUJLXCZEVWYGV3WHTIVCGKLAH7BW7XBLXSDIWDSDTDOCXMO4L4JKEDXVZS44U2WYIUJ5XG3XFAZF64GCW6JV47Y",
    "channel": "huawei_1128_64",
    "os_version": "13",
    "os_api": 33,
    "device_model": "SM-G780G",
    "device_type": "SM-G780G",
    "device_brand": "samsung",
    "device_manufacturer": "samsung",
    "cpu_abi": "arm64-v8a",
    "density_dpi": 480,
    "display_density": "xxhdpi",
    "resolution": "1080*2267",
    "rom": "TP1A.220624.014",
    "rom_version": "TP1A.220624.014.G780GXXSFEYC1",
    "cdid": "67af36e4-fb19-4449-8a87-cc03892b9198",
    "openudid": "5269d4cb397e9e6d",
    "clientudid": "3a0d84b3-c83a-4365-8b12-afcda0963c2e",
    "serial_number": "",
    "sim_serial_number": None,
    "launcherReferrer": "com.android.settings",
    "fingerprint": "samsung/r8qxx/r8q:13/TP1A.220624.014/G780GXXSFEYC1:user/release-keys",
    "platform": "bengal",
    "event": "caijing_initialization",
}

DEFAULT_PROXY_IP = os.getenv("DOUYIN_PROXY", "")
DEFAULT_PROXY_API = os.getenv("DOUYIN_PROXY_API", "https://dps.kdlapi.com/api/getdps/?secret_id=oi8ju1u5zuqnjtnnnbmt&signature=cg0m1khczvq2sgaqxngygmjpm4tyuj8f&num=1&format=text&sep=1&f_auth=1&generateType=1")

APP_VERSION_NAME = "40.1.0"
APP_VERSION_CODE = "400100"
MANIFEST_VERSION_CODE = "400101"
UPDATE_VERSION_CODE = "40109900"
PASSPORT_SDK_VERSION = "60653"
SEC_SDK_VERSION = "67764224"
TTNET_SDK_VERSION = "4.2.301.7-douyin"
AUTH_SDK_VERSION = "4.7.4"
VERIFY_SDK_VERSION = "4.2.0.cn"
CRONET_VERSION = "e6bfb5f9_2026-08-07"
TTNET_VERSION = "4.2.301.7-douyin"
PASSPORT_SUPPORT_FLOW = "choose_account,captcha,real_name_check,verify"
AWEME_TTNET_UA = "TTNetVersion:e6bfb5f9 2026-08-07 QuicVersion:92fba84e 2026-08-05"
AWEME_OKHTTP_VERSION = "4.2.210.13-douyin"


def extract_build_id(device_data):
    for key in ('build_id', 'build', 'fingerprint', 'rom_version'):
        value = str(device_data.get(key, '') or '')
        if not value:
            continue
        if key == 'fingerprint':
            parts = value.split('/')
            if len(parts) >= 4 and ':' in parts[2] and parts[3]:
                return parts[3].split(':')[0]
            if len(parts) >= 5 and parts[4]:
                return parts[4].split(':')[0]
        if key == 'rom_version':
            parts = value.split()
            for part in parts:
                if re.match(r'^[A-Z]{2,}\d[A-Z0-9.]+$', part):
                    return part
        match = re.search(r'\b([A-Z]{2,}\d[A-Z0-9.]+)\b', value)
        if match:
            return match.group(1)
    return 'TP1A.220624.014'


def build_aweme_user_agent(
    device_type,
    os_version,
    build_id='TP1A.220624.014',
    app_version_code=None,
):
    version_code = str(app_version_code or APP_VERSION_CODE)
    return (
        f"com.ss.android.ugc.aweme/{version_code} (Linux; U; Android {os_version}; "
        f"zh_CN_#Hans; {device_type}; Build/{build_id}; Cronet/{AWEME_TTNET_UA})"
    )


def build_x_security_argus(dev):
    channel = str((dev or {}).get('channel') or MANUAL_DEVICE_DATA.get('channel') or 'huawei_1128_64')
    app_version_name = str((dev or {}).get('version_name') or APP_VERSION_NAME)
    return (
        f"BridgeNetworkRequest/unknown aid/1128/{channel}/Android/{app_version_name}/h5/213 "
        "https://api.amemv.com/ucenter_web/app/aweme/account_rebind_auth_verify"
    )


def normalize_app_version(devices, dev):
    if not devices or not dev:
        return devices, dev

    app_version_name = str(dev.get('app_version_name_override') or APP_VERSION_NAME)
    app_version_code = str(dev.get('app_version_code_override') or APP_VERSION_CODE)
    manifest_version_code = str(dev.get('manifest_version_code_override') or MANIFEST_VERSION_CODE)
    update_version_code = str(dev.get('update_version_code_override') or UPDATE_VERSION_CODE)
    ua = build_aweme_user_agent(
        dev.get('device_type', ''),
        dev.get('os_version', ''),
        dev.get('build_id', 'TP1A.220624.014'),
        app_version_code=app_version_code,
    )
    devices['user-agent'] = ua
    dev['ua'] = ua
    dev['version_code'] = app_version_code
    dev['version_name'] = app_version_name
    dev['app_version'] = app_version_name
    dev['manifest_version_code'] = manifest_version_code
    dev['update_version_code'] = update_version_code
    dev['okhttp_version'] = AWEME_OKHTTP_VERSION
    dev['ttNet'] = AWEME_TTNET_UA
    return devices, dev


def build_device_from_data(device_data):
    devices = {
        "device_id": device_data['device_id'],
        "iid": device_data['iid'],
        "device_token": device_data['device_token'],
        "user-agent": build_aweme_user_agent(
            device_data['device_type'],
            device_data['os_version'],
            extract_build_id(device_data)
        )
    }

    dev = {
        'os': 'Android',
        'device_platform': 'android',
        'device_type': device_data['device_type'],
        'device_brand': device_data['device_brand'],
        'os_api': str(device_data['os_api']),
        'os_version': str(device_data['os_version']),
        'openudid': device_data.get('openudid', ''),
        'resolution': str(device_data['resolution']).replace('×', '*'),
        'dpi': str(device_data.get('density_dpi') or device_data.get('dpi') or ''),
        'cdid': device_data['cdid'],
        'uuid': device_data.get('uuid', device_data['cdid']),
        'clientudid': device_data.get('clientudid', ''),
        'rom': device_data.get('rom', ''),
        'rom_version': device_data.get('rom_version', ''),
        'build_id': extract_build_id(device_data),
        'mcc_mnc': '46007',
        'host_abi': device_data.get('cpu_abi', 'arm64-v8a'),
        'mac': '6e:ae:33:2b:97:78',
        'sig_hash': '2b0f3d21b36fbad2da702dd9a4d73711',
        'release_build': '44d779a9-4fb0-47e0-a78e-944a128cbdbf',
        'req_id': 'e70f81b4-0afc-448e-823a-47e5923f5a77',
        'device_id': device_data['device_id'],
        'iid': device_data['iid'],
        'x_tt_dt': device_data['device_token'],
        'aid': '1128',
        'app_name': 'aweme',
        'channel': device_data['channel'],
        'version_code': APP_VERSION_CODE,
        'version_name': APP_VERSION_NAME,
        'manifest_version_code': MANIFEST_VERSION_CODE,
        'update_version_code': UPDATE_VERSION_CODE,
        'okhttp_version': AWEME_OKHTTP_VERSION,
        'ttNet': AWEME_TTNET_UA,
        'ua': build_aweme_user_agent(
            device_data['device_type'],
            device_data['os_version'],
            extract_build_id(device_data)
        ),
        'cookies': f'store-region=cn-sd; store-region-src=did; install_id={device_data["iid"]}; ttreq=1$794c271e69552254c008f8c603aba754ddcde209; passport_csrf_token=d735ac889879c26e2f8f2a247fbd855d; passport_csrf_token_default=d735ac889879c26e2f8f2a247fbd855d; odin_tt=e5bdf7f14d96b64421c895e931a9d909572502318ebc8b0f607cbd6d37b42ee995ac7ff0b1c50236718309918403a129985cf2d54212260bde8bb1902b24f80d30c196f79693c6d8d59c221dc919178c'
    }
    return normalize_app_version(devices, dev)


def http_request(method, url, proxys=None, **kwargs):
    request_proxies = proxys or {'http': '', 'https': ''}
    kwargs.setdefault('http_version', 2)
    kwargs.setdefault('verify', False)
    return requests.request(method=method, url=url, proxies=request_proxies, **kwargs)


def call_7god_sign(url, params, devices, data_payload, headers, scene):
    try:
        sign_result = generate_signatures(
            surl=url,
            params=params,
            devices=devices,
            data=data_payload,
            common=None,
            header=headers,
            lanusk=""
        )

        signed_headers = sign_result.get('headers', {})
        signed_headers['x-ss-req-ticket'] = str(sign_result['khronos'] * 1000)

        signed_keys = sorted(k for k in signed_headers if str(k).lower().startswith('x-'))
        logger.debug(f"【算法签名成功 - {scene}】: {signed_keys}")

        return {
            'message': 'success',
            'data': {
                'signed_url': sign_result['signed_url'],
                'headers': signed_headers
            }
        }
    except Exception as exc:
        logger.error(f"【算法签名失败 - {scene}】: {exc}")
        return {
            'message': 'error',
            'data': {
                'error_code': 'sign_error',
                'description': f'算法签名失败: {str(exc)[:80]}',
                'retryable': False
            }
        }


def log_request_snapshot(scene, url, params, body, headers):
    snapshot = {
        "url": url,
        "ua": headers.get("User-Agent") or headers.get("user-agent"),
        "x_security_argus": headers.get("x-security-argus"),
        "passport_sdk_header": headers.get("passport-sdk-version"),
        "verify_sdk_header": headers.get("x-vc-bdturing-sdk-version"),
        "version_name": params.get("version_name"),
        "version_code": params.get("version_code"),
        "manifest_version_code": params.get("manifest_version_code"),
        "update_version_code": params.get("update_version_code"),
        "cronet_version": params.get("cronet_version"),
        "ttnet_version": params.get("ttnet_version"),
        "passport_sdk_param": params.get("passport-sdk-version"),
        "ttnet_sdk_body": body.get("ttnet_sdk_version") if isinstance(body, dict) else "",
        "auth_sdk_body": body.get("auth_sdk_version") if isinstance(body, dict) else "",
        "sec_sdk_body": body.get("sec_sdk_version") if isinstance(body, dict) else "",
        "verify_sdk_body": body.get("verify_sdk_version") if isinstance(body, dict) else "",
        "channel": params.get("channel"),
        "device_type": params.get("device_type"),
        "device_brand": params.get("device_brand"),
        "os_api": params.get("os_api"),
        "os_version": params.get("os_version"),
        "host_abi": params.get("host_abi"),
        "first_launch_timestamp": params.get("first_launch_timestamp"),
        "body_keys": sorted(body.keys()) if isinstance(body, dict) else [],
        "param_keys": sorted(params.keys()),
        "header_keys": sorted(headers.keys()),
    }
    logger.info(f"【请求参数快照 - {scene}】: {json.dumps(snapshot, ensure_ascii=False)}")


def py_account_password(val: str, code: '86', pwd=False) -> dict:
    if pwd:
        bytes_val = bytes(val, encoding='utf-8')
    else:
        bytes_val = bytes(f'+{code} ' + val, encoding='utf-8')
    new_val = ""
    for i in bytes_val:
        new_val += hex(i ^ 5)[2:]
    return new_val


def query_account(
    devices,
    dev={},
    mobile="",
    area_code="86",
    proxys=None,
    request_shape="android",
    dump_request=False,
):
    request_ts = int(time.time())
    request_ticket = request_ts * 1000

    host_domain = "api5-normal-lq.amemv.com"
    url = f"https://{host_domain}/passport/safe/query_account/"

    headers = {
        'host': host_domain,
        'user-agent': dev["ua"],
        'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'sdk-version': '2',
        'passport-sdk-version': PASSPORT_SDK_VERSION,
        'x-vc-bdturing-sdk-version': VERIFY_SDK_VERSION,
        'x-tt-request-tag': 's=0;p=0',
        'x-tt-ttnet-origin-host': host_domain,
        'x-ss-dp': '1128',
        'x-bd-kmsv': '1',
        'accept-encoding': 'gzip, deflate, br',
        'cookie': f'install_id={dev["iid"]}; store-region=cn-hb;'
    }

    params = {
        'passport-sdk-version': PASSPORT_SDK_VERSION,
        'request_from_account_sdk': '1',
        'is_from_ttaccountsdk': '1',
        'iid': dev['iid'],
        'device_id': dev['device_id'],
        'ac': 'wifi',
        'channel': dev['channel'],
        'aid': dev['aid'],
        'app_name': dev['app_name'],
        'version_code': dev['version_code'],
        'version_name': dev['version_name'],
        'device_platform': 'android',
        'os': 'android',
        'ssmix': 'a',
        'device_type': dev['device_type'],
        'device_brand': dev['device_brand'],
        'language': 'zh',
        'os_api': dev['os_api'],
        'os_version': dev['os_version'],
        'manifest_version_code': dev['manifest_version_code'],
        'resolution': dev['resolution'],
        'dpi': dev['dpi'],
        'update_version_code': dev['update_version_code'],
        '_rticket': str(request_ticket),
        'package': 'com.ss.android.ugc.aweme',
        'mcc_mnc': dev['mcc_mnc'],
        'first_launch_timestamp': str(dev.get('first_launch_timestamp') or request_ts),
        'last_deeplink_update_version_code': '0',
        'cpu_support64': 'true',
        'host_abi': 'arm64-v8a',
        'is_guest_mode': '0',
        'app_type': 'normal',
        'minor_status': '0',
        'appTheme': 'light',
        'is_preinstall': '0',
        'need_personal_recommend': '1',
        'is_android_pad': '0',
        'is_android_fold': '0',
        'ts': str(request_ts),
        'cdid': dev['cdid'],
        'cronet_version': CRONET_VERSION,
        'ttnet_version': TTNET_VERSION,
        'use_store_region_cookie': '1',
    }

    body = {
        'is_vcd': '1',
        'reg_cookie_opt': 'true',
        'ttnet_sdk_version': TTNET_SDK_VERSION,
        'auth_sdk_version': AUTH_SDK_VERSION,
        'enter_from': 'recover',
        'hide_user_name_v3': '1',
        'mix_mode': '1',
        'area_code': area_code,
        'account_app_language': 'zh',
        'mobile': py_account_password(mobile, area_code),
        'language': 'zh',
        'query_type': '0',
        'multi_login': '1',
        'account_api_standard': 'emo_douyin_account_recover',
        'scene': 'find_account',
        'sec_sdk_version': SEC_SDK_VERSION,
        'account_sdk_source': 'app',
        'passport_support_flow': PASSPORT_SUPPORT_FLOW,
        'verify_sdk_version': VERIFY_SDK_VERSION
    }

    if dump_request:
        log_request_snapshot('query_account', url, params, body, headers)

    post_payload = urlencode(body).encode('utf-8')

    sign_result = call_7god_sign(url, params, devices, post_payload, headers, 'query_account')
    if sign_result.get('message') == 'error':
        return sign_result

    try:
        response = http_request(
            "post",
            url=sign_result['data']['signed_url'],
            proxys=proxys,
            headers=sign_result['data']['headers'],
            data=post_payload,
            timeout=15
        )
        result = response.json()
    except Exception as e:
        return {'message': 'error', 'data': {'error_code': 'request_error', 'description': str(e), 'retryable': True}}

    return result


def send_code_from_1py(proxys=None):
    """直接读取同级目录下的 正式.py 并发起网络请求"""
    try:
        import importlib
        mod_1 = importlib.import_module("1")
        
        url = getattr(mod_1, "url")
        headers = getattr(mod_1, "headers")
        cookies = getattr(mod_1, "cookies")
        body = getattr(mod_1, "body")

        logger.info("【执行 send_code (正式.py)】: 正在发送请求...")
        resp = http_request(
            "post",
            url=url,
            headers=headers,
            cookies=cookies,
            data=body,
            proxys=proxys,
            timeout=15
        )
        res_json = resp.json()
        logger.info(f"【send_code 响应结果】: {res_json}")
        return res_json
    except Exception as e:
        logger.error(f"【调用 正式.py 异常】: {e}")
        return {'message': 'error', 'data': {'description': str(e)}}


def get_device_from_api():
    url = "http://111.170.6.113:9000/api/device/pop"
    headers = {
        'Accept': '*/*',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
        'Cookie': 'http_Path=%2Fwww%2Fwwwroot%2F7god',
        'Proxy-Connection': 'keep-alive',
        'Referer': 'http://111.170.6.113:9000/dashboard',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36 Edg/148.0.0.0',
        'authorization': 'Bearer sk-demo-change-me',
    }

    try:
        response = http_request("get", url, headers=headers, timeout=20)
        result = response.json()

        if result['code'] == 0 and result['message'] == 'success':
            raw_device_data = result.get('data', {}).get('device_data', {})
            if isinstance(raw_device_data, str):
                device_data = json.loads(raw_device_data)
            elif isinstance(raw_device_data, dict):
                device_data = raw_device_data
            else:
                device_data = result.get('data', {})
            logger.success(f"【获取设备成功】: device_id={device_data['device_id']}, iid={device_data['iid']}")
            return build_device_from_data(device_data)
        else:
            logger.error(f"【获取设备失败】: {result}")
            return None, None
    except Exception as e:
        logger.error(f"【获取设备异常】: {e}")
        return None, None


def get_device_from_manual():
    devices, dev = build_device_from_data(MANUAL_DEVICE_DATA)
    logger.success(f"【使用手填设备】: device_id={devices['device_id']}, iid={devices['iid']}")
    return devices, dev


def get_device_from_file(device_file):
    try:
        with open(device_file, 'r', encoding='utf-8') as f:
            device_list = json.load(f)
    except Exception as e:
        logger.error(f"【设备文件加载失败】: {e}")
        return None, None

    total = len(device_list)
    index = 0
    if os.path.exists(DEVICE_INDEX_FILE):
        try:
            with open(DEVICE_INDEX_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                index = int(data.get('index', 0))
        except Exception:
            index = 0

    if index >= total:
        logger.error(f"【设备池已耗尽】: 共 {total} 个设备，已全部使用完毕")
        return None, None

    device_data = device_list[index]

    try:
        with open(DEVICE_INDEX_FILE, 'w', encoding='utf-8') as f:
            json.dump({'index': index + 1, 'total': total}, f)
    except Exception as e:
        logger.warning(f"【设备索引保存失败】: {e}")

    logger.success(
        f"【文件设备 {index + 1}/{total}】: "
        f"device_id={device_data['device_id']}, iid={device_data['iid']}, "
        f"机型={device_data.get('device_model', '')}"
    )
    return build_device_from_data(device_data)


def load_device_cache():
    if os.path.exists(DEVICE_CACHE_FILE):
        try:
            with open(DEVICE_CACHE_FILE, 'r', encoding='utf-8') as f:
                cache = json.load(f)
                logger.info(f"【加载缓存】: 使用次数 {cache['use_count']}/{cache['max_use_count']}")
                return cache
        except Exception as e:
            logger.error(f"【加载缓存失败】: {e}")
    return {
        'devices': None,
        'dev': None,
        'use_count': 0,
        'max_use_count': 5
    }


def save_device_cache(cache):
    try:
        with open(DEVICE_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"【保存缓存失败】: {e}")


def mask_url_secret(url):
    try:
        parts = urlsplit(str(url))
        masked_pairs = []
        for key, value in parse_qsl(parts.query, keep_blank_values=True):
            if key.lower() in {'apikey', 'pwd', 'password', 'token', 'key', 'session'}:
                value = '***'
            masked_pairs.append((key, value))
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(masked_pairs), parts.fragment))
    except Exception:
        return '<proxy_api>'


def mask_proxy_url(proxy_url):
    proxy_url = str(proxy_url or '')
    try:
        parts = urlsplit(proxy_url)
        if parts.username or parts.password:
            host = parts.hostname or ''
            port = f":{parts.port}" if parts.port else ''
            return urlunsplit((parts.scheme, f"***:***@{host}{port}", parts.path, parts.query, parts.fragment))
    except Exception:
        pass
    return proxy_url


def normalize_proxy_api_url(url):
    return html.unescape(str(url or '').strip())


def infer_proxy_scheme(proxy_api_url='', default_scheme='http'):
    proxy_api_url = normalize_proxy_api_url(proxy_api_url)
    try:
        query = dict(parse_qsl(urlsplit(proxy_api_url).query, keep_blank_values=True))
    except Exception:
        query = {}

    protocol = str(query.get('protocol') or query.get('httptype') or '').lower()
    if protocol in {'s5', 'socks5', 'socks'}:
        return 'socks5h'
    if protocol in {'s4', 'socks4'}:
        return 'socks4'
    if protocol in {'https'}:
        return 'https'
    return default_scheme


def extract_proxy_text(payload):
    if payload is None:
        return ''

    if isinstance(payload, str):
        return payload.strip()

    if isinstance(payload, list):
        parts = [extract_proxy_text(item) for item in payload]
        return '\n'.join(part for part in parts if part)

    if isinstance(payload, dict):
        for key in ('proxy', 'ipport', 'addr', 'address'):
            value = payload.get(key)
            if value:
                return str(value).strip()

        ip = payload.get('ip') or payload.get('host')
        port = payload.get('port')
        if ip and port:
            return f'{ip}:{port}'

        for key in ('data', 'result', 'list'):
            value = payload.get(key)
            if value:
                return extract_proxy_text(value)

    return ''


def fetch_proxy_from_api(proxy_api_url, timeout=15):
    proxy_api_url = normalize_proxy_api_url(proxy_api_url)
    if not proxy_api_url:
        return {
            'message': 'error',
            'data': {
                'error_code': 'proxy_api_empty',
                'description': '代理 API 为空',
                'retryable': False
            }
        }

    logger.info(f"【代理API】: 拉取动态代理 {mask_url_secret(proxy_api_url)}")
    try:
        response = http_request("get", proxy_api_url, timeout=timeout)
        text = response.text.strip()
    except Exception as exc:
        logger.error(f"【代理API请求失败】: {exc}")
        return {
            'message': 'error',
            'data': {
                'error_code': 'proxy_api_request_error',
                'description': f'代理 API 请求失败: {str(exc)[:120]}',
                'retryable': True
            }
        }

    if response.status_code != 200:
        logger.error(f"【代理API HTTP异常】: status={response.status_code}, body={text[:200]}")
        return {
            'message': 'error',
            'data': {
                'error_code': 'proxy_api_http_error',
                'description': f'代理 API HTTP {response.status_code}',
                'retryable': True
            }
        }

    proxy_text = ''
    try:
        payload = response.json()
        success = payload.get('success') if isinstance(payload, dict) else None
        code = payload.get('code') if isinstance(payload, dict) else None
        msg = payload.get('msg') if isinstance(payload, dict) else ''
        proxy_text = extract_proxy_text(payload)
        if isinstance(payload, dict) and success is False:
            logger.error(f"【代理API返回失败】: code={code}, msg={msg}")
            return {
                'message': 'error',
                'data': {
                    'error_code': 'proxy_api_response_error',
                    'description': f'代理 API 返回失败: code={code}, msg={msg}',
                    'retryable': True
                }
            }
    except ValueError:
        proxy_text = text

    if not proxy_text:
        logger.error(f"【代理API无可用代理】: body={text[:200]}")
        return {
            'message': 'error',
            'data': {
                'error_code': 'proxy_api_empty_result',
                'description': '代理 API 未返回可用代理',
                'retryable': True
            }
        }

    logger.info(f"【代理API获取成功】: {proxy_text.splitlines()[0].strip()}")
    return {
        'message': 'success',
        'data': {
            'proxy_text': proxy_text,
            'proxy_scheme': infer_proxy_scheme(proxy_api_url)
        }
    }


def build_proxy(proxy_ip, proxy_scheme='http'):
    proxy_ip = str(proxy_ip or '').strip()
    if not proxy_ip:
        logger.warning("【代理未配置】: proxy_ip 为空")
        return None

    proxy_scheme = str(proxy_scheme or 'http').strip().lower()
    if proxy_scheme == 's5':
        proxy_scheme = 'socks5h'

    if '@' in proxy_ip and not proxy_ip.startswith(('http://', 'https://', 'socks4://', 'socks5://', 'socks5h://')):
        host_port, auth = proxy_ip.split('@', 1)
        if ':' in host_port and ':' in auth:
            user, password = auth.split(':', 1)
            proxy_url = f"{proxy_scheme}://{user}:{password}@{host_port}"
            logger.info(f"【使用代理】: {host_port} (协议: {proxy_scheme}, 用户: {user})")
        else:
            proxy_url = f"{proxy_scheme}://{proxy_ip}"
            logger.info(f"【使用代理】: {proxy_ip} (协议: {proxy_scheme})")
    elif ':' in proxy_ip and proxy_ip.count(':') == 3:
        parts = proxy_ip.split(':')
        proxy_url = f"{proxy_scheme}://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
        logger.info(f"【使用代理】: {parts[0]}:{parts[1]} (协议: {proxy_scheme}, 用户: {parts[2]})")
    elif not proxy_ip.startswith(('http://', 'https://', 'socks4://', 'socks5://', 'socks5h://')):
        proxy_url = f"{proxy_scheme}://{proxy_ip}"
        logger.info(f"【使用代理】: {proxy_ip} (协议: {proxy_scheme})")
    else:
        proxy_url = proxy_ip
        logger.info(f"【使用代理】: {proxy_ip}")

    return {'http': proxy_url, 'https': proxy_url}


def build_proxy_candidates(proxy_text, allow_direct_fallback=False, proxy_scheme='http'):
    parts = [part.strip() for part in re.split(r'[\r\n,;]+', str(proxy_text or '')) if part.strip()]
    candidates = []
    for part in parts:
        proxy = build_proxy(part, proxy_scheme=proxy_scheme)
        if proxy:
            candidates.append(proxy)

    if not candidates:
        logger.warning("【代理未配置】: 没有可用代理候选")

    if allow_direct_fallback:
        candidates.append(None)
        logger.info("【代理兜底】: 已显式允许，代理失败时允许临时直连重试")
    elif candidates:
        logger.info("【代理兜底】: 默认禁用自动直连；如需代理失败后直连，请加 --allow-direct-fallback")

    return candidates


def load_proxy_candidates_from_api(proxy_api_url, max_refresh=3, refresh_delay=1.5, allow_direct_fallback=False):
    max_refresh = max(1, int(max_refresh or 1))
    for refresh_attempt in range(1, max_refresh + 1):
        proxy_api_result = fetch_proxy_from_api(proxy_api_url)
        if proxy_api_result.get('message') == 'success':
            return build_proxy_candidates(
                proxy_api_result['data']['proxy_text'],
                allow_direct_fallback=allow_direct_fallback,
                proxy_scheme=proxy_api_result['data'].get('proxy_scheme', 'http')
            )

        data = proxy_api_result.get('data', {})
        logger.warning(
            f"【代理API拉取失败 {refresh_attempt}/{max_refresh}】: "
            f"code={data.get('error_code')}, desc={data.get('description')}"
        )
        if refresh_attempt < max_refresh:
            time.sleep(max(0, float(refresh_delay or 0)))

    return []


def is_network_retryable(result):
    if not isinstance(result, dict) or result.get('message') != 'error':
        return False
    data = result.get('data', {})
    return bool(data.get('retryable'))


def select_realname_ticket(accounts):
    for account in accounts:
        if not isinstance(account, dict):
            continue
        ticket = account.get('not_login_ticket', '')
        if ticket and not account.get('reason') and str(account.get('account_status_code', '0')) == '0':
            return ticket, account

    for account in accounts:
        if isinstance(account, dict) and account.get('not_login_ticket'):
            return account['not_login_ticket'], account

    return '', {}


def get_device_with_cache(device_file=''):
    if device_file:
        devices, dev = get_device_from_file(device_file)
    else:
        devices, dev = get_device_from_manual()
        logger.info(f"【固定手填设备】: device_id={devices['device_id']}, iid={devices['iid']}")

    if not devices or not dev:
        return None, None

    devices, dev = normalize_app_version(devices, dev)
    return devices, dev


# 重点：完善 query_certification 函数，使其能无缝接收 正式.py 产出的 scene 和 mobile_ticket
def query_certification(not_login_ticket, devices, dev={}, proxys=None, scene="find_account", mobile_ticket=""):
    try:
        timestamp10 = int(time.time())
        timestamp13 = timestamp10 * 1000
        first_launch_ts = str(dev.get('first_launch_timestamp') or timestamp10)
        headers = {
            "Host": "aweme.snssdk.com",
            "user-agent": dev["ua"],
            "x-security-argus": build_x_security_argus(dev),
            "contenttype": "application/x-www-form-urlencoded",
            "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
            "sdk-version": "2",
            "passport-sdk-version": PASSPORT_SDK_VERSION,
            "x-vc-bdturing-sdk-version": VERIFY_SDK_VERSION,
            "x-ss-req-ticket": str(timestamp13),
            "x-tt-dt": devices['device_token'],
            "x-tt-request-tag": "s=0;p=0",
            "x-tt-ttnet-origin-host": "aweme.snssdk.com",
            "x-ss-dp": "1128",
            "x-bd-kmsv": "1",
            "accept-encoding": "gzip, deflate, br",
            "Cookie": dev['cookies'],
        }
        url = "https://aweme.snssdk.com/passport/safe/query_decision/"
        params = {
            "passport-sdk-version": PASSPORT_SDK_VERSION,
            "request_from_account_sdk": "1",
            "is_from_ttaccountsdk": "1",
            "account_flow": "verify",
            "verify_scene": scene,
            "not_login_ticket": not_login_ticket,
            "hide_mobile_by_region": "true",
            "multi_login": "1",
            "account_sdk_source": "app",
            "passport_support_flow": PASSPORT_SUPPORT_FLOW,
            "iid": dev['iid'],
            "device_id": dev['device_id'],
            "ac": "wifi",
            "channel": dev['channel'],
            "aid": dev['aid'],
            "app_name": dev['app_name'],
            "version_code": dev['version_code'],
            "version_name": dev['version_name'],
            "device_platform": dev['device_platform'],
            "os": dev['os'],
            "ssmix": "a",
            "device_type": dev['device_type'],
            "device_brand": dev['device_brand'],
            "language": "zh",
            "os_api": dev['os_api'],
            "os_version": dev['os_version'],
            "manifest_version_code": dev['manifest_version_code'],
            "resolution": dev['resolution'],
            "dpi": dev['dpi'],
            "update_version_code": dev['update_version_code'],
            "_rticket": str(timestamp13),
            "package": "com.ss.android.ugc.aweme",
            "mcc_mnc": dev['mcc_mnc'],
            "first_launch_timestamp": first_launch_ts,
            "last_deeplink_update_version_code": "0",
            "cpu_support64": "true",
            "host_abi": dev['host_abi'],
            "is_guest_mode": "0",
            "app_type": "normal",
            "minor_status": "0",
            "appTheme": "light",
            "is_preinstall": "0",
            "need_personal_recommend": "1",
            "is_android_pad": "0",
            "is_android_fold": "0",
            "is_pad_landscape": "0",
            "ts": str(timestamp10),
            "cdid": dev['cdid'],
            "cronet_version": CRONET_VERSION,
            "ttnet_version": TTNET_VERSION,
            "ttnet_sdk_version": TTNET_SDK_VERSION,
            "auth_sdk_version": AUTH_SDK_VERSION,
            "sec_sdk_version": SEC_SDK_VERSION,
            "verify_sdk_version": VERIFY_SDK_VERSION,
            "use_store_region_cookie": "1"
        }

        if mobile_ticket:
            params["mobile_ticket"] = mobile_ticket

        sign_result = call_7god_sign(url, params, devices, None, headers, 'query_certification')
        if sign_result.get('message') == 'error':
            return sign_result

        response = http_request(
            "get",
            url=sign_result['data']['signed_url'],
            proxys=proxys,
            headers=sign_result['data']['headers'],
            timeout=10
        )

        if response.status_code != 200:
            logger.error(f"实名决策查询HTTP错误: {response.status_code}")
            return {'message': 'error', 'data': {'description': f'HTTP {response.status_code}'}}

        try:
            return response.json()
        except Exception as json_err:
            logger.error(f"实名决策查询JSON解析失败: {json_err}")
            return {'message': 'error', 'data': {'description': f'JSON解析失败: {str(json_err)[:50]}', 'response_text': response.text[:200]}}

    except Exception as e:
        logger.error(f"实名决策查询异常: {e}")
        return {'message': 'error', 'data': {'description': f'异常: {str(e)[:50]}', 'retryable': True}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='手机号查新老并连贯查询实名状态')
    parser.add_argument('--mode', choices=('account', 'send_code'), default='send_code', help='模式: account(原查新老) 或 send_code(调用同级1.py联动)')
    parser.add_argument('--mobile', default='16676637108', help='要查询的手机号')
    parser.add_argument('--area-code', default='1', help='手机号区号，默认 1')
    parser.add_argument('--proxy', default=DEFAULT_PROXY_IP, help='代理，多个用逗号/分号/换行分隔')
    parser.add_argument('--proxy-api', default=DEFAULT_PROXY_API, help='动态代理 API，返回 ip:port 或 JSON 数据')
    parser.add_argument('--max-proxy-refresh', type=int, default=3, help='动态代理 API 最大拉取/刷新次数，默认 3')
    parser.add_argument('--proxy-refresh-delay', type=float, default=1.5, help='动态代理 API 拉取失败后的等待秒数，默认 1.5')
    parser.add_argument('--no-proxy', action='store_true', help='强制不使用代理')
    parser.add_argument(
        '--allow-direct-fallback',
        action='store_true',
        help='显式允许代理失败后临时直连兜底；默认禁用，避免本机 IP 触发风控'
    )
    parser.add_argument(
        '--request-shape',
        choices=('android', 'h5'),
        default='android',
        help='查询请求参数形态'
    )
    parser.add_argument('--app-version-name', default=APP_VERSION_NAME, help='覆盖 app version_name/app_version')
    parser.add_argument('--app-version-code', default=APP_VERSION_CODE, help='覆盖 app version_code 和 UA 版本号')
    parser.add_argument('--manifest-version-code', default=MANIFEST_VERSION_CODE, help='覆盖 manifest_version_code')
    parser.add_argument('--update-version-code', default=UPDATE_VERSION_CODE, help='覆盖 update_version_code')
    parser.add_argument('--device-file', default=DEVICE_FILE, help='设备池 JSON 文件路径，顺序消耗，用过的不重复；不填则使用手填设备')
    parser.add_argument('--dump-request', action='store_true', help='打印待签名前的关键请求参数快照，不输出 cookie/token')
    args = parser.parse_args()

    area_code = args.area_code
    mobile = args.mobile

    if args.no_proxy:
        proxy_candidates = [None]
        allow_direct_fallback = True
        logger.warning("【强制直连】: --no-proxy 已启用，全程不使用代理")
    elif args.proxy_api:
        allow_direct_fallback = bool(args.allow_direct_fallback)
        proxy_candidates = load_proxy_candidates_from_api(
            args.proxy_api,
            max_refresh=args.max_proxy_refresh,
            refresh_delay=args.proxy_refresh_delay,
            allow_direct_fallback=allow_direct_fallback
        )
    else:
        allow_direct_fallback = bool(args.allow_direct_fallback)
        proxy_candidates = build_proxy_candidates(args.proxy, allow_direct_fallback=allow_direct_fallback)

    if not proxy_candidates:
        logger.error("【代理配置失败，程序退出】")
        exit(1)

    devices, dev = get_device_with_cache(device_file=args.device_file)
    if not devices or not dev:
        logger.error("【设备数据获取失败，程序退出】")
        exit(1)
    dev['app_version_name_override'] = args.app_version_name
    dev['app_version_code_override'] = args.app_version_code
    dev['manifest_version_code_override'] = args.manifest_version_code
    dev['update_version_code_override'] = args.update_version_code
    devices, dev = normalize_app_version(devices, dev)

    # 路径 A: 连贯联动 正式.py 中的 send_code 请求
    if args.mode == 'send_code':
        first_proxy = proxy_candidates[0] if proxy_candidates else None
        send_code_res = send_code_from_1py(proxys=first_proxy)
        data = send_code_res.get('data', {}) if isinstance(send_code_res, dict) else {}
        
        not_login_ticket = data.get('not_login_ticket', '')
        mobile_ticket = data.get('mobile_ticket', '')
        scene = data.get('scene', 'login_auth_verify')

        if not_login_ticket:
            logger.success(f"【提取核心凭证成功】: not_login_ticket={not_login_ticket}, scene={scene}")
            logger.info("【紧接着执行第二个接口】: 正在请求 query_decision...")

            query_certification_result = query_certification(
                not_login_ticket=not_login_ticket,
                devices=devices,
                dev=dev,
                proxys=first_proxy,
                scene=scene,
                mobile_ticket=mobile_ticket
            )

            if query_certification_result.get('message') == "success":
                logger.success(f"【第二个接口响应结果】:\n{json.dumps(query_certification_result, ensure_ascii=False, indent=2)}")
            else:
                logger.error(f"【第二个接口响应失败】:\n{query_certification_result}")
        else:
            logger.error(f"【正式.py 发送失败或未返回 not_login_ticket】: {send_code_res}")

    # 路径 B: 保持原版完整的查新老链路
    else:
        result = None
        proxys = None
        proxy_round = 1
        max_proxy_rounds = max(1, args.max_proxy_refresh if args.proxy_api and not args.no_proxy else 1)

        while proxy_candidates:
            restart_proxy_round = False
            for attempt, candidate_proxy in enumerate(proxy_candidates, start=1):
                proxys = candidate_proxy
                if proxys:
                    proxy_label = mask_proxy_url(proxys.get('http') or proxys.get('https'))
                    logger.info(f"【查询尝试 {proxy_round}.{attempt}/{len(proxy_candidates)}】: 使用代理 {proxy_label}")
                else:
                    logger.warning(f"【查询尝试 {proxy_round}.{attempt}/{len(proxy_candidates)}】: 当前候选为直连")

                result = query_account(
                    devices,
                    dev,
                    mobile=mobile,
                    area_code=area_code,
                    proxys=proxys,
                    request_shape=args.request_shape,
                    dump_request=args.dump_request,
                )
                if is_network_retryable(result):
                    data = result.get('data', {})
                    if attempt < len(proxy_candidates):
                        logger.warning(
                            f"【本次网络失败，切换下一候选】: code={data.get('error_code')}, "
                            f"desc={data.get('description', '')}"
                        )
                    elif args.proxy_api and not args.no_proxy and proxy_round < max_proxy_rounds:
                        logger.warning(
                            f"【本轮代理耗尽，刷新代理API】: code={data.get('error_code')}, "
                            f"desc={data.get('description', '')}"
                        )
                        proxy_round += 1
                        proxy_candidates = load_proxy_candidates_from_api(
                            args.proxy_api,
                            max_refresh=1,
                            refresh_delay=args.proxy_refresh_delay,
                            allow_direct_fallback=allow_direct_fallback
                        )
                        restart_proxy_round = bool(proxy_candidates)
                        if not restart_proxy_round:
                            logger.warning("【代理API刷新失败】: 无更多代理候选")
                        break
                    else:
                        logger.warning(
                            f"【本次网络失败，无更多候选】: code={data.get('error_code')}, "
                            f"desc={data.get('description', '')}"
                        )
                    continue
                break

            if restart_proxy_round:
                continue
            break

        if result is None:
            result = {
                'message': 'error',
                'data': {
                    'error_code': 'network_error',
                    'description': '所有代理候选均请求失败'
                }
            }

        accounts = result.get('data', {}).get('account', []) if isinstance(result, dict) else []
        not_login_ticket, ticket_account = select_realname_ticket(accounts)
        if not_login_ticket:
            logger.success(f"【查新老结果】: {result}")
            logger.info(
                "【实名账号选择】: "
                f"nickname={ticket_account.get('nickname', '')}, "
                f"status={ticket_account.get('account_status_code')}, "
                f"reason={ticket_account.get('reason', '') or '无'}"
            )
            query_certification_result = query_certification(
                not_login_ticket=not_login_ticket,
                devices=devices,
                dev=dev,
                proxys=proxys,
                scene="find_account"
            )
            if is_network_retryable(query_certification_result) and proxys is not None and allow_direct_fallback:
                logger.warning("【实名网络失败】: 切换直连兜底重试")
                query_certification_result = query_certification(
                    not_login_ticket=not_login_ticket,
                    devices=devices,
                    dev=dev,
                    proxys=None,
                    scene="find_account"
                )
            if query_certification_result.get('message') == "success":
                logger.success(f"【查实名结果】: {query_certification_result}")
            else:
                logger.error(f"【查实名失败】: {query_certification_result}")
        else:
            logger.error(f"【查新老失败】: {result}")


# python 手机号查新老_7god.py --mobile 13797321993 --area-code 86