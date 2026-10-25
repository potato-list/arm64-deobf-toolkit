# -*- coding: utf-8 -*-
"""test_engine_patch2.py — 整数常量定位+patch
helios 明文 "{ts}-{license}-{aid}" 由 VM 运行时十进制构建,
license=1611921764 (0x?), aid=3019 (0xBCB) 应以 int32 存在于 VM 数据区。
patch 后重新生成, 解密 helios 验证。
"""
import io
import sys
import time
import struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from xperseus import generate, _get_emu
from decode_medusa import decrypt_helios_b64

TEST_URL = ("https://aweme.snssdk.com/aweme/v1/general/search/single/"
            "?keyword=test&offset=0&count=10&device_id=2825063062062503"
            "&iid=2838290851722867&aid=1128&version_code=400100"
            "&version_name=40.1.0&device_type=SM-G780G&device_brand=samsung"
            "&ts=%d&_rticket=%d" % (int(time.time()), int(time.time() * 1000)))
HEADERS = {
    "host": "aweme.snssdk.com",
    "user-agent": ("com.ss.android.ugc.aweme/400101 (Linux; U; Android 13;"
                   " zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014;)"),
    "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
    "sdk-version": "2",
    "aid": "1128",
    "x-ss-dp": "1128",
}

LIC_OLD, LIC_NEW = 1611921764, 1588093228
AID_OLD, AID_NEW = 3019, 1128


def scan_int(uc, value):
    pats = [struct.pack("<I", value), struct.pack(">I", value),
            struct.pack("<Q", value), struct.pack(">Q", value)]
    hits = {p: [] for p in pats}
    for region in uc.mem_regions():
        try:
            data = uc.mem_read(region.begin, region.end - region.begin + 1)
        except Exception:
            continue
        for p in pats:
            start = 0
            while True:
                i = data.find(p, start)
                if i < 0:
                    break
                hits[p].append(region.begin + i)
                start = i + 1
                if len(hits[p]) > 60:
                    break
    return hits


def main():
    print("[*] 初始化引擎...")
    emu = _get_emu(verbose=False)
    uc = emu.uc
    print("[*] 引擎就绪")

    print("[*] 扫描 license int %d (0x%X)..." % (LIC_OLD, LIC_OLD))
    hits = scan_int(uc, LIC_OLD)
    total = 0
    for p, addrs in hits.items():
        if addrs:
            print("    pat %s -> %d 处" % (p.hex(), len(addrs)))
            total += len(addrs)
    if not total:
        print("[-] 未找到 license 整数常量")
        return
    print("[*] patch 全部 %d 处 -> %d (0x%X)" % (total, LIC_NEW, LIC_NEW))
    new_le = struct.pack("<I", LIC_NEW)
    new_be = struct.pack(">I", LIC_NEW)
    new_q = struct.pack("<Q", LIC_NEW)
    n = 0
    for p, addrs in hits.items():
        rep = {"<I": new_le, ">I": new_be, "<Q": new_q}.get(
            {struct.pack("<I", LIC_OLD): "<I", struct.pack(">I", LIC_OLD): ">I",
             struct.pack("<Q", LIC_OLD): "<Q", struct.pack(">Q", LIC_OLD): ">Q"}[p], new_le)
        for a in addrs:
            uc.mem_write(a, rep)
            n += 1
    print("[*] 已写 %d 处" % n)

    print("[*] 再次生成验证...")
    kh = int(time.time())
    sigs = generate(TEST_URL, HEADERS, freeze_ts=kh)
    if not sigs:
        print("[-] 返回空"); return
    rand, plain = decrypt_helios_b64(sigs["x-helios"])
    print("[*] helios 明文: %r" % plain)
    if str(LIC_NEW).encode() in plain:
        print("[+] LICENSE PATCH 生效!")
        if str(AID_NEW).encode() in plain:
            print("[+] aid 也已是 1128 (无需另改)")
        else:
            print("[!] aid 仍为 3019, 继续扫 aid...")
            hits2 = scan_int(uc, AID_OLD)
            c2 = sum(len(v) for v in hits2.values())
            print("    aid int 3019 命中 %d 处 (太泛, 需甄别)" % c2)
    else:
        print("[-] patch 未生效")


if __name__ == "__main__":
    main()

