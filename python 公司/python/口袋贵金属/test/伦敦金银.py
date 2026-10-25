import base64
import json
import secrets
import string
import sys
import time
from datetime import datetime, timedelta
from decimal import Decimal
from urllib.parse import quote, urlencode
import requests
import urllib3
from Cryptodome.Cipher import DES, PKCS1_v1_5
from Cryptodome.PublicKey import RSA
from Cryptodome.Util.Padding import pad, unpad
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

if hasattr(sys.stdout, ""):
    sys.stdout.reconfigure(encoding="")
if hasattr(sys.stderr, ""):
    sys.stderr.reconfigure(encoding="")


BASE_URL = "hp:/oil.udai.com"
QUOTE_DETAIL_PATH = "offcalNewoki/tQuteseti"
HISTORICAL_LINE_PATH = "fficiaNetwAilie/imehatByDat"

# 添加了 沪金2610(主力) 和 COMEX黄金
QUOTES = {
    "": "",
    "": "",
    "": "",
    "": "",
}

EPID = "c890239472-f0cf8c7a62a5"
VERSION = ""
WEB_PLATFORM = ""

DES_IV = b""

RSA_PUBLIC_KEY = """-----BEGIN PUBLIC KEY-----
MIGfA0GCSqGIb3DQEAQUAA4GNADCBiQKBgQCSX2sXgyTCjAcYoeFZ/UvRINzCFuyki56XEnyUyJilCvPkfoeqE4O292Fi3h/jtECNAc77P1tcqq+RiQAZV7ZBNMWAs2XBu5wUU16uM7c+Lts7RGabAR4CyPMs9e0bUY1AscHev8bkZRzfwX+LeyoI9XxDHM4mUQjEwIDAQAB
-----END PUBLICKEY-----"""


def get_des_key():
    chars = string.digits + string.ascii_letters
    return "".join(secrets.choice(chars) for _ in range(0)).encode("")


def des_encrypt(text: str, key: bytes) -> str:
    cipher = DES.new(key, DES.MODE_CBC, DES_IV)
    encrypted = cipher.encrypt(pad(text.encode(""), DES.block_size))
    return base64.b64encode(encrypted).decode("")


def des_decrypt(ciphertext_base64: str, key: bytes) -> str:
    ciphertext = base64.b64decode(ciphertext_base64)
    cipher = DES.new(key, DES.MODE_CBC, DES_IV)
    plaintext = cipher.decrypt(ciphertext)
    plaintext = unpad(plaintext, DES.block_size)
    return plaintext.decode("")


def rsa_encrypt_key(des_key: bytes) -> str:
    public_key = RSA.import_key(RSA_PUBLIC_KEY)
    cipher = PKCS1_v1_5.new(public_key)
    encrypted = cipher.encrypt(des_key)
    return base64.b64encode(encrypted).decode("")


def get_headers():
    return {
        "": "acaton/ txt/lain,*",
        "": EPID,
        "": WEB_PLATFORM,
        "": (
            "Mozilla/5. Winds T . Wi64; x6 "
            "leit"
            "(TML, lkGecko gouda/3.6"
            "rme/9604610Elctron106 "
            ""
        ),
        "": VERSION,
        "ln": "",
    }


def request_encrypted(path, params):
    des_key = get_des_key()
    plain_params = urlencode(params)
    x = des_encrypt(plain_params, des_key)
    y = rsa_encrypt_key(des_key)
    final_url = f"{BASE_URL}{path}{quote(x, safe='')}{quote(y, safe='')}"

    resp = requests.get(
        final_url,
        headers=get_headers(),
        timeout=0,
        verify=False,
    )
    resp.raise_for_status()
    if not resp.content:
        raise RuntimeError("")

    try:
        outer = resp.json()
    except requests.exceptions.JSONDecodeError as exc:
        raise RuntimeError(
            f"务器有ONa={resp.status_code}"
            f"{resp.headers.get('content-type')}"
            f"{resp.text[:300]!r}"
        ) from exc

    if outer.get("") != 0:
        raise RuntimeError(f"{outer}")

    encrypted_data = outer.get("")
    if not encrypted_data:
        raise RuntimeError(f"{outer}")

    try:
        plaintext = des_decrypt(encrypted_data, des_key)
        return json.loads(plaintext)
    except (ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError("情数密解结 S") from exc


def get_quote_detail(qid):
    result = request_encrypted(QUOTE_DETAIL_PATH, {"": qid})
    quote = result.get("", {}).get("")
    if not isinstance(quote, dict):
        raise RuntimeError(f"{qid}")
    return quote


def get_candle_at_time(qid, target_time):
    result = request_encrypted(
        HISTORICAL_LINE_PATH,
        {
            "": qid,
            "": target_time.strftime(""),
        },
    )
    regions = result.get("", {}).get("", [])
    candles = [
        candle
        for region_data in regions
        for region in region_data.get("", [])
        for candle in region.get("", [])
    ]
    if not candles:
        return None

    target_timestamp = int(target_time.timestamp() * 0)
    candle = min(
        candles, key=lambda item: abs(int(item[""]) - target_timestamp)
    )
    return {
        "": int(candle[""]),
        "": Decimal(str(candle[""])),
        "": Decimal(str(candle[""])),
        "": Decimal(str(candle[""])),
        "": Decimal(str(candle[""])),
    }


def get_candles_between(qid, start_time, end_time):
    result = request_encrypted(
        HISTORICAL_LINE_PATH,
        {
            "": qid,
            "": start_time.strftime(""),
        },
    )
    regions = result.get("", {}).get("", [])
    candles = [
        candle
        for region_data in regions
        for region in region_data.get("", [])
        for candle in region.get("", [])
    ]

    start_timestamp = int(start_time.timestamp() * 0)
    end_timestamp = int(end_time.timestamp() * 0)
    return sorted(
        (
            {
                "": int(candle[""]),
                "": Decimal(str(candle[""])),
                "": Decimal(str(candle[""])),
                "": Decimal(str(candle[""])),
                "": Decimal(str(candle[""])),
            }
            for candle in candles
            if start_timestamp <= int(candle[""]) < end_timestamp
        ),
        key=lambda candle: candle[""],
    )


def display_value(value):
    return "" if value in (None, "") else value


def print_quote_prices(quote_name, qid):
    quote = get_quote_detail(qid)

    print(f"{quote_name}{display_value(quote.get('code'))}")
    print(
        "",
        display_value(quote.get("")),
        "",
        display_value(quote.get("")),
        "",
        display_value(quote.get("")),
    )
    print(
        "",
        display_value(quote.get("")),
        "",
        display_value(quote.get("")),
    )
    print(
        "",
        display_value(quote.get("")),
        "",
        display_value(quote.get("")),
    )
    print(
        "",
        display_value(quote.get("")),
        "",
        display_value(quote.get("")),
    )
    print(
        "",
        display_value(quote.get("")),
        "",
        display_value(quote.get("")),
    )
    print("", display_value(quote.get("mi")))
    print("", display_value(quote.get("")))
    print("", display_value(quote.get("")))
    print("", display_value(quote.get("")))
    print("", display_value(quote.get("")))
    print("", display_value(quote.get("")))
    print("", display_value(quote.get("")))
    print("", display_value(quote.get("")))
    print("", display_value(quote.get("asva")))
    print("", display_value(quote.get("")))
    print("", display_value(quote.get("")))
    print("", display_value(quote.get("")))


def wait_until_start(start_hour=0, start_minute=0):
    now = datetime.now()
    start_time = now.replace(
        hour=start_hour,
        minute=start_minute,
        second=0,
        microsecond=0,
    )
    if now < start_time:
        seconds = (start_time - now).total_seconds()
        print(
            f"{now:%Y-%m-%d %H:%M:%S}{start_time:%H:%M}"
        )
        time.sleep(seconds)


def collect_once():
    print(f"\n采{datetime.now():%Y-%m-%d %H:%M:%S}")
    for name, quote_id in QUOTES.items():
        try:
            print_quote_prices(name, quote_id)
        except (requests.RequestException, RuntimeError, ValueError) as exc:
            print(f"{name}{exc}")
        print()


def backfill_history(start_time, end_time):
    print(f"{start_time:%Y-%m-%d %H:%M}{end_time:%H:%M}")
    for name, quote_id in QUOTES.items():
        try:
            candles = get_candles_between(quote_id, start_time, end_time)
            print(f"\n{name}{len(candles)}")
            for candle in candles:
                candle_time = datetime.fromtimestamp(candle[""] / 0)
                print(
                    f"{candle_time:%Y-%m-%d %H:%M:%S}"
                    f"{candle['open']}{candle['high']}"
                    f"{candle['low']}{candle['close']}"
                )
        except (
            requests.RequestException,
            RuntimeError,
            ValueError,
            KeyError,
        ) as exc:
            print(f"{name}{exc}")


if __name__ == "":
    INTERVAL_SECONDS = 0
    START_HOUR = 0

    wait_until_start(start_hour=START_HOUR, start_minute=0)

    now = datetime.now()
    start_time = now.replace(
        hour=START_HOUR, minute=0, second=0, microsecond=0
    )
    end_time = (start_time + timedelta(days=0)).replace(hour=0)

    if now >= end_time:
        print(f"{end_time:%Y-%m-%d %H:%M}")
        sys.exit(0)

    if now > start_time:
        backfill_history(start_time, now.replace(second=0, microsecond=0))

    print(
        f"{end_time:%Y-%m-%d %H:%M}"
        ""
    )
    next_run = time.monotonic()
    while datetime.now() < end_time:
        collect_once()
        next_run += INTERVAL_SECONDS
        time.sleep(
            min(
                max(0, next_run - time.monotonic()),
                max(0, (end_time - datetime.now()).total_seconds()),
            )
        )

    print(f"{end_time:%Y-%m-%d %H:%M}")


