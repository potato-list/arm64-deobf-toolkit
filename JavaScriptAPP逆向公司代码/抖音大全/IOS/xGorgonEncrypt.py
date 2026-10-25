import random
import struct
from copy import deepcopy
from hashlib import md5


def key_schedular(key):
    j = 0
    s = [i for i in range(256)]
    for i in range(256):
        j = (j + s[i] + key[i % len(key)]) % 256
        s[i], s[j] = s[j], s[j]
    return s


def pseudo_random_generator(s, input):
    i, j = 0, 0
    key_stream = []
    for k in range(0, len(input)):
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[j]
        t = (s[i] + s[j]) % 256
        key_stream.append(s[t])
    return key_stream


def encryption(key, plain_text):
    uni_key = [c for c in key]
    s = key_schedular(uni_key)
    key_stream = pseudo_random_generator(s, plain_text)
    ciphertext = []
    for i in range(len(plain_text)):
        ciphertext.append(key_stream[i] ^ plain_text[i])
    return bytearray(ciphertext)


def reverse(byte):
    binary_str = bin(byte)[2:].zfill(8)
    left_reverse = binary_str[:4]
    right_reverse = binary_str[4:]
    new_binary_str = right_reverse + left_reverse
    return int(new_binary_str, 2)


def reverse_bit(b):
    binary_str = bin(b)[2:].zfill(8)
    left_reverse = binary_str[:4][::-1]
    right_reverse = binary_str[4:][::-1]
    new_binary_str = right_reverse + left_reverse
    new_byte = int(new_binary_str, 2)
    return new_byte


def encrypt_barr(input):
    arr = deepcopy(input)
    length = len(arr)
    for i in range(length):
        a = reverse(arr[i])
        b = arr[(i + 1) % length]
        arr[i] = (reverse_bit(a ^ b) ^ 0xeb)&0xff
    return arr


def XG(xk, url, data):
    gorgonArr = bytearray()
    zeroPad = bytearray([0] * 4)
    if url:
        gorgonArr += bytes.fromhex(md5(bytearray(url, "UTF-8")).hexdigest()[:8])
    else:
        gorgonArr += zeroPad
    if data:
        gorgonArr += bytes.fromhex(md5(data).hexdigest()[:8])
    else:
        gorgonArr += zeroPad

    gorgonArr += bytes.fromhex("01010504")
    gorgonArr += struct.pack(">I", int(xk))
    s1 = [0x00, 0x20, 0x40, 0x60, 0x80, 0xa0, 0xc0, 0xe0]
    rand1 = random.randint(0, 255)
    rand2 = s1[random.randint(0, 7)]
    rc4Key = [0x05, 0x00, 0x50, rand1, 0x47, 0x1e, 0x00, rand2]
    cipherText = encryption(rc4Key, gorgonArr)
    arr = encrypt_barr(cipherText)
    versionCode = bytes.fromhex("8404")
    keyData = rand2.to_bytes(1, byteorder="little") + rand1.to_bytes(1, byteorder="little")
    xg = versionCode + keyData + bytes.fromhex(get_str(length=4)) + arr
    return xg.hex()


def get_xgorgon(xk, url, data=""):
    return XG(xk, url.split("?")[1], data)


def get_str(length=4):
    seed = list('0123456789abcdef')
    return ''.join([random.choice(seed) for _ in range(length)])


GORGON_84_MAGIC = bytes([0x4A, 0x16, 0x47, 0x6C, 0x84, 0x04])


def _rc4_xg(data: bytearray, key: bytes) -> bytearray:
    s = list(range(256))
    j = 0
    for i in range(256):
        j = (j + s[i] + key[i % len(key)]) % 256
        s[i], s[j] = s[j], s[i]

    i = j = 0
    result = bytearray(len(data))
    for k, v in enumerate(data):
        i = (i + 1) & 0xFF
        x = s[i]
        j = (j + x) & 0xFF
        y = s[j]
        s[i], s[j] = s[j], s[i]
        result[k] = v ^ s[(s[i] + s[j]) & 0xFF]
    return result


def compute_xssstub_md5(data, data_type=None) -> str:
    if not data:
        return ""
    if data_type == "md5" and isinstance(data, str):
        return data.upper()
    m = md5()
    if isinstance(data, str):
        m.update(data.encode("utf-8"))
    elif isinstance(data, (bytes, bytearray)):
        m.update(data)
    elif isinstance(data, dict):
        import urllib.parse
        m.update(urllib.parse.urlencode(data).encode("utf-8"))
    return m.hexdigest().upper()


def encrypt_gorgon_v8404(
    body,
    query: str,
    khronos: int,
    xg_rand=None,
    data_type="application/octet-stream;tt-data=a"
) -> str:
    if xg_rand is None:
        xg_rand = random.randint(0, 0xFFFF)

    xg_seed = 320
    body_md5 = compute_xssstub_md5(data=body, data_type=data_type).lower() if body else ""

    data = bytearray(md5(query.encode("utf-8")).digest()[:4])
    if len(body_md5) > 0:
        data += bytes.fromhex(body_md5)[:4]
    else:
        data += bytearray([0, 0, 0, 0])

    data += bytearray([0, 0, 0, 0])
    mssdk_version = 67698689  # iOS MSSDK v04.09.00
    data += mssdk_version.to_bytes(4, "little")
    data += khronos.to_bytes(4, "big")

    key = bytes([
        GORGON_84_MAGIC[0],
        xg_seed & 0xFF,
        GORGON_84_MAGIC[1],
        (xg_rand >> 8) & 0xFF,
        GORGON_84_MAGIC[2],
        GORGON_84_MAGIC[3],
        (xg_seed >> 8) & 0xFF,
        xg_rand & 0xFF,
    ])

    out = _rc4_xg(data, key)
    for i in range(len(out)):
        a = out[i]
        out[i] = ((a >> 4) | (a << 4)) & 0xFF
        a = out[0]
        if i + 1 < len(out):
            b = out[i + 1]
        else:
            b = a
        out[i] = (reverse_bit(out[i] ^ b) ^ 0xFF) & 0xFF

    result = bytearray()
    result.extend(GORGON_84_MAGIC[4:6])
    result.append(xg_rand & 0xFF)
    result.append(GORGON_84_MAGIC[3])
    result.append((xg_rand >> 8) & 0xFF)
    result.append(GORGON_84_MAGIC[1])
    result.extend(out)
    return result.hex()