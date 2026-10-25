import json
import time
import random
import base64
import requests
from dy_proto import EecryptParams
from header import get_params_encrypturl, xssstub_hash_md5_hex, url_encode
from xgEncrypt import encrypt_gorgon
from xhEncrypt import encrypt_helios
from xmEncrypt import gen_medusa
from pprint import pprint
def lower_header(header: dict):
    return {str(k).lower(): v for k, v in header.items()}
def generate_signatures(surl, params, devices, data, common=None, header=None, lanusk="", log=False):
    if devices:
        for k, v in devices.items():
            if k in data:
                data[k] = v
    data_type = header.get("content-type", header.get("Content-Type", ""))
    xg_rand = random.randint(0, 0xFFFF)
    url, url_params, x_common = get_params_encrypturl(surl, params=params, devices=devices, common=common)
    khronos = int(time.time())
    params_obj = EecryptParams()
    params_obj.khronos = str(khronos)
    params_obj.ladon = base64.b64encode(khronos.to_bytes(4, 'big')).decode()
    params_obj.argus = base64.b64encode(khronos.to_bytes(4, 'little')).decode()
    params_obj.gorgon = encrypt_gorgon(data, url_encode(url_params), khronos, xg_rand, data_type)
    params_obj.helios = encrypt_helios(khronos, rand=0)
    params_obj.medusa = gen_medusa(
        url,
        url_params,
        devices,
        data,
        khronos,
        lanusk,
        dataType=data_type
    )
    signatures = {
        'x-khronos': params_obj.khronos,
        'x-gorgon': params_obj.gorgon,
        'x-ladon': params_obj.ladon,
        'x-argus': params_obj.argus,
        'x-helios': params_obj.helios,
        'x-medusa': params_obj.medusa
    }

    print(signatures)
    if data:
        signatures["x-ss-stub"] = xssstub_hash_md5_hex(data=data, dataType=data_type)
    headers = header.copy() if header else {}
    headers = lower_header(headers)
    headers.update(signatures)
    if devices:
        headers["x-tt-dt"] = devices.get("device_token", "")
        headers["user-agent"] = devices.get("user-agent", "")
    return {
        "signed_url": url,
        "headers": headers,
        "common_params": x_common
    }

if __name__ == '__main__':
    timestamp10 = int(time.time())
    timestamp13 = int(time.time() * 1000)

# 以下为测试demo
    def get_detail(devices):
        url = 'https://pigeon.snssdk.com/client/getOnSaleProduct'
        params = {
            'shop_id': '240701344',
            'page': '0',
            'page_no': '0',
            'page_size': '10',
            'live_request_from_jsb': '1',
            'webcast_sdk_version': '3820',
            'live_sdk_version': '340101',
            'gamecp_sdk_version': '3820',
            'webcast_language': 'zh',
            'webcast_locale': 'zh_CN',
            'webcast_gps_access': '2',
            'current_network_quality_info': '{"http_rtt":154,"tcp_rtt":5,"quic_rtt":5,"downstream_throughput_kbps":9316,"net_effective_connection_type":4,"video_download_speed":-1,"quic_receive_loss_rate":-1,"quic_send_loss_rate":-1}',
            'device_score': '8.0862',
            'address_book_access': '2',
            'user_id': '3771775762301968',
            'is_pad': 'false',
            'is_android_pad': '0',
            'is_landscape': 'false',
            'carrier_region': 'CN',
            'sec_user_id': 'MS4wLjABAAAACtksboEtGr7RoSu7IZtIwppE1rAj5QJMMrdhhWRO-aX9vYkPRnd3Ct5u40tnk5bc',
            'klink_egdi': 'AAJ_lZXSAlL7L989mVloz0BZN-j9yTC3X30cyCSZKSD9k7hhVz6bceMn',
            'iid': '3229703203481895',
            'device_id': '1893789759179467',
            'ac': 'wifi',
            'channel': 'vivo_1128_64',
            'aid': '1128',
            'app_name': 'aweme',
            'version_code': '340100',
            'version_name': '34.1.0',
            'device_platform': 'android',
            'os': 'android',
            'ssmix': 'a',
            'device_type': 'M2007J22C',
            'device_brand': 'Redmi',
            'language': 'zh',
            'os_api': '31',
            'os_version': '12',
            'manifest_version_code': '340101',
            'resolution': '1080*2197',
            'dpi': '440',
            'update_version_code': '34109900',
            '_rticket': '1767774944247',
            'package': 'com.ss.android.ugc.aweme',
            'mcc_mnc': '46011',
            'first_launch_timestamp': '1767768874',
            'cpu_support64': 'true',
            'last_deeplink_update_version_code': '0',
            'host_abi': 'arm64-v8a',
            'is_guest_mode': '0',
            'app_type': 'normal',
            'minor_status': '0',
            'appTheme': 'light',
            'is_preinstall': '0',
            'need_personal_recommend': '1',
            'is_android_fold': '0',
            'ts': '1767774943',
            'cdid': 'c3f2a75a-1f53-47a1-8ef8-2539a5c5b83d'
        }
        headers = {
            # 'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Content-Type': 'application/json',
            'Cookie': 'passport_csrf_token=7e3f61e0a88844687280e9c81cd0885e; passport_csrf_token_default=7e3f61e0a88844687280e9c81cd0885e; install_id=3229703203481895; ttreq=1$849f0f6d4a68b83490c97d1e4f81a09d783efb83; multi_sids=3771775762301968%3Ad36918325cd9bad984671bfd1d45ca2a; odin_tt=abb14e72107a58861b03947a3263927db4d3f04e469138919d8b45f26fe74d1bd422117b690d49a189a73d6b19cf33848804a884e6cfead4a677f9982befefaf0c17438596faa29cb8bda6337192086b; passport_assist_user=Ck_JSisjkG8ZeFAvq22c1AXh1a_rwF8316fO1gHMF2vraqRhkV-K88uaQkKtzdcIHF9TTfj4Jg8j3BFfokJ7OAcNd2adc0Xridj-7FeJFfa5GkoKPAAAAAAAAAAAAABP7E6qmBYNC91iuM0N_p2NttbFh5tDtGlLsCcvaMAwkaF8xmeKzJ2ZLwfmVPuI6l4JnBDgn4YOGImv1lQgASIBA56X9mU%3D; n_mh=9-mIeuD4wZnlYrrOvfzG3MuT6aQmCUtmr8FxV8Kl8xY; sid_guard=d36918325cd9bad984671bfd1d45ca2a%7C1767768896%7C5184000%7CSun%2C+08-Mar-2026+06%3A54%3A56+GMT; uid_tt=57faf853fbacf4bbf3c95b0f51e88bff; uid_tt_ss=57faf853fbacf4bbf3c95b0f51e88bff; sid_tt=d36918325cd9bad984671bfd1d45ca2a; sessionid=d36918325cd9bad984671bfd1d45ca2a; sessionid_ss=d36918325cd9bad984671bfd1d45ca2a; session_tlb_tag=sttt%7C12%7C02kYMlzZutmEZxv9HUXKKv_________6STTZk_wU6Hbkk4CBg2MZTg9hzxZbzEtW5Xtyop5f2RY%3D; is_staff_user=false; store-region=cn-bj; store-region-src=uid; ticket_guard_has_set_public_key=1',
            'Host': 'pigeon.snssdk.com',
            'User-Agent': 'com.ss.android.ugc.aweme/340101 (Linux; U; Android 12; zh_CN; M2007J22C; Build/SP1A.210812.016; Cronet/TTNetVersion:201f28c2 2025-03-27 QuicVersion:ed2ea7c5 2025-03-27)',
            # 'X-Argus': '4BpeaQ==',
            # 'X-Gorgon': '840400ea0000606761173fcb9cb4ce03c0227c1baad1b408c660',
            # 'X-Helios': 'zVCrAxgCD2xS48cc/3KlfG3nQWZEkaDG09JFoG5sriZuzYME',
            # 'X-Khronos': '1767774944',
            # 'X-Ladon': 'aV4a4A==',
            # 'X-Medusa': '5Rpeac1REaOpb1Mq36/wRcJ3kj+PbAABgjXhDdo/gfoGWJ+QpcmnzlzbUIeQ4saUpwXXqBjbQqtuSN+RIH1tB0bORtn+yPjKZDSrsNPs6pLGkAAP2XzdseSyLvMzo8Gl0b5yLBdz1p1ftOHt2hdb0Lso+TnK89uOhXM5SFYeHOuXKzH7IaRKvwr91occxQZg40t2MgQ0dQsRNnKxhh2VJ64wycRYh/Xjo1IbLLD3CvS05XsUH9Qexfqc/rtWp8idgiiY/aGD/b2L3Qa33FOWZHRXaRgWDbB5Kf+DaCCZ2OZoFSwmerFF3PKnXtalXmfsx/+p3X4tDF/N7lLhI+Z9UxWVL8yN3/sc3Uo5moWiEJj8b0ZVh35mhBv7qwsGrESTnKXMXjHpAQzV8R8sU/bNL3F7Yi1ZDzxA4m/Jawpg5dwDwLEnhMs6iYZOphMZuR88jVdotXs7VNNrEo5b69+bzkRmZbwR4PbtQIieOaMPq0cZ/EJiOYULXipd1YSI9JnydtfCuUDhAyW3spB2b6G8YXPezCFLo8iWyOBusPgDlJepLodFY6jpCavPcVXWzvAIidXSfoOQceOCMO7t9qW3/cBR2aFMPnfsNZx3A2kWZ9akS074z0jkcim7z1PABAo5HmgxnbJ+3jn/kGta+HGH4QYLK1YXeGPRv86OGFxj7FDOwiWrHYkoSHY3Km+bJjVlAJ/au0HbM+ChKc3xvZGSE0oFgObPygea8Tjvcg01xReKeA2sVLlANxicogeFFcwvxFBEjjn/hMJLNj73xnpD42Tedv3vLz8PNWFj8/8lQxkMb57Ldhio+MyCgZbCmyGR9VwtQJdI/mL9mVhuJbG4n91Hbz3yZMM94OjWIVX0JetI02oV+SjmroNPrAQ2PSjh8hyl3UQfH/1eVTigJNpJ2RuVf9SjXPZ/gTmO6cS0CvELHTuLDkRUEnx5/QvpjBVHHSz9IEMpeEZm6ktzf5XLGbWXflWCihTbKUSD47ONRDTBXav8GZIbx1vhT4nBwtmXJ9n/Q6vcqhLR6EHbEc901xrux2QbAf90HKGnIl5yuvTa+UOMaGL/+C9j//gvY/ph',
            # 'X-SS-REQ-TICKET': '1767774944248',
            # 'X-Soter': 'AAEAAgABAgICAwIEAgUCAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA',
            'X-Tt-Token': '00d36918325cd9bad984671bfd1d45ca2a04251a575d81b612693f7ad20f991fc7f5433cf114a43a560afceb2789cdce5efa814bc26ad542b45935e6450388f10d5e7bfe5ac22254eae69bb222c745b5105c74ca6a9ec9faac07a2e4f903e6e1aa7dc--0a490a20b2acd22ce737623d7cb88c59cc2c8526831c1b6ee4a96f51534543256318fca41220b9dba32c14787ff719848dfd4a364f19b253c38bbdb2776af20a0b258b765b6118f6b4d309-3.0.1',
            # 'activity_now_client': '1767774944063',
            # 'bd-ticket-guard-client-data': 'eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc2Nzc3NDk0NCwidHNfc2lnbiI6IiIsInRzX3NpZ25fcmVlIjoidHMuMS4yN2E5NTY0ZDU4NWU2ODhmNmM4NTk5MGIwMTdhZDVkODBkZmI0MTEyNzc1MjAyYTcwMTBkN2E1ZWY4NjVjYzRkYzRmYmU4N2QyMzE5Y2YwNTMxODYyNGNlZGExNDkxMWNhNDA2ZGVkYmViZWRkYjJlMzBmY2U4ZDRmYTAyNTc1ZCIsInJlcV9zaWduIjoiIiwicmVxX3NpZ25fcmVlIjoiT2VGWUJ0bjM4ZGs2WGVrcVpHWUNnM2tvdXpjaXRESC9JbmRmOTRaOGNWTVx1MDAzZCJ9',
            # 'bd-ticket-guard-iteration-version': '3',
            # 'bd-ticket-guard-ree-public-key': 'BDlkGgnsTAro/uEl1oTC1YMYq2wRq1ARVHQWY97+feggZEdcIhMIsrQNTG/mYTFREKtTjoWtsY8GXsCW/Ded4LA=',
            # 'bd-ticket-guard-version': '3',
            'hybrid-app-engine': 'lynx',
            'passport-sdk-version': '505220',
            'sdk-version': '2',
            'session-tlb-tag': 'sttt|12|02kYMlzZutmEZxv9HUXKKv_________6STTZk_wU6Hbkk4CBg2MZTg9hzxZbzEtW5Xtyop5f2RY=',
            'token-tlb-tag': 'sttt|4|bPmSICdFQNUIzSXhLKock__________mL1rAXjvRDx3EbsZHDWHG8HyCpdovDsF9vLbjVXpZHOk=',
            # 'x-bd-kmsv': '1',
            'x-tt-dt': 'AAA5ULSHIXGLDVF7Z2HV2J4RKWPRFT4E3S5JAJI32GPECGDMKYZZKHHS36KFND6TFCX3KPMYHOHLJEZQTGHRUE5SY4SWHXXXVYA2XKIGORQGXNJF54QZDDRWFCFNE',
            'x-tt-request-tag': 's=-1;p=0',
            'x-tt-store-region': 'cn-bj',
            'x-tt-store-region-src': 'uid',
            'x-tt-token-supplement': '047364fc5d617ed9ac77615c9fd7938909e8a050586b55c77a340a358fc1b8b08254fd65bd87953e2677fb713b54893db02880f16b6fad3b8f17a67f2e1cb2bceee',
            'x-tt-trace-id': '01-9798fd9a0d6ba6449e00acbf17bd0468-9798fd9a0d6ba644-00',
            'x-vc-bdturing-sdk-version': '3.7.6.cn',
        }
        sign_result = generate_signatures(url, params, devices, {}, '', headers, '')
        response = requests.get(url=sign_result['signed_url'], headers=sign_result['headers'])
        return response.text


    def post_sku_demo(product_id, devices):
        url = "https://ecom5-normal-hl.ecombdapi.com/live/promotion/common_skus/"
        params = {
            "klink_egdi": "AAJXBo81oVeb0e_HCw9nP24PflGrniAZJV2YMtsXNSAWJ-IIv0jEozTm",
            "iid": devices['iid'],
            "device_id": devices['device_id'],
            "ac": "wifi",
            "channel": "update",
            "aid": "1128",
            "app_name": "aweme",
            "version_code": "340600",
            "version_name": "34.6.0",
            "device_platform": "android",
            "os": "android",
            "ssmix": "a",
            "device_type": "JEF-AN00",
            "device_brand": "HUAWEI",
            "language": "zh",
            "os_api": "31",
            "os_version": "12",
            "manifest_version_code": "340601",
            "resolution": "1080*2153",
            "dpi": "480",
            "update_version_code": "34609900",
            "_rticket": str(timestamp13),
            "first_launch_timestamp": "1753706159",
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
            "ts": str(timestamp10),
            "cdid": "2ea2ae92-8e8f-4134-a6cc-203aeb6b2cd0"
        }
        headers = {
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Passport-Sdk-Version": "203207",
            "X-Vc-Bdturing-Sdk-Version": "3.7.2.cn",
            "x-tt-token": "0041f17d550bc03fbc205b20dc91ed09f004678bc28172df0d31fcae58dd983e343c17508942fb14a37965a7498ca570a6c07055ed27b5dba5afcc07ac5be359bcab66a1c49171e9f7515e9646a2c28c72e4394d4e176214e3961287d9c7b5bda69ae--0a490a20228853b20fd13bd690442cb4219770f7bd9d999fb2dbd9c37ad3c260f8c6c7ab122049cd4564d2f08bb2a64a815ebdab896d5507cc89569e9ec5a533ee4ee7648ae318f6b4d309-3.0.1",
            "Cookie": "passport_csrf_token=72e83d2653a5b88e79df96813f74957b; passport_csrf_token_default=72e83d2653a5b88e79df96813f74957b; store-region=cn-hl; install_id=3484801018395076; ttreq=1$36b96dfef24ef29f74bac2b7d5c6a2f5c7bd19bb; passport_mfa_token=CjYnWPdF3GQp2IuwyVPIPgGUcPqwT85ZzWLk%2B3jpcbxVLBc%2BZLC0HSNS3eaLs5LYN5fJ8vCEs%2FQaSgo8AAAAAAAAAAAAAE9JvH7bB927izLqK%2BwU4hIpZ2JTQaBPGCn1D1r9AwWgAhFA8GF15kyT9FkgwjK3hjayEL%2F59w0Y9rHRbCACIgEDXsV8ZQ%3D%3D; d_ticket=77beec27e6b679eddac402aab6f9fd45a00ac; multi_sids=2612892404289140%3A41f17d550bc03fbc205b20dc91ed09f0; odin_tt=b0077bd85d360a280054b4569b820c016c55ea46ab53bddf5c30b4282775aabe9a076cbcc36eb29934f1c5f5f6ea197b4caaf94df5aa5fb406e5b26195a3b9a50823d31d21481a7019c5a62ed445a952; passport_assist_user=CkGsBfx6f2SpYoAZSLqfQguPBEqKdhUl-WFZDafC0xGg8VB_Bv8wxnGMA0TXyu9wi8ZAkZ8JRhuKmaO5yaHgf763xRpKCjwAAAAAAAAAAAAAT0ka0yoKQdS7MSQgf8iOrXXJhGaoyfHyoe4wLf5oRvTC1sB0AW8Ursa3ng6mzlASkOgQv_n3DRiJr9ZUIAEiAQNe5JBu; n_mh=4prk0RNjAH2Q2wHLwtLHeVPHv5wuFDM5qqyPSGWzadY; sid_guard=41f17d550bc03fbc205b20dc91ed09f0%7C1753706196%7C5184000%7CFri%2C+26-Sep-2025+12%3A36%3A36+GMT; uid_tt=c6094e5f185b782f53669a3fc45e8b4c; uid_tt_ss=c6094e5f185b782f53669a3fc45e8b4c; sid_tt=41f17d550bc03fbc205b20dc91ed09f0; sessionid=41f17d550bc03fbc205b20dc91ed09f0; sessionid_ss=41f17d550bc03fbc205b20dc91ed09f0; session_tlb_tag=sttt%7C19%7CQfF9VQvAP7wgWyDcke0J8P________-6BQ054bu8c5rXiYO2Uldid3H4Kfo4vx1AMiTRAMq5nv0%3D; is_staff_user=false; store-region-src=uid; ticket_guard_has_set_public_key=1",
        }
        data = {
            "promotion_id": product_id,
            "product_id": product_id,
            "author_id": "",
            "author_open_id": "",
            "sec_author_id": "",
            "room_id": "",
            "button_type": "0",
            "scene_type": "901",
            "action_type": "3",
            "use_new_price": "1",
            "address_id": "",
            "marketing_channel": "",
            "gps_on": "0",
            "entrance_info": "{\"btm_list\":\"[\\\"a1.b5267.c0.d0\\\",\\\"a1.b4001.c16765.d971911\\\",\\\"a1.b250658.c2432.d8869\\\",\\\"a1128.b0438.c0.d0\\\"]\",\"app_version\":\"29.8.0\",\"update_version_code\":\"29809900\",\"in_sec_graph\":0,\"ecom_sec\":\"\",\"bst_group_type\":\"\",\"bst_form_info\":\"a1.b4001.c16765.d971911\",\"enter_from_btm\":\"a1.b4001.c16765.d971911\",\"resp_from\":\"sati\"}",
            "combination_id": "",
            "default_select": "{\"buy_num\":1,\"disable_hotsale_select\":false,\"disable_server_specs_default_select\":false,\"last_selected_sku_id\":\"3442410105261314\"}",
            "order_param": "{\"is_multi\":true}",
            "extra_params": "",
            "channel_id": "",
            "channel_type": "0",
            "height_percent": "73",
            "sku_optimize_type": "5",
            "spec_mode": "2",
            "spec_mode_time": "0",
            "address_detail": "{\"address_list\":[{\"address\":{\"id\":\"7089223928975032617\",\"address_type\":3,\"extra\":{\"log_id\":\"202504231221322C315C3F3FB8361C5287\",\"strategy\":\"fall_back\"}},\"biz_code\":\"xiaodian.supermarket_pop\"}]}",
            "toutiao_app_id": "0"
        }
        sign_result = generate_signatures(url, params, devices, data, '', headers, '')
        # print(sign_result)
        # print('六神：', sign_result['headers'])
        response = requests.post(url=sign_result['signed_url'], headers=sign_result['headers'], data=data)
        return response.text

    detail_devices = {
        "device_id": '2965853298524746',
        "iid": '2965853298528842',
        "device_token": 'AAA3TG6S5JBTUOPSEYMDXP6AIXVZ6ZLEGXJRBJHIPRLG5WCVIQWCIGFBDINRTPHLMX6GZRXNS7IQSC72PG6SUG4ZNI63G2A7UPLCUBQU3HGL4XUFWJXBSIYKXOV6MICQPNLKKCL43N4ULGVKVTGSUKA',
        "user-agent": 'EffectCam 16.3.0 rv:16.3.0.2 (iPhone; iOS 15.8.2; zh-Hans_US) Cronet',
    }
    result = get_detail(detail_devices)
    # print('\n结果：', result)

    sku_devices = {
        "device_id": '4441677353455709',
        "iid": '3484801018395076',
        "device_token": 'AAAZTKHIVO7VPY3ZHPKVBIMEYCP34WU7YJYUDM3LODXFS24PCEU5N4YA6YH2NLKDDIJ6LYRLTYLNQ5KQJBFNGNE4CSQDGRWSS6Z3S3J7D2S5FYQZPFJWKS5OQEGRAHGJA5O3K4APKGZWMAZE6Q6CZVA',
        "user-agent": "com.ss.android.ugc.aweme/290801 (Linux; U; Android 12; zh_CN; Redmi K30 Pro; Build/SKQ1.211006.001;tt-ok/3.12.13.1)",
    }
    result = post_sku_demo('3566393882239498201', sku_devices)
    # print('\n结果：', result)




