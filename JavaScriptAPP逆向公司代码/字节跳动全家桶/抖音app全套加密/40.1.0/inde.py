import requests

# 接口地址及 URL 参数
url = "https://api5-platform-lf.amemv.com/aweme/v2/aweme_search/feed/stream"
params = {
    "klink_egdi": "AAI0SQBxSsb0ZE1l4JUMLvfVeH0K4z7ZRoQys05EtQOm8MmD_cqUZKn3",
    "iid": "2838290851722867",
    "device_id": "2825063062062503",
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
    "manifest_version_code": "400101",
    "resolution": "1080*2267",
    "dpi": "480",
    "update_version_code": "40109900",
    "_rticket": "1788418427031",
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
    "ts": "1788418426",
    "cdid": "67af36e4-fb19-4449-8a87-cc03892b9198",
}

# 请求头
headers = {
    "host": "api5-platform-lf.amemv.com",
    "x-tt-dt": "AAA5VWTLKUMECGNS53ZXRWYQNHAWMNWUTMRKMWH5A6NBCBKVGOF2PRRT42Q75UNRUJLMWKMTGZ6HYFF7UYA3E3DJFRX46LIDRDYBBB23RVINA56KXPWPPLEA3236NOOQ2CNJVGDCSYHSCFEG6KK3RTA",
    "activity_now_client": "1788418427123",
    "x-ss-req-ticket": "1788418427032",
    "x-bd-kmsv": "1",
    "bd-ticket-guard-display-os-version": "TP1A.220624.014.G780GXXSFEYC1",
    "bd-ticket-guard-version": "3",
    "bd-ticket-guard-ree-public-key": "BEBlGyhFPmmsFbsOuSciEUXgZwy60ILSpK0pCeBKBVILuak0U61j7fliIbYgVjr3BSiFhW1KIoVNov+6mum74iI=",
    "x-tt-passport-mfa-token": "CjY69J/jKE93CmpjHe7G9LzNfRIhHmDwCvehliRmne6KJDSbzPR3XgrCrAJpSAm1LpT5zoKMJKkaSgo8AAAAAAAAAAAAAFDavHpqDz2/bPZBm3RRkWM3LhgooUtr9Xa+LPQxJxJIz3LcJ9YlTjAOpvjGV6LAzCHnENOWmw4Y9rHRbCACIgED0yPaNg==",
    "x-tt-token-supplement": "0593919ff34d85bacb9178f2b2c6530b22a1249528238320fbe84d4bfe06a737400ec8fe9113325fb64584f03f16d762fd75000ac5c651af6e0620e077dc9215dec",
    "passport-sdk-settings": "device_transfer_s_0,device_transfer_ab_0",
    "token-tlb-tag": "sttt|2|KxWyhxGmIqQELIwO1vuXH__________wECUQRfQq4sMPd6KUqaAGd7YYWfo1aFtUcJIlz9iLM94=",
    "bd-ticket-guard-client-data": "eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc4ODQxODQyNywidHNfc2lnbiI6IiIsInRzX3NpZ25fcmVlIjoidHMuMS42NGIzZTUxNmFhNDQ4MTMyOWU2MjBiZWE5OTQ3MzMyZjAzMGE5OWYwMjA1YzU3NThmNzNkNDk5NGZjY2VmMTg1YzRmYmU4N2QyMzE5Y2YwNTMxODYyNGNlZGExNDkxMWNhNDA2ZGVkYmViZWRkYjJlMzBmY2U4ZDRmYTAyNTc1ZCIsInJlcV9zaWduIjoiIiwicmVxX3NpZ25fcmVlIjoiUDBPeEFOSGJUSlhuNEhhR0MyUVJCYXhRNTNDU0kyWGNOWGpiSGRycC8vbz0iLCJyZWVfb3B0X2FiX2dyb3VwIjoiYW5kcm9pZF9yZWxlYXNlXzM5NjAifQ==",
    "sdk-version": "2",
    "session-tlb-tag": "sttt|10|RT2fouaUMbHFJ1tiRWPF2v_________GJNF5MUVBCG8WHzTUNIdyOCTSXLyFje4UBRYmJU3SE7I=",
    "bd-ticket-guard-iteration-version": "3",
    "bd-ticket-guard-client-cert": "cHViLkJHeStWNkpiWlpyT3RBdnlSMFdpK3p6S2w0bkRJR1pmbXg4ek9UY2NYaWlGSXFnZmdpNzNkcGpPZzBuaGthK255VldxeGtDSGZIK3Bmb3g2UXpyRENIMD0=",
    "bd-ticket-guard-static-sign": "MEUCIQDcc9gX8SZ1FCTiT5mj9mCnR4dqpsZGbQTL3Wb2q38QAQIgFhvb4x4v1iRxvC3J7hzxVhyHt4J6BVsuqWqsNHtNUUc=",
    "bd-ticket-guard-static-ts-sign": "ts.1.5c22d7a3142a225c393e67b894fb7bd93f7ad8b07dd77e05c2de3406f7e5066bc4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d",
    "x-tt-token": "00453d9fa2e69431b1c5275b624563c5da0597763d9634dedec152779fb5684b5bb5d7ec304b381dfe03db3a65c7820db2e998d3df29b68ab1bdb0cdc59293068952ffa2e729802f9be874633e663c9a9ff04d874140488bcfd0b4c58140d6aad0dd81fa00f1875d9928ae4514a1a4f72fa9ba1e6e9173329693a39c59e0561f272b9--0a490a20757e7a1245a45c8fb67e28624beea1c33eb735f96c2d11d8ee80fcff7f58bc171220ae3efcf75cb19aedfc239bb5310355c7ce874ee83f784e466de519c24787108e18f6b4d309-3.0.3",
    "bd-ticket-guard-key-sign": "568368b9ae72be3978eceb8f3477e29c246d9f8e6af5b76436595a3bcc70fe7cc4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d",
    "bd-ticket-guard-sec-ts": "#eiDgGC941dJJ5iKcd/ZsnHMBfwRtw76Ilw77Bbhp6DvxSbP3kTbe8Nyd+uHR",
    "passport-sdk-version": "60653",
    "x-vc-bdturing-sdk-version": "4.2.0.cn",
    "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
    "x-ss-stub": "049F53C1A8D1B14A8F05CC282D685F9A",
    "x-bd-content-encoding": "zstd",
    "x-tt-store-region": "cn-hb",
    "x-tt-store-region-src": "uid",
    "x-tt-request-tag": "n=0;s=-1;p=0",
    "x-ss-dp": "1128",
    "x-tt-trace-id": "01-660b8a3f0da0961404845a7093db0468-660b8a3f0da09614-00",
    "user-agent": "com.ss.android.ugc.aweme/400101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:e6bfb5f9 2026-08-07 QuicVersion:92fba84e 2026-08-05)",
    "accept-encoding": "gzip, deflate, br",
    "x-perseus": "7R777HwNRRKO2MGk2NrD9UnvEJAnjsuGaklhlQfyHEqmc+Fejyw8SMysuTSDpZKibtpaMJY9kXo0gZOqdXQjbzkjHkbJ7JOqda4sCR7/A/4/49tnEajbmzgCEeozVJICPCRndqNd+U0qR9kJOdMtij4sg10Qbp3KtSBpTP+kSd1muH7n5qXI17tt4UWPIAYvXdpFM5XS7ywiijZV7N27NbPDhRRcnaaupmbslJqBBnHa8909GwuAGff1KGwJy1yVPopwd1voVmcACHvhSQAciMvgcrirEwftrN2kaAAk8H4BogViZ3W1oBnYcNReR0ex08FOttz58Nj5IoC1SUNlNf8zXbmhnJr7mz9fW+T2Kd81TkPT3o2EPMTU3wfdkdRf7Qop7MDKXRe3og3Ab0WzksJ8JSYaT/ZRZMjTS2E7jnPZlJK9bq7D0XAAvp3EZrmqFsY+GOZNEBlqehgYeHPD0czizuwE3ubxmXIKI7hYNmZZ8ouPzoPczLNCGektK1tI2zSBKwEGYCJLPj6jVscSkMOSUJWh4XzQgUP9fkaKjb0Wnr0qRwVhg0o/J7l6QsioVSVclF1i2nc8ZgujIEiCJJrCod2Bc040oifpVU7EVbKjzo1hjfWgVg10Z8EUMttN3s53CD/UCvj8nr6rVtgKVh844a+eESt+AQSJ9dB6QzSk2wLeXxfd3vQQqaYuFz62q/W0STxV8kCfNCP4hbqGbo5r8SszNNOr4kP9VkMsJ8EVjAsvzd0tJQ4n9wCnH8A1nOnEw/zUW3Sn7k+YXpUjpu9R8dhEK1Gd91qXbjDj2YpGf8GeQwxRLUZkebARusx0t7CPdO/6Z2SZVf8h8vjajl0N/KMuxfksjaexQb77ro6n8FDvCqK/cVv7U4u2DMorUNjqyRRjfTywortVK/lwzIpHaMoz2reX6xT6/g2=",
    "x-medusa": "fRmZahGDskA4gjb7+9ObALgvPZQ2mgANk/JvZ+CLspK13RRHE7UqwfR9AdoZmLUqdk8x63HLWmtsGV3mZm7hXEupq/9uH3k+iFcqVpb1UEnZtwzxzk4quaw4LnQa/bymPT0tedWuZAfAGO16xShhBDErTjc05Io5cm4hgK5x0o+M8Z21tBfj5bc+zt6iG6A6jc2G5f8wasNQS9BzMqdSrvm6N55/XUbgDa2xgi4GonDkqe/H/Uuoc9oV8nUPB4/77DRkl+sZ59IXYYLqmk8lKZ56njKXqhYuoXQZGsKxNzKtpU24MsxYBR7mMPvm6chYCMfnyGR8GT6EZ0qaaPb/p3dHdEsWDV1ilZxJEzZEouBlNJLzdblRPJW9ne6kc+yIA3h57u/A7YAbb6rPs8VgsaErayKFeUBkJ+zFXWfn//xn5//4c2g=",
    "x-argus": "ehmZag==",
    "x-gorgon": "84046078040055f47d8f0f6b60cc21d743bb863d0471d7cb4e33",
    "x-helios": "D5W8VbnZw8HGkipIk+4JuMPJiPPVi/8gC6brS+LW4/s+JYfb",
    "x-ladon": "spkOAw==",
    "x-khronos": "1788418426",
}

# 登录与会话 Cookie
cookies = {
    "install_id": "2838290851722867",
    "ttreq": "1$47a0b073ac09ab8209462cf23880862e9f1d564b",
    "passport_csrf_token": "4497e804ab2f5ce60a39c10434b50d03",
    "passport_csrf_token_default": "4497e804ab2f5ce60a39c10434b50d03",
    "d_ticket": "d09705121c5385cd3fecf1a7576ea57108c87",
    "is_staff_user": "false",
    "has_biz_token": "false",
    "ticket_guard_has_set_public_key": "1",
    "sessionid": "453d9fa2e69431b1c5275b624563c5da",
    "store-region": "cn-hb",
    "store-region-src": "uid",
}

# POST 请求体数据
# 原始 cURL 中使用 Reqable 临时缓存文件: @"C:\Users\...\029e071b-c5fa-4f44-b522-22e8b24f96cf"
# 这里需要读取对应的二进制数据或替换为实际表单数据
file_path = r"C:\Users\Administrator\AppData\Roaming\Reqable\tmp\029e071b-c5fa-4f44-b522-22e8b24f96cf"

try:
    with open(file_path, "rb") as f:
        payload = f.read()

    response = requests.post(
        url,
        params=params,
        headers=headers,
        cookies=cookies,
        data=payload,
        timeout=10,
    )

    print("状态码:", response.status_code)
    # 响应可能采用 zstd 或 gzip 压缩，通常 requests 会自动处理标准压缩格式
    print("响应内容:", response.text[:500])

except FileNotFoundError:
    print(f"未找到抓包缓存文件: {file_path}，请提取原始 Body 内容。")
except Exception as e:
    print(f"请求失败: {e}")
