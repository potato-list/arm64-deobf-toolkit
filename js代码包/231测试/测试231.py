import requests


headers = {
    "User-Agent": "com.ss.android.ugc.aweme/290801 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:3c733b66 2024-04-02 QuicVersion:92dcb149 2024-03-18)",
    "x-tt-request-tag": "t=0;n=0;s=0;p=0",
    "x-tt-dt": "AAA5NDXP7LDWSP5JMKZ54IR6672JRZDMJVUVPBLHJ5UXIFQAC2ROHTF7DA53PLXP6ZBB4QXHQI3KCRVTYW7HUDBCXW6JNXQGZAOL7NCYOVOZD7GZPLZEHOXT2JFCAG6HJ6JH4O5ZKCQ6Y2OR63NFCQY",
    "activity_now_client": "1763948989382",
    "x-ss-req-ticket": "1763948990358",
    "sdk-version": "2",
    "passport-sdk-version": "203207",
    "x-vc-bdturing-sdk-version": "3.7.2.cn",
    "x-tt-store-region": "cn-gd",
    "x-tt-store-region-src": "did",
    "x-ss-dp": "1128",
    "x-tt-trace-id": "00-b38d91340da0961404845a7f0e090468-b38d91340da09614-01",
    "x-argus": "vrkjaQ==",
    "x-gorgon": "8404a08c0005464794a5196c1789776930411b18e75651034f83",
    "x-helios": "R5w+d9CejeqX6XEju4861MyEBNylqooJLqCmFheDnSLsJtU4",
    "x-khronos": "1763948990",
    "x-ladon": "aSO5vg==",
    "x-medusa": "vbkjaUlRfJNpbv9SaJPrGel2QnG4cAABRDWu62BEAaiAOLgVYdPtzax8F0wrBMHBseOZp8AEiLC2YaZftrxXKDYtX351CvG9oThbXKSOnDEpdDbkd5J5V0vGwhPsXjI81K1JGNiMnnFR2dMJ3D4QmqAWR5EpwLzXvqDqMDZ+JP2FshpDtg3+twlZMPgZa2QEaggk6Qt6qDByTZ69MCUv41D97ipwGLqNzp/mUjPFHyv3uKVnvYfxdNpZmVSBc3UadGZV+l5qQH8JRSF/VHs+k4eg3HBuzc2K+i3HdjI3htses0ZeKXu+60hln4sBUZ6w89+krRDstP4DOGj09GRI8t1FeG6DNNihT5A7U8PjnmqzN0zJNF4FbMaosANOibzBeatPcMG83zQoOoTOwORYxS35Iatth1ZhSbPpQQc16JZRhiAnes7lCzmTKzhaRi8y3MhyNdXK/OKapO5bjw/Xe6DXPIS2sOgp5oZv5GPMTuC9EYvVnw60Jmg8TM6+sQ73Kt/DAAH0cwmflIp5qp37rjT0j2kuxj2v88Dah/6kOrrmtipOXRKSWeiAAZ2oju/yCzSzQCM0udGkkqV4XvK9e8X8/4cIww3R2IIB61dDZ1utEcOFE5SN2iFhOjGPPt8MvLYk5Tb1RQsEKr7FItonuvNOpXk2PnUXBo97q0v5QrrmloB78hVnY0aW08Evlk+l6dUTgwrL0s2qJpQjT8CLei4wpkSqDRmk+PxG95WfUJkiCptJMJDeejIY46wP4hD2Kqzaswg2bcwe81K+Uj1eu6K3mrqQ2ZpceQgae4Q3bekE4PIm6Y8idKoZTtei2UpVcIVpdgarNa0A7P6anjxXNeor5pgPxqoZtko8cnZEkmUzpdvizoNqytTTZ40H4hhZsv+kch448tEeu0KRWDTPXZDgNvbcav/4DyH/+Aoh/ic="
}
cookies = {
    "store-region": "cn-gd",
    "store-region-src": "did",
    "install_id": "203830594111834",
    "ttreq": "1$bd8cfc123c5f1fe55e1937b1ca0d320e6662960f",
    "passport_csrf_token": "7524d183779af166fa87bc5d38641e5a",
    "passport_csrf_token_default": "7524d183779af166fa87bc5d38641e5a",
    "odin_tt": "1ce45ce050c6df3bf6c0aa740ce6983b93d208fd20fa63921b702ec20eae2f6273ae13b86c8658a65328665f450f32f3090a0d903dd8e973d60d59f7c4663189e4786ac8ac77df90197ad9d20deee41e"
}
url = "https://api5-normal-m-yz.amemv.com/aweme/v1/danmaku/get_v2/"
params = {
    "item_id": "7565461265449176357",
    "start_time": "0",
    "has_total": "true",
    "total": "199",
    "danmaku_density": "-1",
    "authentication_token": "MS4wLjAAAAAA_euSgWPnQtSHDxQ0dnbmHlVRhdpvh_bofBcA3wVVsqNkEieEFVMt4zG5WB1Y34N0nIe_j25q-pdOgM-7iJ7FvFu4DNTMZ_dUpnbHmWzR4KJvoa_fjoaihCTWVaLzHOsbDQT2g4mawAr44FCbdn3GNsleRteZB4sVUvWuGcxhpdtqwcEyr6Yxgaao5W2pEKKgJtlTzSTsJ6WIzE_0wG2t3UBQ0SrIJWL31hcL3ynQObVs-58OMLt91K6I92A7jav3",
    "duration": "12134",
    "is_lvideo": "false",
    "iid": "203830594111834",
    "device_id": "2825063062062503",
    "ac": "wifi",
    "channel": "douyinweb1_64",
    "aid": "1128",
    "app_name": "aweme",
    "version_code": "290800",
    "version_name": "29.8.0",
    "device_platform": "android",
    "os": "android",
    "ssmix": "a",
    "device_type": "SM-G780G",
    "device_brand": "samsung",
    "language": "zh",
    "os_api": "33",
    "os_version": "13",
    "manifest_version_code": "290801",
    "resolution": "1080*2267",
    "dpi": "480",
    "update_version_code": "29809900",
    "_rticket": "1763948990356",
    "first_launch_timestamp": "1763713681",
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
    "ts": "1763948989",
    "cdid": "4d360cd5-65b7-452d-a2dd-c80fb2faa640"
}
response = requests.get(url, headers=headers, cookies=cookies, params=params)

print(response.text)
print(response)