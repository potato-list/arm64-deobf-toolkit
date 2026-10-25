import base64
import json
import secrets
import string
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode, quote

import requests
import urllib3
from Crypto.Cipher import DES, PKCS1_v1_5
from Crypto.PublicKey import RSA
from Crypto.Util.Padding import pad, unpad

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


BASE_URL = "https://official.gkoudai.com/"
REAL_TIME_PATH = "officialNetworkApi/getRealTimeQuote"
HISTORICAL_LINE_PATH = "officialNetworkApi/kline/TimeChatByDate"
QUOTES = {
    "伦敦金（现货黄金）": "12",
    "伦敦银（现货白银）": "13",
}

EPID = "a6c89023-9472-4f30-81cf-8c7dea62aae5"
VERSION = "3.8.6"
WEB_PLATFORM = "WIN"

DES_IV = b"sojexcom"

RSA_PUBLIC_KEY = """-----BEGIN PUBLIC KEY-----
MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQCSXd2sXgyTCjAcY+oeFZ/UvqRINzCFuyki506XEnyUyxJSilCvPkfoeqE4O292Fi3h/jtECNAc77P1/tcqq+RiQAZV7ZBNMWAs2XBu5wUU16uM87c+Lts7RGabAR4CyPMs9ue0bUY1AscHev8bkZRzfwX+LeyoI9XxDHM4mUQjEwIDAQAB
-----END PUBLIC KEY-----"""


def get_des_key():
    chars = string.digits + string.ascii_letters
    return "".join(secrets.choice(chars) for _ in range(8)).encode("ascii")


def des_encrypt(text: str, key: bytes) -> str:
    cipher = DES.new(key, DES.MODE_CBC, DES_IV)
    encrypted = cipher.encrypt(pad(text.encode("utf-8"), DES.block_size))
    return base64.b64encode(encrypted).decode("ascii")


def des_decrypt(ciphertext_base64: str, key: bytes) -> str:
    ciphertext = base64.b64decode(ciphertext_base64)
    cipher = DES.new(key, DES.MODE_CBC, DES_IV)
    plaintext = cipher.decrypt(ciphertext)
    plaintext = unpad(plaintext, DES.block_size)
    return plaintext.decode("utf-8")


def rsa_encrypt_key(des_key: bytes) -> str:
    public_key = RSA.import_key(RSA_PUBLIC_KEY)
    cipher = PKCS1_v1_5.new(public_key)
    encrypted = cipher.encrypt(des_key)
    return base64.b64encode(encrypted).decode("ascii")


def get_headers():
    return {
        "accept": "application/json, text/plain, */*",
        "epid": EPID,
        "web_platform": WEB_PLATFORM,
        "user-agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 "
            "(KHTML, like Gecko) gkoudai/3.8.6 "
            "Chrome/96.0.4664.110 Electron/16.0.6 "
            "Safari/537.36"
        ),
        "version": VERSION,
        "accept-encoding": "gzip, deflate, br",
        "accept-language": "zh-CN",
    }


def request_encrypted(path, params):
    des_key = get_des_key()
    plain_params = urlencode(params)
    x = des_encrypt(plain_params, des_key)
    y = rsa_encrypt_key(des_key)
    final_url = f"{BASE_URL}{path}?x={quote(x, safe='')}&y={quote(y, safe='')}"

    resp = requests.get(
        final_url,
        headers=get_headers(),
        timeout=30,
        verify=False,
    )
    resp.raise_for_status()
    if not resp.content:
        raise RuntimeError("服务器返回了空响应")

    try:
        outer = resp.json()
    except requests.exceptions.JSONDecodeError as exc:
        raise RuntimeError(
            f"服务器没有返回 JSON：status={resp.status_code}, "
            f"content-type={resp.headers.get('content-type')}, "
            f"body={resp.text[:300]!r}"
        ) from exc

    if outer.get("status") != 1000:
        raise RuntimeError(f"接口返回错误: {outer}")

    encrypted_data = outer.get("data")
    if not encrypted_data:
        raise RuntimeError(f"响应中没有 data: {outer}")

    try:
        plaintext = des_decrypt(encrypted_data, des_key)
        return json.loads(plaintext)
    except (ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError("行情数据解密失败或解密结果不是 JSON") from exc


def get_real_time_quote(qid):
    return request_encrypted(REAL_TIME_PATH, {"qid": qid})


def get_candle_at_time(qid, target_time):
    result = request_encrypted(
        HISTORICAL_LINE_PATH,
        {
            "qid": qid,
            "date": target_time.strftime("%Y-%m-%d"),
        },
    )
    regions = result.get("data", {}).get("data", [])
    candles = [
        candle
        for region_data in regions
        for region in region_data.get("region", [])
        for candle in region.get("quotes", [])
    ]
    if not candles:
        return None

    target_timestamp = int(target_time.timestamp() * 1000)
    candle = min(candles, key=lambda item: abs(int(item["t"]) - target_timestamp))
    return {
        "time": int(candle["t"]),
        "open": Decimal(str(candle["o"])),
        "high": Decimal(str(candle["h"])),
        "low": Decimal(str(candle["l"])),
        "close": Decimal(str(candle["c"])),
    }


def extract_prices(result, qid, quote_name):
    quotes = result.get("data", [])
    valid_quotes = []

    for quote_data in quotes:
        try:
            if str(quote_data.get("qid")) != str(qid):
                continue
            price = Decimal(str(quote_data["price"]))
            timestamp = int(quote_data["time"])
            valid_quotes.append((timestamp, price))
        except (KeyError, TypeError, ValueError, InvalidOperation):
            continue

    if not valid_quotes:
        raise RuntimeError(f"返回数据中没有有效的{quote_name}价格")

    current_price = max(valid_quotes, key=lambda item: item[0])[1]
    prices = [item[1] for item in valid_quotes]
    return {
        "current": current_price,
        "high": max(prices),
        "low": min(prices),
    }


def find_price_near_time(result, qid, target_time):
    target_timestamp = target_time.timestamp() * 1000
    candidates = []

    for quote_data in result.get("data", []):
        try:
            if str(quote_data.get("qid")) != str(qid):
                continue

            timestamp = int(quote_data["time"])
            candidates.append(
                {
                    "time": timestamp,
                    "price": Decimal(str(quote_data["price"])),
                    "difference": abs(timestamp - target_timestamp),
                }
            )
        except (KeyError, TypeError, ValueError, InvalidOperation):
            continue

    if not candidates:
        return None

    return min(candidates, key=lambda item: item["difference"])


def print_quote_prices(quote_name, qid, target_time=None):
    result = get_real_time_quote(qid)
    prices = extract_prices(result, qid, quote_name)

    print(quote_name)
    print("现在价:", prices["current"])
    print("最高价:", prices["high"])
    print("最低价:", prices["low"])

    if target_time is not None:
        candle = get_candle_at_time(qid, target_time)
        if candle is None:
            print(f"{target_time.strftime('%H:%M')}历史行情: 没有返回该分钟 K 线")
            return

        actual_time = datetime.fromtimestamp(candle["time"] / 1000)
        print(f"{target_time.strftime('%H:%M')}历史 K 线（实际时间 {actual_time.strftime('%H:%M:%S')}）")
        print("开盘价:", candle["open"])
        print("最高价:", candle["high"])
        print("最低价:", candle["low"])
        print("收盘价:", candle["close"])


if __name__ == "__main__":
    # 例如查询今天 14:30 附近的价格；不需要时改为 None。
    target_time = datetime.now().replace(
        hour=13,
        minute=59,
        second=0,
        microsecond=0,
    )

    for name, quote_id in QUOTES.items():
        print_quote_prices(name, quote_id, target_time)
        print()






