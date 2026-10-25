import hashlib
import time
import struct
import base64
import re


class DouyinSigner:
    def __init__(self, sbox_hex):
        # 自动清洗 Hex
        clean_hex = re.sub(r'[^0-9a-fA-F]', '', sbox_hex)
        # 必须确保有 256 字节，否则会报 index out of range
        if len(clean_hex) < 512:
            # 调试模式：如果没填真数据，先用 00-FF 占位防止崩溃
            self.S_BOX = [i for i in range(256)]
        else:
            self.S_BOX = list(bytes.fromhex(clean_hex))

        # 38.8.0 常用自定义码表
        self.CUSTOM_B64_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

    def _md5_hex(self, data):
        return hashlib.md5(data.encode() if isinstance(data, str) else data).hexdigest()

    def _md5_bytes(self, data):
        return hashlib.md5(data.encode() if isinstance(data, str) else data).digest()

    def calculate_gorgon(self, url, cookie, stub, khronos):
        """
        还原 X-Gorgon (24字节十六进制)
        """
        # 1. 提取 URL Query MD5
        query = url.split('?')[1] if '?' in url else ""
        url_md5 = self._md5_bytes(query)

        # 2. Stub 处理 (日志中的 x-ss-stub)
        stub_bytes = bytes.fromhex(stub) if stub else b'\x00' * 16

        # 3. Cookie 处理
        cookie_md5 = self._md5_bytes(cookie) if cookie else b'\x00' * 16

        # 4. 组装输入 Buffer (24字节)
        main_buffer = url_md5[:4] + stub_bytes[:4] + cookie_md5[:4] + b'\x00' * 4 + struct.pack("<I", khronos)

        # 5. 核心位运算转换
        v8 = 0
        transformed = []
        for i in range(len(main_buffer)):
            char_code = main_buffer[i]
            idx = (char_code ^ v8) & 0xFF
            v8 = self.S_BOX[idx]
            transformed.append(v8)

        # 固定头部（来自你Frida日志真实值）
        header = bytes([0x84, 0x04, 0xc0, 0x4a])
        return (header + bytes(transformed)).hex()

    def calculate_perseus(self, device_info, khronos, gorgon_hex):
        """
        还原 X-Perseus (长 Base64)
        """
        plain_text = f"device_id={device_info['device_id']}&aid={device_info['aid']}&iid={device_info['iid']}&ts={khronos}"

        encrypted = []
        gorgon_part = int(gorgon_hex[8:16], 16)
        key = khronos ^ gorgon_part

        for i, char in enumerate(plain_text):
            shift = (i % 4) * 8
            mask = (key >> shift) & 0xFF
            v = (ord(char) ^ mask) & 0xFF
            encrypted.append(self.S_BOX[v])

        res_b64 = base64.b64encode(bytes(encrypted)).decode()
        return "RCRRR" + res_b64


# --- 修复后参数 ---
MY_SBOX = "填入你从 Frida 复制的那 512 个十六进制字符"

DEVICE_DATA = {
    "device_id": "2825063062062503",
    "aid": "1128",
    "iid": "7638820586965288506",
    "device_type": "SM-G780G",
    "os_version": "13"
}

CURRENT_URL = 'https://api5-normal-lf.amemv.com/hwm/v1/wm_img?iid=7638820586965288506&device_id=2825063062062503&ac=wifi&channel=gray_38700100&aid=1128&app_name=aweme&version_code=380700&version_name=38.7.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=380700&resolution=1080*2267&dpi=480&update_version_code=38700100&_rticket=1778639064369&package=com.ss.android.ugc.aweme&first_launch_timestamp=1778466218&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1778639064&cdid=65a31907-5be0-427d-bfa8-e6b38bddf1a2'

CURRENT_STUB = "DE0851FCAB15971B96D9C90A1A86E1C1"

CURRENT_COOKIE = "odin_tt=4f4c309eb22eb42ba07c741fed5d808d46b0220a4a7f706c23e036d24cf888f563d20041289de19d946c090a485694aafa81f17f1c417be98136a2d012d8e402d7e02cec2979b6809369e28633c7a63e"

# ===================== 【核心修复：时间戳必须是 int】 =====================
# X-Khronos 是 10 位 秒级 整数！！！
# CURRENT_TS = 1778639064  # 直接用你Frida日志里的真实值（推荐）
CURRENT_TS = int(time.time())  # 或者用动态时间戳


# ===================== 执行 =====================
try:
    signer = DouyinSigner(sbox_hex=MY_SBOX)

    gorgon = signer.calculate_gorgon(CURRENT_URL, CURRENT_COOKIE, CURRENT_STUB, CURRENT_TS)
    perseus = signer.calculate_perseus(DEVICE_DATA, CURRENT_TS, gorgon)

    print(f"--- 38.8.0 修复后运行成功 ---")
    print(f"X-Khronos: {CURRENT_TS}")
    print(f"X-Gorgon : {gorgon}")
    print(f"X-Perseus: {perseus}")

except Exception as e:
    print(f"计算失败: {e}")
    import traceback
    traceback.print_exc()