import base64
import hashlib
import random
import time
from urllib.parse import urlencode, urlparse, parse_qs
from xGorgonEncrypt import get_xgorgon
from xHeliosEncrypt import get_xhelios
from xMedusaEncrypt import get_xm_enc

class Encrypt:
    def __init__(self,deviceInfo):
        self.deviceInfo = deviceInfo
        self.sourceInfo = {
            'aid': 1128,
            'bit': 64,
            'appVersion': '40.5.0',
            'device_platform': 'iphone',
            'mssdkVersionStr': 'v04.09.00-ml-iOS',
            'mssdkVersionInt': 67698689,
        }
        self.st = time.time()
    def sign_ios(self, url, data: dict = None, params: dict = None, header: dict = None, devices: dict = None, x_common_params_v2: str = None, lanusk = None, prl="ios_v3"):
        if params:
            x_params = params.copy()
            if x_common_params_v2:
                x_params.update(self.extract_url_params(x_common_params_v2))
            if devices:
                for k, v in devices.items():
                    if k in x_params:
                        x_params[k] = v
            eurl = url.split("?")[0] + "?" + urlencode(x_params) if "?" in url else url + "?" + urlencode(x_params)
            url_params = x_params
        elif x_common_params_v2:
            x_params = {}
            x_params.update(self.extract_url_params(x_common_params_v2))
            if devices:
                for k, v in devices.items():
                    if k in x_params:
                        x_params[k] = v
            eurl = url.split("?")[0] + "?" + urlencode(x_params) if "?" in url else url + "?" + urlencode(x_params)
            url_params = x_params
            res_x_params = urlencode(x_params)
        else:
            eurl = url
            url_params = self.extract_url_params(eurl)
        res_hx_params = {}
        if x_common_params_v2:
            res_hx_params.update(self.extract_url_params(x_common_params_v2))
            if devices:
                for k, v in devices.items():
                    if k in res_hx_params:
                        res_hx_params[k] = v
        six = self.calc_6god(eurl, bytearray(urlencode(data), "UTF-8"), self.deviceInfo, self.sourceInfo, lanusk=lanusk, platform=prl)
        et = str(time.time() - self.st) + " Second."
        if not params and x_common_params_v2:
            six["x-common-params-v2"] = res_x_params
        result_data = {}
        if header:
            header.update(six)
            result_data["url"] = eurl
            result_data["header"] = header
            result_data["timerConsuming"] = et
        else:
            result_data["url"] = eurl
            result_data["header"] = six
            result_data["timerConsuming"] = et
        if res_hx_params:
            result_data["res_hx_params"] = urlencode(res_hx_params)
        return result_data
    def calc_6god(self, url, data=bytes(0), deviceInfo=None, sourceInfo=None, lanusk=None, platform="ios"):
        if deviceInfo is None:
            deviceInfo = {}
        ss = [110, 80, 119, 97, 104, 100, 114, 101, 110, 108, 47, 86, 57, 69, 69, 72, 55, 70, 100, 67, 121, 116, 90, 67, 105, 65, 116, 103, 111, 89, 84, 68, 83, 55, 57, 121, 87, 70, 108, 73, 120, 110, 69, 61]
        xk = int(time.time())
        callTimes = random.randint(100, 2000)
        stub = bytes(0)
        if data:
            stub = bytes(hashlib.md5(data).hexdigest(), encoding="UTF-8")
        xg = get_xgorgon(xk, url, data)
        xm = get_xm_enc(sourceInfo, deviceInfo, url, xk, stub, callTimes, ''.join(chr(byte) for byte in ss), '712198790', lanusk, platform)
        xh = get_xhelios(xk, sourceInfo, '712198790')
        xx = {
            'X-Ladon': base64.b64encode(xk.to_bytes(4, 'big')).decode(),
            'X-Khronos': str(xk),
            'X-Argus': base64.b64encode(xk.to_bytes(4, 'little')).decode(),
            'X-Gorgon': xg,
            'X-Helios': xh,
            'X-Medusa': xm
        }
        if data:
            xx["X-SS-STUB"] = stub.decode().upper()
        return xx
    def extract_url_params(self, url) -> dict:
        params = {}
        parsed_url = urlparse(url) if "?" in url else urlparse(f"https://www.av.cn/?{url}")
        query_string = parsed_url.query
        if query_string:
            query_params = parse_qs(query_string)
            for key, value in query_params.items():
                params[key] = value[0]
        return params
    def xor_encrypt(self,s):
        chars = '0123456789abcdef'
        arr = [i ^ 5 for i in s.encode()]
        result = ''
        for b in arr:
            result += chars[(b & 255) >> 4]
            result += chars[(b & 255) & 15]
        return result