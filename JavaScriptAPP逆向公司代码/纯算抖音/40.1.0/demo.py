import base64
import hashlib
import json
import os
import random
import time
import urllib.parse as urllib_parse
from pprint import pprint

# 代理配置 (与 正式.py 一致): 本机 IP 直连触发风控 error_code 7, 必须走代理
# 方式1: set DOUYIN_PROXY=http://ip:port  (直接指定代理)
# 方式2: set DOUYIN_PROXY_API=https://...  (kdlapi 自动拉取, 留空则用默认)
PROXY_IP = os.getenv("DOUYIN_PROXY", "")
PROXY_API = os.getenv("DOUYIN_PROXY_API", "")

import requests
from curl_cffi import requests as cffi_requests

# 基础纯算模块导入
from dy_proto import EecryptParams
from header import get_params_encrypturl, url_encode, xssstub_hash_md5_hex
from xgEncrypt import encrypt_gorgon
from xhEncrypt import encrypt_helios
from xmEncrypt import gen_medusa
from decode_medusa import reencrypt_medusa
from xperseus import generate
# 增强模块导入与降级处理
try:
    from bd_ticket_guard import get_bd_ticket_guard_headers as gen_ticket_guard_headers
    HAS_BD = True
except ImportError:
    HAS_BD = False
    print("[警告] 未找到 bd_ticket_guard 模块，将跳过 bd-ticket-guard 头部生成")

# bd-ticket-guard 开关:
# ts_sign_ree 需要用服务端注册过的设备私钥做真实 ECDSA 签名, 当前伪造签名
# 无法通过验签; 带着假头反而触发 error_code 7。不发整套头走服务端降级逻辑。
USE_TICKET_GUARD = True

# 会话隔离开关: True 时剥离 2 天前抓包的会话数据 (x-tt-token/cookies/csrf/
# mfa-token/tlb-tag/dtrait/multi-sids), 以预登录态调用 find_account 场景,
# 用于区分"签名被拒"还是"过期会话被拒"。
STRIP_SESSION = True

try:
    from xperseus import generate as gen_xperseus
    HAS_PERSEUS = True
except ImportError:
    HAS_PERSEUS = False
    print("[警告] 未找到 xperseus 模块，将跳过 x-perseus/x-neptune 生成")


# =====================================================================
# 1. 手机号加解密算法 (Passport SDK 异或混淆)
# =====================================================================
def decrypt_mobile(hex_str: str, key: int = 0x05) -> str:
    """解密 Passport mobile 密文"""
    raw_bytes = bytes.fromhex(hex_str)
    return bytes([b ^ key for b in raw_bytes]).decode("utf-8")


def encrypt_mobile(phone_str: str, key: int = 0x05) -> str:
    """加密明文手机号为 Passport 请求所需 Hex 格式 (需包含 '+86 ' 前缀)"""
    raw_bytes = phone_str.encode("utf-8")
    return bytes([b ^ key for b in raw_bytes]).hex()


# =====================================================================
# 2. 签名统一生成函数
# =====================================================================
def lower_header(header: dict):
    return {str(k).lower(): v for k, v in header.items()}


def generate_signatures(
    surl,
    params,
    devices,
    data=None,
    common=None,
    header=None,
    lanusk="",
    log=False,
):
    """
    生成所有请求头与算法签名
    支持将 POST 二进制压缩体 (bytes) 传入 data 字段，联动生成 x-ss-stub、x-gorgon 等
    """
    header = header.copy() if header else {}
    data_type = header.get("content-type", header.get("Content-Type", ""))

    # 若 data 为字典，自动注入设备参数
    if devices and isinstance(data, dict):
        for k, v in devices.items():
            if k in data:
                data[k] = v

    xg_rand = random.randint(0, 0xFFFF)
    url, url_params, x_common = get_params_encrypturl(
        surl, params=params, devices=devices, common=common
    )
    khronos = int(time.time())
    # 优先采用 URL 中已写入的 ts, 保证七神签名与请求参数时间戳完全一致
    # (引擎内部时间一并冻结到该值, 避免模拟耗时 25s 造成 x-khronos 漂移)
    try:
        for _kv in urllib_parse.urlparse(url).query.split("&"):
            if _kv.startswith("ts="):
                khronos = int(_kv[3:])
                break
    except (ValueError, AttributeError):
        pass

    params_obj = EecryptParams()
    params_obj.khronos = str(khronos)
    params_obj.ladon = base64.b64encode(khronos.to_bytes(4, "big")).decode()
    params_obj.argus = base64.b64encode(khronos.to_bytes(4, "little")).decode()
    
    # x-gorgon 核心计算 (当 data 为 bytes 时会自动计算其 hash 参与运算)
    params_obj.gorgon = encrypt_gorgon(
        data, url_encode(url_params), khronos, xg_rand, data_type
    )
    params_obj.helios = encrypt_helios(khronos, rand=0)
    params_obj.medusa = gen_medusa(
        url,
        url_params,
        devices,
        data,
        khronos,
        lanusk,
        dataType=data_type,
    )

    signatures = {
        "x-khronos": params_obj.khronos,
        "x-gorgon": params_obj.gorgon,
        "x-ladon": params_obj.ladon,
        "x-argus": params_obj.argus,
        "x-helios": params_obj.helios,
        "x-medusa": params_obj.medusa,
    }
    
    # 动态计算 x-ss-stub (支持 bytes 及 dict)
    if data:
        signatures["x-ss-stub"] = xssstub_hash_md5_hex(
            data=data, dataType=data_type
        )
        print(signatures["x-ss-stub"])
    if HAS_BD and USE_TICKET_GUARD:
        # get_bd_ticket_guard_headers(custom_timestamp) 动态生成全套
        # bd-ticket-guard 头 (内部用当前设备参数, 无需外部 k/d/pubkey)
        tg_headers = gen_ticket_guard_headers(khronos)
        if tg_headers:
            signatures.update(tg_headers)

    # 合并基础 Headers
    headers = lower_header(header)
    headers.update(signatures)
    if devices:
        # x-tt-dt: 设备注册令牌; 预登录态(STRIP_SESSION)不发, 避免无效/过期
        # token 被服务端校验拒绝触发 error_code 7
        if devices.get("device_token") and not STRIP_SESSION:
            headers["x-tt-dt"] = devices["device_token"]
        if devices.get("user-agent"):
            headers["user-agent"] = devices["user-agent"]

    # ---------- x-perseus / x-neptune 模块 ----------
    if HAS_PERSEUS:
        try:
            # 注意: x-ss-stub 必须包含在引擎输入里 (真实 App 的 cronet 签名回调
            # 输入含 x-ss-stub, gorgon/argus/perseus 内部绑定 body hash),
            # 只排除引擎自身输出的七神参数头
            _skip = (
                "x-gorgon", "x-khronos", "x-ladon", "x-argus", "x-helios",
                "x-medusa", "x-perseus", "x-neptune",
            )
            ep_headers = {
                k: str(v) for k, v in headers.items() if not k.startswith(_skip)
            }
            engine_sigs = gen_xperseus(url, ep_headers, verbose=log,
                                       freeze_ts=khronos)
            if engine_sigs:
                print("[xperseus] 引擎返回: %s" % ", ".join(sorted(engine_sigs)))
                # 引擎一次回调生成全套七神参数 (同一时间戳/同一输入, 内部自洽),
                # 全部采用引擎输出; 不再用 demo 侧自算值交叉混用 (假 ladon/argus
                # 会被服务端交叉校验拒绝)
                _engine_keys = (
                    "x-perseus", "x-neptune", "x-argus", "x-ladon",
                    "x-gorgon", "x-helios", "x-medusa", "x-khronos",
                )
                for _k in _engine_keys:
                    if _k in engine_sigs and engine_sigs[_k]:
                        signatures[_k] = engine_sigs[_k]
                if "x-perseus" in signatures:
                    print(signatures["x-perseus"])
                headers.update(signatures)
        except Exception as e:
            if log:
                print(f"[xperseus] 生成异常: {e}")

    # x-ss-req-ticket 与 正式.py 生产链路一致: khronos*1000, 签名后补写
    headers["x-ss-req-ticket"] = str(khronos * 1000)

    return {
        "signed_url": url,
        "headers": headers,
        "common_params": x_common,
        "khronos": khronos,
    }


# =====================================================================
# 3. 构造请求与调用业务
# =====================================================================
def query_account_with_full_sign(target_phone: str = "+86 13797284525"):
    base_url = "https://api5-normal-lq.amemv.com/passport/safe/query_account/?passport-sdk-version=60653&request_from_account_sdk=1&is_from_ttaccountsdk=1&klink_egdi=AAKJ9bJ_ChbRIVSQM-jwMd2oepiR_SsdqTTHZwdwi_SUqh1ZfV6CbkCB&iid=2838290851722867&device_id=2825063062062503&ac=wifi&channel=huawei_1128_64&aid=1128&app_name=aweme&version_code=400100&version_name=40.1.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=400101&resolution=1080*2267&dpi=480&update_version_code=40109900&_rticket=1788485496748&package=com.ss.android.ugc.aweme&first_launch_timestamp=1788331347&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1788485495&cdid=67af36e4-fb19-4449-8a87-cc03892b9198&cronet_version=e6bfb5f9_2026-08-07&ttnet_version=4.2.301.7-douyin&use_store_region_cookie=1"

    # 1. 动态对目标手机号加密并构造表单明文
    encrypted_phone = encrypt_mobile(target_phone)
    print(f"[*] 目标手机号: {target_phone} -> 加密 Hex: {encrypted_phone}")

    form_dict = {
        "is_vcd": "1",
        "reg_cookie_opt": "true",
        "ttnet_sdk_version": "4.2.301.7-douyin",
        "auth_sdk_version": "4.7.4",
        "enter_from": "recover",
        "hide_user_name_v3": "1",
        "mix_mode": "1",
        "area_code": "86",
        "account_app_language": "zh",
        "mobile": encrypted_phone,
        "language": "zh",
        "query_type": "0",
        "multi_login": "1",
        "account_api_standard": "emo_douyin_account_recover",
        "scene": "find_account",
        "sec_sdk_version": "67764224",
        "account_sdk_source": "app",
        "passport_support_flow": "choose_account,captcha,real_name_check,verify",
        "verify_sdk_version": "4.2.0.cn",
    }
    raw_payload_str = urllib_parse.urlencode(form_dict)

    # 2. 明文请求体: 与 正式.py 生产链路完全一致 (plain urlencode, 不做 zstd 压缩,
    #    不带 x-bd-content-encoding 头; zstd 形态属 H5 桥接抓包, 非原生 SDK 流)
    binary_payload = raw_payload_str.encode("utf-8")

    current_ts = int(time.time())
    current_rticket = int(time.time() * 1000)

    # 3. 设备信息及密钥配置
    devices = {
        "device_id": "2825063062062503",
        "iid": "2838290851722867",
        "device_token": "AAATOH5IVZFNNUJZPFYAZVF7R63I3TLWMYVQ67BOVJBYR5PRTEGUWC7CF53EBCCKJZQ4KO65DDFRIBTL6GHDQJGXVKSNZ5VIKJTKNY4EIXXP6TMTFYBEVXC2C2RDYH74NEFAMSN2M34U3MY5KOINSPQ",
        "user-agent": "com.ss.android.ugc.aweme/400101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:e6bfb5f9 2026-08-07 QuicVersion:92fba84e 2026-08-05)",
        "device_platform": "android",
        "os_version": "13",
    }

    # 4. URL Query 参数
    query_params = {
        "passport-sdk-version": "60653",
        "request_from_account_sdk": "1",
        "is_from_ttaccountsdk": "1",
        "iid": devices["iid"],
        "device_id": devices["device_id"],
        "ac": "wifi",
        "channel": "huawei_1128_64",
        "aid": "1128",
        "app_name": "aweme",
        "version_code": "400100",
        "version_name": "40.1.0",
        "device_platform": "android",
        "os": "android",
        "ssmix": "a",
        "device_type": "SM-G780G",
        "device_brand": "samsung",
        "language": "zh",
        "os_api": "33",
        "os_version": "13",
        "mcc_mnc": "46007",
        "manifest_version_code": "400101",
        "resolution": "1080*2267",
        "dpi": "480",
        "update_version_code": "40109900",
        "_rticket": str(current_rticket),
        "package": "com.ss.android.ugc.aweme",
        "first_launch_timestamp": "1788331347",
        "last_deeplink_update_version_code": "0",
        "cpu_support64": "true",
        "host_abi": "arm64-v8a",
        "is_guest_mode": "0",
        "app_type": "normal",
        "minor_status": "0",
        "appTheme": "light",
        "is_preinstall": "0",
        "need_personal_recommend": "1",
        "is_android_pad": "0",
        "is_android_fold": "0",
        "ts": str(current_ts),
        "cdid": "67af36e4-fb19-4449-8a87-cc03892b9198",
        "cronet_version": "e6bfb5f9_2026-08-07",
        "ttnet_version": "4.2.301.7-douyin",
        "use_store_region_cookie": "1",
    }

    # 5. 请求头基础模板（保留业务必要字段）
    headers_template = {
        "host": "api5-normal-lq.amemv.com",
        "x-security-argus": "BridgeNetworkRequest/unknown aid/1128/huawei_1128_64/Android/400101/h5/213 https://api.amemv.com/ucenter_web/app/aweme/account_rebind_auth_verify",
        "x-tt-multi-sids": "3386122996291036%3A453d9fa2e69431b1c5275b624563c5da",
        "x-tt-passport-csrf-token": "71e5ba301aa044e4018d167a26095934",
        "x-tt-dt": "AAATOH5IVZFNNUJZPFYAZVF7R63I3TLWMYVQ67BOVJBYR5PRTEGUWC7CF53EBCCKJZQ4KO65DDFRIBTL6GHDQJGXVKSNZ5VIKJTKNY4EIXXP6TMTFYBEVXC2C2RDYH74NEFAMSN2M34U3MY5KOINSPQ",
        "activity_now_client": "1788485496840",
        "x-tt-device-dtrait-token": "v0_3UUewz5m1Iae/LGOMYNs4eIHx6Xfn8EJj524qYNNSAqP9TLNFywUoXyq+Cs3n7HjGHAi3OsA2VuLmgWD9y6Evy0wieozUHgVNZGeit5TJG0B7SZ6wVE4c3pRgd8iuwfYAW1cfym+A91twW+4rLcLCb2Ml2GNObZZ/OiUGDLG2hl7ZuBjUEFuNTWrwVv41s42",
        "x-tt-device-dtrait": "a0_jglOxtZl8tbqregCgXDFjTq4C5VbKSKSnYWMreNlGsXZSBUi5KNM6sW4j9nwm/NkLbptwHGjPyQmvjfAeYcibsjawS/jacggdOoOwchmtIfQDANcAaPqhCzUzjVQNcUBLiPe0G7AXs07fRT6c9/peyAsRUbz9eJ9oksgNHIm2lrAxltWKAXOx6EhyxlOZTZJEXrGmwjnCrGVb23smipJmpymxA/Nazx+6eQoyocGpe25LoJg0SlNK1UG531w5Q03rxqK+/eXKEBIDMiS1+UTeBnKSksNCekpFdCU6cY85PwP35Y86DfQitzsd/sO9QYoGW0T/Mq7TwEBBK1EYD6SUg==",
        "x-bb-signal": "1788485496750",
        "x-bb-scene": "17",
        "x-tt-passport-mfa-token": "CjY69J/jKE93CmpjHe7G9LzNfRIhHmDwCvehliRmne6KJDSbzPR3XgrCrAJpSAm1LpT5zoKMJKkaSgo8AAAAAAAAAAAAAFDavHpqDz2/bPZBm3RRkWM3LhgooUtr9Xa+LPQxJxJIz3LcJ9YlTjAOpvjGV6LAzCHnENOWmw4Y9rHRbCACIgED0yPaNg==",
        "x-tt-passport-verify-portrait-outer": "a6e145f0-3676-4fe9-969c-aab3d933c845.find_account",
        "passport-sdk-settings": "x-tt-token,sec_user_id,device_transfer_s_0,device_transfer_ab_0",
        "passport-sdk-sign": "x-tt-token,sec_user_id",
        "token-tlb-tag": "sttt|14|oIOb1DvEuuwhPctgNOU0Vv_________-50jvt4r1cilCx1suRHYb17zhJAbpTWYXqLRRpVjkAsY=",
        "sdk-version": "2",
        "session-tlb-tag": "sttt|9|03Lvy9S9XuuoXORC49l7uv________-5nwADCqbKgGlrTjb1trG4FAt1w1yqat-Mhr5piy0hy54=",
        "x-tt-token": "00d372efcbd4bd5eeba85ce442e3d97bba057f3395e390a3444cedc3f2232b53b385d1d6bb2cc754d4271ad0bb6fdc6fb6447655c2747fc866441ecd132ed72b877e98ed9c1a4857928de0ee5f6b0c653e73a71ed23aea6929198b51982958474fd41--0a490a200cb5908cf94eab23610d5803b203fa67f2c8e6e342cd5d504cc298c4a0cdd15d1220924debbc7400f557451054b5e53c4cf29e45b9fbb9124afa8212275029ebf98b18f6b4d309-3.0.3",
        "x-tt-passport-trace-id": "find_account_e84a514054614b38b76ac4d5d6d07970",
        "passport-sdk-version": "60653",
        "x-ss-req-ticket": "1788485496765",
        "x-vc-bdturing-sdk-version": "4.2.0.cn",
        "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
        "x-tt-request-tag": "n=0;s=-1;p=0",
        "x-ss-dp": "1128",
        "x-tt-trace-id": "01-6a0af1650da0961404845a766a710468-6a0af1650da09614-00",
        "user-agent": "com.ss.android.ugc.aweme/400101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:e6bfb5f9 2026-08-07 QuicVersion:92fba84e 2026-08-05)",
        "accept-encoding": "gzip, deflate, br",
    }

    cookies = {
        "d_ticket": "d09705121c5385cd3fecf1a7576ea57108c87",
        "passport_csrf_token": "4497e804ab2f5ce60a39c10434b50d03",
        "sid_tt": "453d9fa2e69431b1c5275b624563c5da",
        "sessionid": "453d9fa2e69431b1c5275b624563c5da",
        "odin_tt": "cfc8bda60f28761e05932abe50ddfc1600ecc4575a7331aa09bab1ffdcf5cbc6cdbbd157447fc1b1517b335dbe246df6d63c80e1c0149f4f05bbbee79554d1c75e28185eb620f746e94725d462c99c56",
    }

    if STRIP_SESSION:
        # 预登录态最小请求: 对齐 正式.py 作者生产链路的 query_account 头形态
        # (无会话/无 bd-ticket-guard/无 x-tt-dt; 仅设备级+业务必需头+install_id cookie)
        headers_template = {
            "host": "api5-normal-lq.amemv.com",
            "user-agent": headers_template["user-agent"],
            "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
            "sdk-version": "2",
            "passport-sdk-version": "60653",
            "x-vc-bdturing-sdk-version": "4.2.0.cn",
            "x-ss-dp": "1128",
            "x-tt-request-tag": "s=0;p=0",
            "x-tt-ttnet-origin-host": "api5-normal-lq.amemv.com",
            "x-bd-kmsv": "1",
            "accept-encoding": "gzip, deflate, br",
            "cookie": "install_id=2838290851722867; store-region=cn-hb;",
        }
        cookies = {}

    # 6. 调用签名算法生成（传入 binary_payload 进行 MD5 与签名哈希联动）
    print("[*] 正在通过纯算生成全套防爬签名头...")
    sign_result = generate_signatures(
        surl=base_url,
        params=query_params,
        devices=devices,
        data=binary_payload,  # 传入 bytes 压缩体
        common=None,
        header=headers_template,
        lanusk="",
        log=False,
    )
    print(sign_result)
    final_url = sign_result["signed_url"]
    final_headers = sign_result["headers"]
    print(final_headers)
    print("\n[+] 签名计算完毕，关键 Headers:")
    # pprint({
    #     k: final_headers[k]
    #     for k in [
    #         "x-ss-stub", "x-khronos", "x-gorgon", "x-argus", 
    #         "x-ladon", "x-helios", "x-medusa", "x-perseus", "x-neptune"
    #     ] if k in final_headers
    # })
    from curl_cffi import requests
    # 7. 发送 POST 请求 (使用 curl_cffi 模拟真实网络栈)
    #    必须走代理 + impersonate TLS 指纹, 否则触发风控 error_code 7
    proxies = None
    if PROXY_IP:
        # 本地代理 (Clash/V2Ray) 常不支持 HTTP/2 CONNECT, 改用 socks5 更稳定
        proxy_url = PROXY_IP
        if proxy_url.startswith("http://") and "127.0.0.1" in proxy_url:
            port = proxy_url.rsplit(":", 1)[-1]
            proxy_url = f"socks5://127.0.0.1:{port}"
        proxies = {"http": proxy_url, "https": proxy_url}
        print(f"[*] 使用代理: {proxy_url}")
    elif PROXY_API:
        try:
            r = requests.get(PROXY_API, timeout=15)
            proxy_text = r.text.strip()
            if ":" in proxy_text and "\n" not in proxy_text:
                proxy_addr = proxy_text if proxy_text.startswith("http") else f"http://{proxy_text}"
                proxies = {"http": proxy_addr, "https": proxy_addr}
                print(f"[*] 从 API 拉取代理: {proxy_addr}")
        except Exception as e:
            print(f"[-] 代理拉取失败: {e}")

    if not proxies:
        print("[!] 警告: 无代理, 本机 IP 直连可能触发风控 error_code 7")
        print("[!] 请设置环境变量: set DOUYIN_PROXY=http://ip:port")
        print("[!] 或: set DOUYIN_PROXY_API=https://dps.kdlapi.com/...")

    print("\n[*] 发起 HTTP/2 POST 请求...")
    try:
        resp = requests.post(
            final_url,
            headers=final_headers,
            cookies=cookies,
            data=binary_payload,
            http_version=2,
            verify=False,
            proxies=proxies,
            impersonate="chrome110",
        )
        print("响应内容:", resp.text)
    except Exception as e:
        print("[-] curl_cffi 异常, 回退标准 requests:", e)
        # 回退: 标准 requests 库 (HTTP/1.1, 无 TLS 指纹模拟)
        import requests as std_requests
        try:
            resp = std_requests.post(
                final_url,
                headers=final_headers,
                cookies=cookies,
                data=binary_payload,
                verify=False,
                proxies=proxies,
            )
            print("响应内容(std):", resp.text)
        except Exception as e2:
            print("[-] 标准请求也异常:", e2)


# =====================================================================
# 4. 已验证成功的完整真机形态 (复刻 字节跳动全家桶/账号找回.py 成功链路)
#    核心结论: query_account 要求完整真机抓包形态——真 ticket-guard 签名/
#    x-bb-data/完整会话 cookies/zstd 压缩体缺一不可; 精简形态必 error 7。
#    服务端不校验 URL ts 时效(静态旧 ts 可过), medusa/helios/perseus 不严格
#    绑定 body(静态抓包值可过); 仅 gorgon/khronos/argus/ladon 需动态计算。
# =====================================================================
import zstandard as _zstd

REPLAY_URL = (
    "https://api5-normal-m-zjg.amemv.com/passport/safe/query_account/"
    "?passport-sdk-version=60653&request_from_account_sdk=1&is_from_ttaccountsdk=1"
    "&klink_egdi=AAKJ9bJ_ChbRIVSQM-jwMd2oepiR_SsdqTTHZwdwi_SUqh1ZfV6CbkCB"
    "&iid=2838290851722867&device_id=2825063062062503&ac=wifi&channel=huawei_1128_64"
    "&aid=1128&app_name=aweme&version_code=400100&version_name=40.1.0"
    "&device_platform=android&os=android&ssmix=a&device_type=SM-G780G"
    "&device_brand=samsung&language=zh&os_api=33&os_version=13"
    "&manifest_version_code=400101&resolution=1080*2267&dpi=480"
    "&update_version_code=40109900&_rticket=1788485496748"
    "&package=com.ss.android.ugc.aweme&first_launch_timestamp=1788331347"
    "&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a"
    "&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light"
    "&is_preinstall=0&need_personal_recommend=1&is_android_pad=0"
    "&is_android_fold=0&ts=1788485495&cdid=67af36e4-fb19-4449-8a87-cc03892b9198"
    "&cronet_version=e6bfb5f9_2026-08-07&ttnet_version=4.2.301.7-douyin"
    "&use_store_region_cookie=1"
)

# 信任包时间戳: bd-ticket-guard timestamp / x-bb-signal / helios 内嵌时间
REPLAY_TS = 1788485496

# 真机抓包基准头: bd-ticket-guard(真签名)/x-bb-data/dtrait/会话头为抓包原值;
# medusa/helios/perseus 三件现由 query_account_replay 运行时动态生成,
# 此处保留抓包原值仅作为 medusa 重加密的种子数据。
REPLAY_STATIC_HEADERS = {
    "host": "api5-normal-m-zjg.amemv.com",
    "x-security-argus": "BridgeNetworkRequest/unknown aid/1128/huawei_1128_64/Android/400101/h5/213 https://api.amemv.com/ucenter_web/app/aweme/account_rebind_auth_verify",
    "x-tt-multi-sids": "3386122996291036%3A453d9fa2e69431b1c5275b624563c5da",
    "x-tt-passport-csrf-token": "71e5ba301aa044e4018d167a26095934",
    "x-tt-dt": "AAATOH5IVZFNNUJZPFYAZVF7R63I3TLWMYVQ67BOVJBYR5PRTEGUWC7CF53EBCCKJZQ4KO65DDFRIBTL6GHDQJGXVKSNZ5VIKJTKNY4EIXXP6TMTFYBEVXC2C2RDYH74NEFAMSN2M34U3MY5KOINSPQ",
    "activity_now_client": "1788485496840",
    "x-tt-device-dtrait-token": "v0_3UUewz5m1Iae/LGOMYNs4eIHx6Xfn8EJj524qYNNSAqP9TLNFywUoXyq+Cs3n7HjGHAi3OsA2VuLmgWD9y6Evy0wieozUHgVNZGeit5TJG0B7SZ6wVE4c3pRgd8iuwfYAW1cfym+A91twW+4rLcLCb2Ml2GNObZZ/OiUGDLG2hl7ZuBjUEFuNTWrwVv41s42",
    "x-tt-device-dtrait": "a0_jglOxtZl8tbqregCgXDFjTq4C5VbKSKSnYWMreNlGsXZSBUi5KNM6sW4j9nwm/NkLbptwHGjPyQmvjfAeYcibsjawS/jacggdOoOwchmtIfQDANcAaPqhCzUzjVQNcUBLiPe0G7AXs07fRT6c9/peyAsRUbz9eJ9oksgNHIm2lrAxltWKAXOx6EhyxlOZTZJEXrGmwjnCrGVb23smipJmpymxA/Nazx+6eQoyocGpe25LoJg0SlNK1UG531w5Q03rxqK+/eXKEBIDMiS1+UTeBnKSksNCekpFdCU6cY85PwP35Y86DfQitzsd/sO9QYoGW0T/Mq7TwEBBK1EYD6SUg==",
    "x-bb-signal": "1788485496750",
    "x-bb-scene": "17",
    "x-bb-data": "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",
    "bd-ticket-guard-display-os-version": "TP1A.220624.014.G780GXXSFEYC1",
    "bd-ticket-guard-ree-public-key": "BEBlGyhFPmmsFbsOuSciEUXgZwy60ILSpK0pCeBKBVILuak0U61j7fliIbYgVjr3BSiFhW1KIoVNov+6mum74iI=",
    "bd-ticket-guard-version": "3",
    "x-tt-passport-mfa-token": "CjY69J/jKE93CmpjHe7G9LzNfRIhHmDwCvehliRmne6KJDSbzPR3XgrCrAJpSAm1LpT5zoKMJKkaSgo8AAAAAAAAAAAAAFDavHpqDz2/bPZBm3RRkWM3LhgooUtr9Xa+LPQxJxJIz3LcJ9YlTjAOpvjGV6LAzCHnENOWmw4Y9rHRbCACIgED0yPaNg==",
    "x-tt-passport-verify-portrait-outer": "a6e145f0-3676-4fe9-969c-aab3d933c845.find_account",
    "passport-sdk-settings": "x-tt-token,sec_user_id,device_transfer_s_0,device_transfer_ab_0",
    "passport-sdk-sign": "x-tt-token,sec_user_id",
    "token-tlb-tag": "sttt|14|oIOb1DvEuuwhPctgNOU0Vv_________-50jvt4r1cilCx1suRHYb17zhJAbpTWYXqLRRpVjkAsY=",
    "bd-ticket-guard-tee-status": "1",
    "bd-ticket-guard-client-data": "eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc4ODQ4NTQ5NiwidHNfc2lnbiI6IiIsInRzX3NpZ25fcmVlIjoiIiwicmVxX3NpZ24iOiIiLCJyZXFfc2lnbl9yZWUiOiJNRVVDSVFENUQ0OWx1S1BkdHBycXVyRU1VR2VLVnRNUVdyY0Mxd2MwbWxualRMbnZTZ0lnUlZIalcyam9wYUdtaWtaZDBHWXJCc2dtTkJNcU53T3k2ekdUUm1YWG5QRT0iLCJyZWVfb3B0X2FiX2dyb3VwIjoiYW5kcm9pZF9yZWxlYXNlXzM5NjAifQ==",
    "sdk-version": "2",
    "session-tlb-tag": "sttt|9|03Lvy9S9XuuoXORC49l7uv________-5nwADCqbKgGlrTjb1trG4FAt1w1yqat-Mhr5piy0hy54=",
    "bd-ticket-guard-iteration-version": "2",
    "bd-ticket-guard-client-cert": "cHViLkJHeStWNkpiWlpyT3RBdnlSMFdpK3p6S2w0bkRJR1pmbXg4ek9UY2NYaWlGSXFnZmdpNzNkcGpPZzBuaGthK255VldxeGtDSGZIK3Bmb3g2UXpyRENIMD0=",
    "bd-ticket-guard-static-sign": "MEQCIHB4cFQFD2GS3JGfpxYR5p4cLw88cbA9TqUQZxUSbBSjAiBUfxV/Dntz7773awwBoF+iVFamqGjedrHsBNo91CbTmg==",
    "x-tt-token": "00d372efcbd4bd5eeba85ce442e3d97bba057f3395e390a3444cedc3f2232b53b385d1d6bb2cc754d4271ad0bb6fdc6fb6447655c2747fc866441ecd132ed72b877e98ed9c1a4857928de0ee5f6b0c653e73a71ed23aea6929198b51982958474fd41--0a490a200cb5908cf94eab23610d5803b203fa67f2c8e6e342cd5d504cc298c4a0cdd15d1220924debbc7400f557451054b5e53c4cf29e45b9fbb9124afa8212275029ebf98b18f6b4d309-3.0.3",
    "bd-ticket-guard-server-cert-sn": "533240336124694022040808462028007165443034493949",
    "x-tt-passport-trace-id": "find_account_e84a514054614b38b76ac4d5d6d07970",
    "bd-ticket-guard-sec-ts": "#qnbuPnxsqa4T3y09hg3d5opIqq6nenqvldI5tIdYQop68IRUkxAe1lcWfYIN",
    "passport-sdk-version": "60653",
    "x-ss-req-ticket": "1788485496765",
    "x-vc-bdturing-sdk-version": "4.2.0.cn",
    "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
    "x-bd-content-encoding": "zstd",
    "x-tt-request-tag": "n=0;s=-1;p=0",
    "x-ss-dp": "1128",
    "x-tt-trace-id": "01-6a0af1650da0961404845a766a710468-6a0af1650da09614-00",
    "user-agent": "com.ss.android.ugc.aweme/400101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:e6bfb5f9 2026-08-07 QuicVersion:92fba84e 2026-08-05)",
    "x-perseus": "RCRRRR80i/uMFhHgXp328T/dXoGiRLApKnK5YHiiXHLLRT4G+F3+R8d8c0WRpUzaWAviiUTWbn6MYPIR0Oluv5kdJftAprZqsTw21ltx99O1RTHfpiZWB6WiIqpbXnVrgHY2IqG34bbjJeXs6aACn/8/fV3VduZzliykLEWs+hIkX4YWKjf2dRQGr7AXHjpZPNPSKIuXLIKWgqXA6h4ASaK2yo5kdc7Pu0xmvQeU8CCHQnojC59fM6Z8XXmVg/nrcHsLiwdJJbJbtxeaTS4GzC3mjBnMQbs1M1HyZOcXtu2SyM5r5V/dQMvy1hJx6NxUXQjq18GKFMFx33JDLQ71+qnnWtb856vnJUHP9X3MaB1uunwSG0LcelEJSqX60ezxf/N88hjnCh3tiXLMWMrBpBBuWvWwEdGckhkGZ0kZHr/xYV237EKa8EGeuS3UeywOhuqJuf9yrcqtnnnxsJxdY8U3sQnIU3q/VDVnHQbLbVQQc4jJU5+FX+F7IfnGnrzOVqvQckKad6+TRnQKXQ/ILf0heoZhNCP5gy8VpPLjFJaO+czSok560nSyUfWA0yaAiS/T5Bq/E93f69E7PJQK5W/0IXt996b/wpxncgIi5zwb8ZuCY2sOUi7jogIF3of1zAqDzyo6+m+/qVfmJxK5BHiBPLGNYpjn9EawMsRR6noCUdG9kHM/cvF/eNptzKQnjMUfPE0CMNmegP3w9wU7cVxNlvkTscvvVK4lFCk0y93bqacFCmA5aHglh36dLGvc4fjNEKFCbuqNXCHu8VTiZgkSy1Hgw0rzP5YgQDyIJ+Gpqe91+Dw9pFH2nkTclZiOuIsWB6wqc27deKGOPyK8MoDlidc7Oifr664Pqx14515o90ecQ9I/s6SGQ0jFhP7f8bS5CO3++BePRGkGDdZiD8etCAV7iCGIF/sphe==",
    "x-medusa": "fx+aahOFsUA6hDX7+dWYALopPpSKsAANbfVVCvoPQVLFAJtQNTUghiJ5AVIFGEz/wK3Mliq9qFG3Beezuy0QzEg+XjcrQTVG7aFMV9HFpEGFp/UiCsb6OXxqi3eQeYS1BaFVin8FP8R5Qhe7DFZJh0Nv3peTOr11oWbOb60DYJeaHq4p5no08HR5TGM+npVWk5GE+2/J5bDM2tTQVgpZw52UFJ0ZTm/L2J3rywAS8GVAaljyWP0L2ErV3ffcXEQcKC9zy5USPX9ayxPZ0Zsmj7SsxAIPHJpSWj/CNzjGMVzXUtGukgiuD+aGYp2paqkZBc4v5+OnsRtSofh2+AcYbV+mCM1di6dEcov///+L////AHQ=",
    "x-helios": "ayH3cytUxUuBDnFyue0VrmLefH8km/3hj2RwIfmYCudfNCgi",
}

REPLAY_COOKIES = {
    "d_ticket": "d09705121c5385cd3fecf1a7576ea57108c87",
    "passport_csrf_token": "4497e804ab2f5ce60a39c10434b50d03",
    "sid_tt": "453d9fa2e69431b1c5275b624563c5da",
    "sessionid": "453d9fa2e69431b1c5275b624563c5da",
    "odin_tt": "cfc8bda60f28761e05932abe50ddfc1600ecc4575a7331aa09bab1ffdcf5cbc6cdbbd157447fc1b1517b335dbe246df6d63c80e1c0149f4f05bbbee79554d1c75e28185eb620f746e94725d462c99c56",
}

# 公网 sign2 备用签名源 (47.100.196.171 随时可能失效, 默认走本地纯算)
SIGN2_URL = "http://47.100.196.171:8900/sign2"


def query_account_replay(target_phone: str = "+86 13797321993",
                         use_local_sign: bool = True,
                         helios_dynamic: bool = True,
                         medusa_dynamic: bool = False,
                         perseus_dynamic: bool = False):
    """完整真机形态查账号: 动态手机号 + zstd 压缩体 + 本地纯算四件套。
    三件动态开关 (2026-09-06 实验矩阵, test_split3.py):
      x-helios  动态 -> 1105 受理 ✅ (默认开)
      x-medusa  动态重加密(明文等价) -> error 7 ❌ (服务端逐字节绑定)
      x-perseus 引擎动态值 -> error 7 ❌ (编码 so 内置设备数据)
    use_local_sign=False 时回退公网 sign2 服务 (对照实验用)。"""
    encrypted_phone = encrypt_mobile(target_phone)
    print(f"[*] 目标手机号: {target_phone} -> 加密 Hex: {encrypted_phone}")

    form_params = {
        "is_vcd": "1",
        "reg_cookie_opt": "true",
        "ttnet_sdk_version": "4.2.301.7-douyin",
        "auth_sdk_version": "4.7.7-rc.21",
        "enter_from": "recover",
        "hide_user_name_v3": "1",
        "mix_mode": "1",
        "area_code": "86",
        "account_app_language": "zh",
        "mobile": encrypted_phone,
        "language": "zh",
        "query_type": "0",
        "multi_login": "1",
        "account_api_standard": "emo_douyin_account_recover",
        "scene": "find_account",
        "sec_sdk_version": "67765248",
        "account_sdk_source": "app",
        "passport_support_flow": "choose_account,captcha,real_name_check,verify",
        "verify_sdk_version": "4.2.0.cn",
        "is_from_iesaccountsaas": "1",
    }
    binary_payload = _zstd.ZstdCompressor().compress(
        urllib_parse.urlencode(form_params).encode("utf-8")
    )
    stub = hashlib.md5(binary_payload).hexdigest().upper()
    print(f"[*] x-ss-stub: {stub}")

    headers = dict(REPLAY_STATIC_HEADERS)
    headers["x-ss-stub"] = stub

    # ---- 三参数动态生成开关 ----
    # 1) x-helios: 全动态 —— 每次调用新随机 rand, 内嵌信任包时间戳
    #    (服务端校验 helios 内嵌 "{ts}-license-aid" 的 ts 与信任包一致;
    #    随机数不参与校验, E1 实验证实可过)
    headers["x-helios"] = (
        encrypt_helios(REPLAY_TS) if helios_dynamic
        else REPLAY_STATIC_HEADERS["x-helios"])
    # 2) x-medusa: 动态重加密可生成全新密文(明文与抓包等价, 仅 xm_rand
    #    新随机), 但 E2 实验证明服务端将 medusa 与设备信任包逐字节绑定,
    #    明文等价仍被拒 error 7 -> 默认保留抓包静态值
    if medusa_dynamic:
        headers["x-medusa"] = reencrypt_medusa(
            REPLAY_STATIC_HEADERS["x-medusa"])
    print("[*] x-helios=%s x-medusa=%s x-perseus=%s" % (
        "动态" if helios_dynamic else "静态",
        "动态" if medusa_dynamic else "静态",
        "引擎动态(见下)" if perseus_dynamic else "静态"))
    # 3) x-perseus: 引擎动态值随 ladon/argus 同批生成 (见下方开关)

    if use_local_sign:
        # 本地纯算: gorgon 走 xgEncrypt, ladon/argus/helios/medusa/perseus
        # 走 xperseus 引擎 (输入与实际发送头一致, 冻结时间戳)
        khronos = int(time.time())
        url_params = dict(urllib_parse.parse_qsl(urllib_parse.urlsplit(REPLAY_URL).query))
        xg_rand = random.randint(0, 0xFFFF)
        headers["x-khronos"] = str(khronos)
        headers["x-gorgon"] = encrypt_gorgon(
            binary_payload, url_encode(url_params), khronos, xg_rand,
            headers["content-type"],
        )
        ep_headers = {
            k: str(v) for k, v in headers.items()
            if not k.startswith((
                "x-gorgon", "x-khronos", "x-ladon", "x-argus", "x-helios",
                "x-medusa", "x-perseus", "x-neptune",
            ))
        }
        print("[*] 本地引擎计算 ladon/argus (约 25s)...")
        engine_sigs = gen_xperseus(REPLAY_URL, ep_headers, freeze_ts=khronos)
        # ladon/argus 动态; x-perseus 由 perseus_dynamic 开关控制:
        #   True  = 引擎动态值 (E1 系列实验: 引擎编码 so 内置设备数据,
        #           与请求设备不一致, 服务端判 error 7, 仅实验用)
        #   False = 保留抓包静态值 (默认, 已验证可用)
        for k in ("x-ladon", "x-argus"):
            if engine_sigs.get(k):
                headers[k] = engine_sigs[k]
        if perseus_dynamic:
            if engine_sigs.get("x-perseus"):
                headers["x-perseus"] = engine_sigs["x-perseus"]
                print("[*] x-perseus = 引擎动态值 (%d 字符)"
                      % len(engine_sigs["x-perseus"]))
            else:
                print("[警告] 引擎未返回 x-perseus, 回退抓包静态值")
        print(f"[*] 本地签名: khronos={khronos} ladon={headers['x-ladon']} "
              f"argus={headers['x-argus']}")
    else:
        resp_sig = requests.post(SIGN2_URL, json={
            "url": REPLAY_URL,
            "body": binary_payload.hex(),
            "cookie": "",
            "stub": stub,
            "content_type": "application/x-www-form-urlencoded; charset=UTF-8",
        }, timeout=15)
        resp_sig.raise_for_status()
        sig = resp_sig.json()
        for k in ("x-gorgon", "x-khronos", "x-argus", "x-ladon"):
            headers[k] = sig[k]
        print(f"[*] sign2 签名: khronos={sig['x-khronos']} ladon={sig['x-ladon']}")

    print("[*] 发起 HTTP/2 POST (直连, 完整真机形态)...")
    resp = cffi_requests.post(
        REPLAY_URL,
        headers=headers,
        cookies=REPLAY_COOKIES,
        data=binary_payload,
        http_version=2,
        verify=False,
    )
    print("=" * 60)
    print("状态码:", resp.status_code)
    try:
        print("响应JSON:", json.dumps(resp.json(), ensure_ascii=False))
    except Exception:
        print("响应文本:", resp.text)
    return resp


if __name__ == "__main__":
    # 支持修改任意手机号进行查询（格式需保留 '+86 '）
    # 用法: python demo.py ['+86 手机号'] [dynamic|all|static]
    #   dynamic = x-helios 动态 + medusa/perseus 静态 (默认, 已验证可用)
    #   all     = 三件全动态 (实验: medusa/perseus 会被判 error 7)
    #   static  = 全静态抓包值 (对照)
    import sys
    phone = sys.argv[1] if len(sys.argv) > 1 else '+86 13797321993'
    mode = sys.argv[2].lower() if len(sys.argv) > 2 else 'dynamic'
    query_account_replay(
        target_phone=phone, use_local_sign=True,
        helios_dynamic=(mode != 'static'),
        medusa_dynamic=(mode == 'all'),
        perseus_dynamic=(mode == 'all'),
    )



