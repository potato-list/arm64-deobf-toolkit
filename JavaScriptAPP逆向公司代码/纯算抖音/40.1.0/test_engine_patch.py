# -*- coding: utf-8 -*-
"""test_engine_patch.py — 引擎内存 patch 实验
目标: 引擎 so 内置 license=1611921764/aid=3019, 与真机(1588093228/1128)不符。
在模拟器内存中定位并 patch, 再生成签名验证 helios 明文是否变化。
"""
import io
import sys
import time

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


def scan(uc, patterns):
    hits = {p: [] for p in patterns}
    for region in uc.mem_regions():
        try:
            data = uc.mem_read(region.begin, region.end - region.begin + 1)
        except Exception:
            continue
        for p in patterns:
            start = 0
            while True:
                i = data.find(p, start)
                if i < 0:
                    break
                hits[p].append(region.begin + i)
                start = i + 1
                if len(hits[p]) > 40:
                    break
    return hits


def main():
    print("[*] 初始化引擎 (20-40s)...")
    emu = _get_emu(verbose=True)
    uc = emu.uc

    print("[*] 基线调用...")
    kh = int(time.time())
    sigs = generate(TEST_URL, HEADERS, freeze_ts=kh)
    if not sigs:
        print("[-] 引擎返回空"); return
    rand, plain = decrypt_helios_b64(sigs["x-helios"])
    print("[*] 基线 helios 明文: %r (rand=%s)" % (plain, rand.hex()))

    pats = [b"1611921764", b"1588093228"]
    print("[*] 扫描内存...")
    hits = scan(uc, pats)
    for p, addrs in hits.items():
        print("    %s -> %d 处: %s" % (p.decode(), len(addrs),
                                      [hex(a) for a in addrs[:16]]))

    lic_hits = hits[b"1611921764"]
    if not lic_hits:
        print("[-] 未找到 license 字符串, 可能是运行时十进制构建"); return
    print("[*] patch %d 处 license -> 1588093228" % len(lic_hits))
    for a in lic_hits:
        uc.mem_write(a, b"1588093228")

    print("[*] 再次调用验证...")
    kh = int(time.time())
    sigs2 = generate(TEST_URL, HEADERS, freeze_ts=kh)
    if not sigs2:
        print("[-] 二次调用返回空"); return
    rand2, plain2 = decrypt_helios_b64(sigs2["x-helios"])
    print("[*] patch 后 helios 明文: %r (rand=%s)" % (plain2, rand2.hex()))
    if b"1588093228" in plain2:
        print("[+] PATCH 生效! license 已切换")
    else:
        print("[-] patch 未生效 (运行时重建字符串)")


if __name__ == "__main__":
    main()

