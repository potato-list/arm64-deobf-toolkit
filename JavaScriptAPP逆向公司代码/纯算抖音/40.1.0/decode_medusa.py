# -*- encoding: utf-8 -*-
"""decode_medusa.py — 解密 x-medusa (AES_V3 + xmxor 均可逆)

管线 (gen_medusa 的逆过程):
  b64 -> [version_or(20) XOR khronos][hash_rand_hi(2)][0x0100(2)] + AES_V3 body
  AES_V3.encrypt 输出 = key[-1:] + mix_columns(data, key), 其中
    key = CBC_E(sum_data(data)), 且 mix_columns 恰好覆写 sum_data 读取的位
    => sum_data(mixed) == key, data_orig = mix_columns(mixed, CBC_D(key))
  body = fix(1) + xm_rand(4) + check_bit(4) + rev(seed8 + xmxor(protobuf)) ^ seed + hash_lo(2)
  最后逆 xmxor 得 protobuf, 用 dy_proto.Medusa 解析。
"""
import base64
import random
import sys

from extra import AES_V3, get_key_hash, rl8

AES_KEY = b'\xf1Y3vvn\xa9\x8d4\xf3\x1b\x05z\x9d[\xe4'
AES_IV = b'\x1f\xe1\t\xa4\x12R\x83\xf4\x18\xde\x9e\x05\x1a\x96\x9e\x12'
SIGN_KEY = (b'\x8e\xbd\xfa8\x06\xec\xc5\xce\xe7\x94#\xe6\x02\x9e\xd8%'
            b'@\xbc"\x18\xbb~\xae\xf7\x1c\xb6\x91\xf7\xaa\x8a\xa2\xf5')


def xmxor_two_inv(enc_data, key):
    """逆 xmxor_two (逐字节, 无歧义: 第9位由减法范围唯一确定)"""
    n = len(enc_data)
    out = bytearray(n)
    for i in range(n):
        index = (i * 4) & 28
        d0 = key[index]
        d1 = key[index + 1]
        e = (~enc_data[-i - 1]) & 0xff
        t = (e ^ d0)                    # = (rl8(u,3) + d1) & 0xff
        t = (t - d1) & 0xff             # = rl8(u, 3)
        # 逆旋转 3 位
        u = ((t >> 3) | (t << 5)) & 0xff
        d2_1_lo = (255 - u) & 0xff      # = d2_1 & 0xff
        # d2_1 = (rl8(x,4)+d0) ^ d1, 高位两位候选
        for cand in (d2_1_lo, d2_1_lo | 0x100):
            v = (cand ^ d1) - d0
            if 0 <= v <= 255:
                out[i] = ((v >> 4) | (v << 4)) & 0xff   # ror8(v, 4) = rl8 4
                break
        else:
            raise ValueError("xmxor_two_inv 无解 @%d" % i)
    return out


def xmxor_inv(data, key):
    """逆 xmxor (顺序: E -> D -> C -> B -> A)"""
    data = bytearray(data)
    n = len(data)
    # E: data[0] = ((data[0]^data[1]) + sum(data[1:])) & 0xff
    s = sum(data[1:])
    data[0] = ((data[0] - s) & 0xff) ^ data[1]
    # D: data[-1] ^= data[-2]
    data[-1] ^= data[-2]
    # C: 逆序恢复 data[3..n-2]
    for i in range(n - 5, -1, -1):
        temp = rl8(data[i + 2], 3) ^ data[i + 1] ^ (i + 3)
        data[i + 3] = (data[i + 3] + temp + 1) & 0xff
    # B: last_flag/data0 均基于 A 后状态
    last_flag = data[-1] ^ data[-2]
    b0p, b1p, b2p = data[0], data[1], data[2]
    data0_A = (b0p + last_flag + 1) & 0xff
    data[1] = (b1p - (b0p ^ data[-1] ^ 254)) & 0xff
    data[2] = (b2p - ((last_flag - data0_A) ^ rl8(b1p, 3) ^ 2)) & 0xff
    data[0] = data0_A
    return xmxor_two_inv(data, key)


def decode_medusa(b64_str: str):
    blob = base64.b64decode(b64_str)
    hdr, body = blob[:24], blob[24:]
    khronos = int.from_bytes(hdr[0:4], "little") ^ 3
    hash_rand_hi = hdr[20:22]
    mixed = bytearray(body[1:])
    aes = AES_V3(AES_KEY, khronos)
    keymat = bytearray(aes.sum_data(mixed))
    keymat[31] = body[0]   # body[0] = 加密 key 材料最后一字节, sum_data 无法恢复它
    plain = aes.decrypt(bytes(keymat), AES_IV, bytes(mixed))
    plain = bytearray(plain)
    assert plain[0] in (0x35, 0xD5), \
        "fix 字节异常: %02x (khronos=%d)" % (plain[0], khronos)  # 0xD5=0x35|0xC0 新格式标志
    xm_rand = int.from_bytes(plain[1:5], "little")
    check_bit = int.from_bytes(plain[5:9], "little")
    hash_rand = int.from_bytes(hash_rand_hi + plain[-2:], "little")
    inner = bytearray(plain[9:-2])           # = rev(seed8 + xmxor) ^ seed
    key, seed = get_key_hash(SIGN_KEY, hash_rand)
    for i in range(len(inner)):
        inner[i] ^= seed[~i & 3]
    xmxor_data = bytes(inner[::-1][8:])      # 先异或后反转, 去掉前 8 字节 xg_seed
    proto = xmxor_inv(xmxor_data, bytes(key))
    return khronos, hash_rand, xm_rand, check_bit, proto


def reencrypt_medusa(b64_str: str, xm_rand: int = None) -> str:
    """动态重生成 x-medusa: 解出 AES_V3 明文层, 重随机化 xm_rand 后重新加密。

    明文层 = fix + xm_rand + check_bit + 内层设备信任数据 + hash_hi, 其中
    内层 xmxor 层的密钥由逐设备 VM signKey 派生 (暴力验证无法解密), 因此
    hash_rand/内层/check_bit 原样保留 —— 服务端解出的明文与抓包静态值
    完全一致 (等价于被认可的静态内容), 仅信封密文每次运行全新。
    实测: decrypt(reencrypt(x)) == decrypt(x), 仅 [1:5] xm_rand 不同。"""
    blob = base64.b64decode(b64_str)
    hdr, body = blob[:24], blob[24:]
    khronos = int.from_bytes(hdr[0:4], "little") ^ 3
    mixed = bytes(body[1:])
    aes = AES_V3(AES_KEY, khronos)
    keymat = bytearray(aes.sum_data(bytearray(mixed)))
    keymat[31] = body[0]
    plain = bytearray(aes.decrypt(bytes(keymat), AES_IV, mixed))
    assert plain[0] in (0x35, 0xD5), \
        "fix 字节异常: %02x (khronos=%d)" % (plain[0], khronos)
    if xm_rand is None:
        xm_rand = random.randint(0, 0xFFFFFFFF)
    plain[1:5] = xm_rand.to_bytes(4, "little")
    # encrypt(plain, iv) 返回 key[-1:] + mixed (即 body 全部)
    out = aes.encrypt(bytes(plain), AES_IV)
    return base64.b64encode(hdr + out).decode()


def parse_proto(proto: bytes):
    from dy_proto import Medusa
    m = Medusa()
    try:
        m.parse(proto)
    except AttributeError:
        m = Medusa.FromString(proto)
    return m


# ---------------------------------------------------------------------
# x-helios 解密 (Feistel 逆变换): rand(4) + N*16 密文块
# 明文 = b"{khronos}-{license_id}-{aid}" + pkcs7 pad
# ---------------------------------------------------------------------
import hashlib
from xhEncrypt import HexTable, bytes2matrix, ror


def _helios_hash_table(rand_bytes):
    from xhEncrypt import ror as _ror
    data = rand_bytes + b"1128"
    key_sum = hashlib.md5(data).digest()
    keys = bytearray(32)
    for i in range(16):
        v1 = key_sum[i]
        keys[2 * i] = HexTable[v1 >> 4]
        keys[2 * i + 1] = HexTable[v1 & 15]
    hash_table = [int.from_bytes(keys[:8], "little")]
    keys = bytes2matrix(keys)
    buffer_b0 = keys[0]
    buffer_b8 = keys[1]
    keys.pop(0)
    keys.pop(0)
    for i in range(0x22):
        x9 = buffer_b0
        x8 = buffer_b8
        x8 = _ror(x8, 8)
        x8 = x8 + x9
        x8 = (x8 ^ i) & 0xFFFFFFFFFFFFFFFF
        keys.append(x8)
        x8 = x8 ^ _ror(x9, 61)
        x8 &= 0xFFFFFFFFFFFFFFFF
        hash_table.append(x8)
        buffer_b0 = x8
        buffer_b8 = keys[0]
        keys.pop(0)
    return hash_table


def decrypt_helios_b64(b64_str: str):
    blob = base64.b64decode(b64_str)
    rand, ct = blob[:4], blob[4:]
    ht = _helios_hash_table(rand)
    out = bytearray()
    for bi in range(len(ct) // 16):
        data0 = int.from_bytes(ct[bi * 16:bi * 16 + 8], "little")
        data1 = int.from_bytes(ct[bi * 16 + 8:bi * 16 + 16], "little")
        for i in range(0x21, -1, -1):
            new_d1, new_d0 = data1, data0
            x = new_d1 ^ new_d0
            old_d0 = ((x >> 3) | (x << 61)) & 0xFFFFFFFFFFFFFFFF
            t = (new_d1 ^ ht[i]) & 0xFFFFFFFFFFFFFFFF
            old_d1_rot = (t - old_d0) & 0xFFFFFFFFFFFFFFFF
            old_d1 = ((old_d1_rot << 8) & 0xFFFFFFFFFFFFFFFF) | (old_d1_rot >> 56)
            data0, data1 = old_d0, old_d1
        out += data0.to_bytes(8, "little") + data1.to_bytes(8, "little")
    return rand, bytes(out)


def show(tag, b64_str):
    khronos, hash_rand, xm_rand, check_bit, proto = decode_medusa(b64_str)
    m = parse_proto(proto)
    print("=" * 70)
    print("[%s] khronos=%d hash_rand=%08x xm_rand=%08x check_bit=%08x"
          % (tag, khronos, hash_rand, xm_rand, check_bit))
    print("  magic        :", bytes(m.magic).hex())
    print("  version      :", m.version)
    print("  ms_app_id    :", m.ms_app_id)
    print("  device_id    :", m.device_id)
    print("  license_id   :", m.license_id)
    print("  app_version  :", m.app_version)
    print("  sdk_version  :", m.sdk_version_str, m.sdk_version)
    print("  time/time2   :", m.time, m.time2)
    print("  sec_device_token (f16):", m.sec_device_token)
    print("  request      :", m.request)
    print("  psk_version  :", m.psk_version, " call_type:", m.call_type)
    print("  unknown24    :", str(m.unknown24)[:120])
    env = m.env
    if env:
        print("  env.version  :", env.version, " pid:", env.pid,
              " launch_time:", env.launch_time)
        d = env.device
        if d:
            print("  [device] sec_device_token (f5):", d.sec_device_token)
            print("  [device] device_id:", d.device_id, " aid:", d.aid)
            print("  [device] brand:", d.brand, " hw:", d.hw_version,
                  " board:", d.board, " product:", d.product_name)
            print("  [device] os_version:", d.os_version, " app_ver:", d.app_version)
            print("  [device] battery:", d.battery, d.battery2, d.battery_health,
                  " network:", d.network, " tz:", d.tz, " lan:", d.lan)
            print("  [device] cpu:", d.cpu, " resolution:", d.resolution)
            print("  [device] memory:", d.memory, d.memory2, " sdcard:", d.sdcard,
                  d.sdcard_used, " data:", d.data, d.data_used)
            print("  [device] brightness:", d.brightness, " volume:", d.volume,
                  " usb:", d.usb)
            print("  [device] ts:", d.ts, d.ts2, d.ts3, d.ts4)
        if env.report:
            print("  [report] time:", env.report.time, " state:", env.report.state,
                  " code:", env.report.code, " times:", env.report.times)
    return m


if __name__ == "__main__":
    import os
    if len(sys.argv) > 1 and sys.argv[1] == "rt":
        # 往返校验: 解码本地 gen_medusa 生成的样本
        with open(os.path.join(os.path.dirname(__file__), "_test_medusa.txt")) as f:
            show("ROUNDTRIP", f.read().strip())
        sys.exit(0)
    # 样本1: REPLAY 抓包静态 medusa (设备 2825063062062503)
    REPLAY_MEDUSA = ("fx+aahOFsUA6hDX7+dWYALopPpSKsAANbfVVCvoPQVLFAJtQNTUghiJ5AVIFGEz/"
                     "wK3Mliq9qFG3Beezuy0QzEg+XjcrQTVG7aFMV9HFpEGFp/UiCsb6OXxqi3eQeYS1Ba"
                     "FVin8FP8R5Qhe7DFZJh0Nv3peTOr11oWbOb60DYJeaHq4p5no08HR5TGM+npVWk5GE"
                     "+2/J5bDM2tTQVgpZw52UFJ0ZTm/L2J3rywAS8GVAaljyWP0L2ErV3ffcXEQcKC9zy5"
                     "USPX9ayxPZ0Zsmj7SsxAIPHJpSWj/CNzjGMVzXUtGukgiuD+aGYp2paqkZBc4v5+On"
                     "sRtSofh2+AcYbV+mCM1di6dEcov///+L////AHQ=")
    # 样本2: ref_output.json 真机 medusa (设备 3839455012295091)
    import json
    with open(os.path.join(os.path.dirname(__file__), "main_entry", "ref_output.json"),
              encoding="utf-8") as f:
        ref = json.load(f)
    show("REPLAY", REPLAY_MEDUSA)
    show("REF", ref["output"]["X-Medusa"])
