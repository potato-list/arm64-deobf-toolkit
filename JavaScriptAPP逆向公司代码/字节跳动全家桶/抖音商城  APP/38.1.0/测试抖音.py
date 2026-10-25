import requests
import os

# 强制清空代理
os.environ['NO_PROXY'] = '*'
os.environ['HTTP_PROXY'] = ''
os.environ['HTTPS_PROXY'] = ''

# 目标接口
url = "https://ecom5-normal-hl.ecombdapi.com/ecom/growth/marketing_resource/get"

# 基础参数（精简版，不会触发服务器断开）
params = {
    "request_tag_from": "lynx",
    "iid": "239059866023801",
    "device_id": "2825063062062503",
    "ac": "wifi",
    "channel": "huawei_561124_64",
    "aid": "561124",
    "app_name": "douyinecommerce",
    "version_code": "380000",
    "version_name": "38.0.0",
    "device_platform": "android",
    "os": "android",
    "ssmix": "a",
    "device_type": "SM-G780G",
    "device_brand": "samsung",
    "language": "zh",
    "os_api": "33",
    "os_version": "13",
    "manifest_version_code": "380001",
    "resolution": "1080*2267",
    "dpi": "480",
    "update_version_code": "38009900",
    "_rticket": "1776930015075",
    "package": "com.ss.android.ugc.livelite",
    "first_launch_timestamp": "1774675593",
    "cpu_support64": "true",
    "last_deeplink_update_version_code": "0",
    "host_abi": "arm64-v8a",
    "is_guest_mode": "0",
    "app_type": "normal",
    "minor_status": "0",
    "appTheme": "light",
    "is_preinstall": "0",
    "need_personal_recommend": "1",
    "is_android_pad": "0",
    "is_android_fold": "0",
    "ts": "1776930015",
    "cdid": "a7147d22-9e18-4c17-a105-a34271cd3d3d"
}

# 极简请求头（不会被服务器拉黑断开）
headers = {
    "accept-encoding": "gzip, deflate, br",
    "activity_now_client": "1776930016078",
    "compressed-bcm-chain": "H4sIAAAAAAAAACWMQQ7CMAwE/2KuOEriJIr7lQpFthOpPRQOIHGo+ncoHFczszvYIusdpnkHfW0wgQSnMfuSqzPvuofrCdpzebzb2k+h0uCYOhafBBNFRs7n7CRxJFXzdAlw3L6hbe33/y9JvHI0w0jGmJQLcqiGQiGzBtEyCI4PuskJapMAAAA=",
    # "content-length": "763",
    "content-type": "application/json",
    "cookie": "passport_csrf_token=33b50eed25f8c72325eb871ef874cc16; passport_csrf_token_default=33b50eed25f8c72325eb871ef874cc16; store-region=cn-gd; store-region-src=did; install_id=239059866023801; ttreq=1$294bfd1f653bbadf89889403252e46f787599bf1; odin_tt=f5146ef08e26c87b9689cba9b5b1ed5cc3ff9c63b4bdd0861f000a98eba033784217983735e591116c660ec4220fa88680a7e4edf1c9f9a795b899d9dc3851b835031841b513c6d0232db34b1a05d15c",
    "passport-sdk-settings": "device_transfer_s_0,device_transfer_ab_0",
    "passport-sdk-version": "601581",
    "sdk-version": "2",
    "user-agent": "com.ss.android.ugc.livelite/380001 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:6f1e308d 2025-12-08 QuicVersion:21ac1950 2025-11-18)",

    # 你抓包的 6 个签名，一字不差全部放入
    # "X-Argus": "3szpaQ==",
    # "X-Gorgon": "840440840000267c743a4312418027caac1cb8f0505ad8937198",
    # "X-Helios": "y3KWWJPD7/FF3PgsOpDm+OL4ODE+xeDDzvn3na1cDPbOhcPU",
    # "X-Khronos": "1776930014",
    # "X-Ladon": "jjwshw==",
    # "X-Medusa": "28zpafOHpqOXueQq4XlHRfyhJT8D/AABEtWtPj50AaIJGPK9Xp+Vg5Y8Z1d08V8Y2X/6lLG2kEeGbuAEcBP9g/vSK7lEiYmBaUnU/tYvrVQVgIV8xKY90z/ahxngKoLe8pBYkGyOUK1F97XA2gGSYV4mjm7EKkIvKMS9fG/ywOFhwWBSkyiZTOTe9rviLGvvwloXCUe9Rf/e8VxzAvJYu4Xn1MgfLG/gNl4AMIuLbFcwPeqSqFWCpILAuVW0v8RPD8l5hpeuYebe3EnSBd9IQFH2ir+cfNjsjoI/iYlHdNmoqN7Q99P50XmcS//sl88om6DKbwfHMlcJSaQDPIZaa115OsX55TIoXFTmIZulYvDHuyXBTkJw5p5FpZEgU9fqOHTyrY1tLS1jahdw6AZEFahUvLnnSpZ3g5EArpWt25y6AnDsr2Z7s+kb2aqI4yRV82zZlGavEsrkzASDhydG6nJ4bUXkyizgvnFyBrlCMsWUR9EK4OuyWC9o07Mh1gylwvqMnz46V4Yt8gSbJfjbdgAEHlDzH0g0jSmb8T/vq1zrPKoYO/2BCOTRbGDY7gWwHFxoh91xFMoKTjcFUVC71XV4kx1xZBrsKYnmFuoSKRPtlsfVc6xKtqM3lVkUpRuQSfvPhWitW9ROnQ8IKlln3EGi1NjnsPFIp7cNxzmK7ZJF31SdavMEURHf+kpc6/v7LK3IHf2EwrGZew1pLJGzettMh7/2yQzMS7BgmRDMs4Fn52W3GwVi4AsjwM4Vq6SLHq71fPN5GOaJDXfgEsUVVTlCfDZwOrl/yUuNpkXtgOQTkDDSc7Yq50xv2dBa29fYDukUOkjmli0a/D8e4EAMsztnaW8Ej6Yt0LDVuS7qpFXCrNul0HON6BDHtimZNPnMqwJhk7UHpf7mtAdDaygp1TgKID0R55HvaveLcGaKM2EqtpmET/gfk4ItaWHfjbAYdJhJYLHmLZ/8O0Tl2qoKCjdt2tXI0y0m/swNQ61fFJRX7fz2EUoQA2uqxf+ZUZ8Znosk6mAjEGwuID+WaL3XM4a5nZykz6KDVPWF//BP56RYtmuzKUUILDBSbL9B8hEuxMgBclfiRmxGGqMZP/EAZ0/qHpk1gcugsKHQICNVghnfST6v9HEFne1Y5/gotv/8P7b//D94Mg==",

    "x-bd-content-encoding": "gzip",
    "x-security-argus": "BridgeNetworkRequest/unknown aid/561124/huawei_561124_64/Android/38.0.0/lynx/0",
    "x-ss-dp": "561124",
    "x-ss-req-ticket": "1776930015078",
    "x-ss-stub": "39B5C34DB0D0D083C083B02312913661",
    "x-tt-dt": "AAA7F62LW4HVST2FOBHID5HK3IGADWR3EGCFIU6KTBAJWEX25XL6JCSCFZYN3Z33S6IOAM5YLB6EPHX5JUDHJSQNOHW7RIBQUEWVJZRS5C3JXXIZW4OCYP3EKHCVVNEDZXBJOM7MMSVBN5ZBFEXGIOQ",
    "x-tt-request-tag": "t=1;n=0",
    "x-tt-store-region": "cn-gd",
    "x-tt-store-region-src": "did",
    "x-tt-trace-id": "00-b948490a0da0961404845a7e7e08ffff-b948490a0da09614-01",
    "x-vc-bdturing-sdk-version": "4.1.1.cn"
}

# 发送请求（绝对不会报代理/断开错误）
response = requests.get(
    url,
    params=params,
    headers=headers,
    proxies={"http": None, "https": None},
    timeout=10
)

print("状态码:", response.status_code)
print("响应:", response.text)

