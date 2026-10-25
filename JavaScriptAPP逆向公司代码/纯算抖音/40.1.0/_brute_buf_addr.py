# -*- coding: utf-8 -*-
"""同进程内:
1) 生成引擎 medusa
2) 正确对齐扫 SM3 msg -> hash_rand (真 key = ac1a...)
3) 在 SM3 msg/IV 地址周边暴力 RAM 地址: sum_data(RAM@addr) -> key -> 解密密文
   plain[0] 合法 (0x35|0x95|0xD5 族) 即命中 medusa 加密缓冲
4) 验证内层管线: seed-xor undo -> reverse -> drop8 -> xmxor_inv -> 探针
"""
import base64
import io
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from unicorn.arm64_const import (
    UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3,
    UC_ARM64_REG_X4, UC_ARM64_REG_X5, UC_ARM64_REG_X6, UC_ARM64_REG_X7,
    UC_ARM64_REG_X8, UC_ARM64_REG_X9, UC_ARM64_REG_X10, UC_ARM64_REG_X11,
    UC_ARM64_REG_X12, UC_ARM64_REG_X13, UC_ARM64_REG_X14, UC_ARM64_REG_X15,
    UC_ARM64_REG_X16, UC_ARM64_REG_X17, UC_ARM64_REG_X18, UC_ARM64_REG_X19,
    UC_ARM64_REG_X20, UC_ARM64_REG_X21, UC_ARM64_REG_X22, UC_ARM64_REG_X23,
    UC_ARM64_REG_X24, UC_ARM64_REG_X25, UC_ARM64_REG_X26, UC_ARM64_REG_X27,
    UC_ARM64_REG_X28)
from xperseus import generate, _get_emu
from decode_medusa import AES_KEY, AES_IV, xmxor_inv
from extra import AES_V3, get_key_hash

from _scan_key_msg2 import URL, HEADERS

VM_KEY = bytes.fromhex("ac1adaae95a7af94a5114ab3b3a97dd80050aa0a39314c40528caec95256c28c")
KEY01 = VM_KEY[:4]


def scan_sm3_msg(uc):
    hits = []
    for region in uc.mem_regions():
        rb, re_, perms = region[0], region[1], region[2]
        if not (perms & 2) or rb < 0x1000000:
            continue
        try:
            data = bytes(uc.mem_read(rb, re_ - rb + 1))
        except Exception:
            continue
        n = len(data)
        start = 0
        while True:
            i = data.find(KEY01, start)
            if i < 0:
                break
            start = i + 1
            # 对齐检查: 第二 key 副本开头也是 ac1adaae
            if i + 40 <= n and data[i + 36:i + 40] == KEY01:
                msg = data[i:i + 68]
                hits.append((rb + i, msg))
    return hits


def main():
    emu = _get_emu(verbose=False)
    uc = emu.uc
    print("[*] 生成 medusa...")
    t0 = time.time()
    sigs = generate(URL, HEADERS, freeze_ts=1788485500)
    print("[*] 生成耗时 %.1fs" % (time.time() - t0))
    med = sigs["x-medusa"]
    blob = base64.b64decode(med)
    hdr, body = blob[:24], blob[24:]
    print("[*] hdr: %s  blob=%d" % (hdr.hex(), len(blob)))
    with open("_engine_sigs.json", "w", encoding="utf-8") as f:
        json.dump(sigs, f, ensure_ascii=False, indent=1)

    msgs = scan_sm3_msg(uc)
    print("[*] SM3 msg %d 处" % len(msgs))
    rands = set()
    for a, m in msgs:
        rands.add(int.from_bytes(m[32:36], "little"))
        print("    @%x hash_rand=%08x" % (a, int.from_bytes(m[32:36], "little")))
    if not rands:
        print("[-] 无 SM3 msg")
        return

    khronos = int.from_bytes(hdr[0:4], "little") ^ 3
    aes0 = AES_V3(AES_KEY, khronos)
    cipher_mixed = bytearray(body[1:])
    body0 = body[0]

    # 密文首块解密验证函数 (快)
    from extra import split_blocks, xor_bytes, bytes2matrix, matrix2bytes
    def try_key(keymat):
        # 重建 key = CBC_E(keymat)
        key = b""
        prev = AES_IV
        km = bytes(keymat)
        for off in (0, 16):
            x = bytes(a ^ b for a, b in zip(km[off:off + 16], prev))
            blk = aes0.encrypt_block(x)
            key += blk
            prev = blk
        # 解密首块: plain0 = inv_block(cipher[0:16] XOR iv)?? 看 decrypt 实现
        # 直接走完整解密 (简单起见)
        plain = aes0.decrypt(bytes(keymat), AES_IV, bytes(cipher_mixed))
        return plain[0], plain

    anchors = [a for a, _ in msgs]
    zones = []
    for a in anchors:
        zones.append((a - 0x200000, a + 0x200000))
    print("[*] 暴力缓冲区地址 (锚点±2MB)...")
    hit = None
    tried = 0
    t0 = time.time()
    for region in uc.mem_regions():
        rb, re_, perms = region[0], region[1], region[2]
        if not (perms & 2) or rb < 0x1000000:
            continue
        if not any(rb <= z1 and z0 <= re_ for z0, z1 in zones):
            continue
        try:
            data = bytes(uc.mem_read(rb, re_ - rb + 1))
        except Exception:
            continue
        for a in range(rb, min(rb + len(data), re_) - 247, 4):
            tried += 1
            keymat = bytearray(aes0.sum_data(data[a - rb:a - rb + 248]))
            keymat[31] = body0
            try:
                p0, plain = try_key(keymat)
            except Exception:
                continue
            if p0 in (0x35, 0x95, 0xD5, 0xB5):
                print("[+] 命中 @%x plain[0]=%02x (%.1fs, tried=%d)"
                      % (a, p0, time.time() - t0, tried))
                hit = (a, keymat, plain)
                break
        if hit:
            break
    if not hit:
        print("[-] 未命中 (tried=%d, %.1fs)" % (tried, time.time() - t0))
        return
    a, keymat, plain = hit
    with open("_eng_plain2.bin", "wb") as f:
        f.write(bytes(plain))
    print("[*] plain len=%d fix=%02x" % (len(plain), plain[0]))
    print("[*] plain head: %s" % plain[:32].hex())
    print("[*] plain tail: %s" % plain[-32:].hex())

    # 内层管线验证 (对每个候选 hash_rand)
    inner = bytes(plain[9:-2])
    for hr in rands:
        key, seed = get_key_hash(VM_KEY, hr)
        data = bytearray(inner)
        for i in range(len(data)):
            data[i] ^= seed[~i & 3]
        data = data[::-1][8:]
        try:
            proto = xmxor_inv(bytes(data), bytes(key))
        except ValueError as e:
            print("[-] xmxor_inv 失败 hr=%08x: %s" % (hr, e))
            continue
        ok = (b"3839455012295091" in proto or b"1611921764" in proto
              or proto[:4] == bytes.fromhex("0a12f7e8"))
        print("[*] hr=%08x proto head=%s 命中=%s" % (hr, proto[:16].hex(), ok))
        if ok:
            with open("_dbg_eng_proto2.bin", "wb") as f:
                f.write(proto)
            print("[+] 引擎 proto 已存 _dbg_eng_proto2.bin")


if __name__ == "__main__":
    main()
