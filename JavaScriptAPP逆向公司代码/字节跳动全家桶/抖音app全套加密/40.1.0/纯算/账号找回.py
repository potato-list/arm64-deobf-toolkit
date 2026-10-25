import hashlib
import urllib.parse
import zstandard as zstd
from curl_cffi import requests

# =====================================================================
# 1. 手机号加解密函数 (字节跳动 Passport SDK XOR 混淆)
# =====================================================================
def decrypt_mobile(hex_str: str, key: int = 0x05) -> str:
    """
    解密 Passport mobile 密文字符串
    输入例如: "2e3d33253436323c323637343c3c36"
    输出例如: "+86 13797321993"
    """
    raw_bytes = bytes.fromhex(hex_str)
    decrypted = bytes([b ^ key for b in raw_bytes])
    return decrypted.decode("utf-8")

def encrypt_mobile(phone_str: str, key: int = 0x05) -> str:
    """
    将明文手机号加密为请求所需的 Hex 密文
    注意：号码格式需带国际区号和空格，如: "+86 13797321993"
    """
    raw_bytes = phone_str.encode("utf-8")
    encrypted = bytes([b ^ key for b in raw_bytes])
    return encrypted.hex()

# =====================================================================
# 2. 构造请求 Payload (支持动态修改手机号并自动 Zstd 压缩)
# =====================================================================
# 如果要换绑/查询新手机号，修改此变量即可（格式必须保留 "+86 "）
TARGET_PHONE = "+86 13797321993"

# 自动生成对应的 mobile hex 密文
encrypted_mobile = encrypt_mobile(TARGET_PHONE)
print(f"[*] 明文手机号: {TARGET_PHONE}")
print(f"[*] 混淆后 mobile 密文: {encrypted_mobile}")

# 验证解密还原
recovered_phone = decrypt_mobile(encrypted_mobile)
print(f"[*] 校验解密还原: {recovered_phone}\n")

# 还原完整的原始表单参数字典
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
    "mobile": encrypted_mobile,  # 动态填入加密手机号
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

# 序列化为 urlencoded 表单字符串
raw_payload_text = urllib.parse.urlencode(form_params)

# 使用 Zstandard 进行压缩生成 binary_payload
compressor = zstd.ZstdCompressor()
binary_payload = compressor.compress(raw_payload_text.encode("utf-8"))

# 动态计算 x-ss-stub (必须与 binary_payload 的 MD5 完全一致)
calculated_stub = hashlib.md5(binary_payload).hexdigest().upper()
print(f"[*] 动态计算的 x-ss-stub: {calculated_stub}")

# =====================================================================
# 3. 目标接口与请求上下文
# =====================================================================
url = "https://api5-normal-m-zjg.amemv.com/passport/safe/query_account/?passport-sdk-version=60653&request_from_account_sdk=1&is_from_ttaccountsdk=1&klink_egdi=AAKJ9bJ_ChbRIVSQM-jwMd2oepiR_SsdqTTHZwdwi_SUqh1ZfV6CbkCB&iid=2838290851722867&device_id=2825063062062503&ac=wifi&channel=huawei_1128_64&aid=1128&app_name=aweme&version_code=400100&version_name=40.1.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=400101&resolution=1080*2267&dpi=480&update_version_code=40109900&_rticket=1788485496748&package=com.ss.android.ugc.aweme&first_launch_timestamp=1788331347&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1788485495&cdid=67af36e4-fb19-4449-8a87-cc03892b9198&cronet_version=e6bfb5f9_2026-08-07&ttnet_version=4.2.301.7-douyin&use_store_region_cookie=1"

headers = {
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
    "x-ss-stub": calculated_stub,  # 同步绑定最新 stub
    "x-bd-content-encoding": "zstd",
    "x-tt-request-tag": "n=0;s=-1;p=0",
    "x-ss-dp": "1128",
    "x-tt-trace-id": "01-6a0af1650da0961404845a766a710468-6a0af1650da09614-00",
    "user-agent": "com.ss.android.ugc.aweme/400101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:e6bfb5f9 2026-08-07 QuicVersion:92fba84e 2026-08-05)",
    "accept-encoding": "gzip, deflate, br",
    "x-perseus": "RCRRRR80i/uMFhHgXp328T/dXoGiRLApKnK5YHiiXHLLRT4G+F3+R8d8c0WRpUzaWAviiUTWbn6MYPIR0Oluv5kdJftAprZqsTw21ltx99O1RTHfpiZWB6WiIqpbXnVrgHY2IqG34bbjJeXs6aACn/8/fV3VduZzliykLEWs+hIkX4YWKjf2dRQGr7AXHjpZPNPSKIuXLIKWgqXA6h4ASaK2yo5kdc7Pu0xmvQeU8CCHQnojC59fM6Z8XXmVg/nrcHsLiwdJJbJbtxeaTS4GzC3mjBnMQbs1M1HyZOcXtu2SyM5r5V/dQMvy1hJx6NxUXQjq18GKFMFx33JDLQ71+qnnWtb856vnJUHP9X3MaB1uunwSG0LcelEJSqX60ezxf/N88hjnCh3tiXLMWMrBpBBuWvWwEdGckhkGZ0kZHr/xYV237EKa8EGeuS3UeywOhuqJuf9yrcqtnnnxsJxdY8U3sQnIU3q/VDVnHQbLbVQQc4jJU5+FX+F7IfnGnrzOVqvQckKad6+TRnQKXQ/ILf0heoZhNCP5gy8VpPLjFJaO+czSok560nSyUfWA0yaAiS/T5Bq/E93f69E7PJQK5W/0IXt996b/wpxncgIi5zwb8ZuCY2sOUi7jogIF3of1zAqDzyo6+m+/qVfmJxK5BHiBPLGNYpjn9EawMsRR6noCUdG9kHM/cvF/eNptzKQnjMUfPE0CMNmegP3w9wU7cVxNlvkTscvvVK4lFCk0y93bqacFCmA5aHglh36dLGvc4fjNEKFCbuqNXCHu8VTiZgkSy1Hgw0rzP5YgQDyIJ+Gpqe91+Dw9pFH2nkTclZiOuIsWB6wqc27deKGOPyK8MoDlidc7Oifr664Pqx14515o90ecQ9I/s6SGQ0jFhP7f8bS5CO3++BePRGkGDdZiD8etCAV7iCGIF/sphe==",
    "x-medusa": "fx+aahOFsUA6hDX7+dWYALopPpSKsAANbfVVCvoPQVLFAJtQNTUghiJ5AVIFGEz/wK3Mliq9qFG3Beezuy0QzEg+XjcrQTVG7aFMV9HFpEGFp/UiCsb6OXxqi3eQeYS1BaFVin8FP8R5Qhe7DFZJh0Nv3peTOr11oWbOb60DYJeaHq4p5no08HR5TGM+npVWk5GE+2/J5bDM2tTQVgpZw52UFJ0ZTm/L2J3rywAS8GVAaljyWP0L2ErV3ffcXEQcKC9zy5USPX9ayxPZ0Zsmj7SsxAIPHJpSWj/CNzjGMVzXUtGukgiuD+aGYp2paqkZBc4v5+OnsRtSofh2+AcYbV+mCM1di6dEcov///+L////AHQ=",
    "x-argus": "eB+aag==",
    "x-gorgon": "8404c0cb0000942d662604bf358c1115245ce3058c69f4c78d06",
    "x-helios": "ayH3cytUxUuBDnFyue0VrmLefH8km/3hj2RwIfmYCudfNCgi",
    "x-ladon": "my+ssg==",
    "x-khronos": "1788485496",
}   

cookies = {
    "d_ticket": "d09705121c5385cd3fecf1a7576ea57108c87",
    "passport_csrf_token": "4497e804ab2f5ce60a39c10434b50d03",
    "sid_tt": "453d9fa2e69431b1c5275b624563c5da",
    "sessionid": "453d9fa2e69431b1c5275b624563c5da",
    "odin_tt": "cfc8bda60f28761e05932abe50ddfc1600ecc4575a7331aa09bab1ffdcf5cbc6cdbbd157447fc1b1517b335dbe246df6d63c80e1c0149f4f05bbbee79554d1c75e28185eb620f746e94725d462c99c56",
}

# =====================================================================
# 4. 执行请求发送
# =====================================================================
resp = requests.post(
    url,
    headers=headers,
    cookies=cookies,
    data=binary_payload,
    http_version=2,
    verify=False
)

print("=" * 60)
print("状态码:", resp.status_code)
print("响应内容:", resp.text)
