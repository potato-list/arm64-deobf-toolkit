# -*- coding: utf-8 -*-
"""hook SM3: 第一轮生成 medusa -> 定位 RAM 中自定义 IV 地址 ->
挂 UC_HOOK_MEM_READ -> 第二轮生成抓 PC/LR/寄存器/指针周边 dump ->
从 dump 中找 32B 重复块消息 (key32+rand4+key32 = get_key_hash 输入)。"""
import base64
import io
import json
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from unicorn import UC_HOOK_MEM_READ
from unicorn.arm64_const import UC_ARM64_REG_PC, UC_ARM64_REG_LR
from unicorn.arm64_const import (
    UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3,
    UC_ARM64_REG_X4, UC_ARM64_REG_X5, UC_ARM64_REG_X6, UC_ARM64_REG_X7,
    UC_ARM64_REG_X8, UC_ARM64_REG_X9, UC_ARM64_REG_X10, UC_ARM64_REG_X11,
    UC_ARM64_REG_X12, UC_ARM64_REG_X13, UC_ARM64_REG_X14, UC_ARM64_REG_X15,
    UC_ARM64_REG_X16, UC_ARM64_REG_X17, UC_ARM64_REG_X18, UC_ARM64_REG_X19,
    UC_ARM64_REG_X20, UC_ARM64_REG_X21, UC_ARM64_REG_X22, UC_ARM64_REG_X23,
    UC_ARM64_REG_X24, UC_ARM64_REG_X25, UC_ARM64_REG_X26, UC_ARM64_REG_X27,
    UC_ARM64_REG_X28, UC_ARM64_REG_SP,
)
from xperseus import generate, _get_emu

CUST_IV = bytes.fromhex("fbf2e079")
URL = ("https://aweme.snssdk.com/aweme/v1/general/search/single/"
       "?keyword=test&offset=0&count=10&device_id=2825063062062503"
       "&iid=2838290851722867&aid=1128&version_code=400100"
       "&version_name=40.1.0&device_type=SM-G780G&device_brand=samsung"
       "&ts=1788485500&_rticket=1788485500748")
HEADERS = {
    "host": "aweme.snssdk.com",
    "user-agent": ("com.ss.android.ugc.aweme/400101 (Linux; U; Android 13;"
                   " zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014;)"),
    "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
    "sdk-version": "2",
    "aid": "1128",
    "x-ss-dp": "1128",
}
XREGS = [UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3,
         UC_ARM64_REG_X4, UC_ARM64_REG_X5, UC_ARM64_REG_X6, UC_ARM64_REG_X7,
         UC_ARM64_REG_X8, UC_ARM64_REG_X9, UC_ARM64_REG_X10, UC_ARM64_REG_X11,
         UC_ARM64_REG_X12, UC_ARM64_REG_X13, UC_ARM64_REG_X14, UC_ARM64_REG_X15,
         UC_ARM64_REG_X16, UC_ARM64_REG_X17, UC_ARM64_REG_X18, UC_ARM64_REG_X19,
         UC_ARM64_REG_X20, UC_ARM64_REG_X21, UC_ARM64_REG_X22, UC_ARM64_REG_X23,
         UC_ARM64_REG_X24, UC_ARM64_REG_X25, UC_ARM64_REG_X26, UC_ARM64_REG_X27,
         UC_ARM64_REG_X28, UC_ARM64_REG_SP]

captures = []
cap_count = [0]


def find_iv_addrs(uc):
    addrs = []
    for region in uc.mem_regions():
        rb, re_, perms = region[0], region[1], region[2]
        if not (perms & 2):
            continue
        try:
            data = bytes(uc.mem_read(rb, re_ - rb + 1))
        except Exception:
            continue
        start = 0
        while True:
            i = data.find(CUST_IV, start)
            if i < 0:
                break
            addrs.append(rb + i)
            start = i + 1
    return addrs


def main():
    emu = _get_emu(verbose=False)
    uc = emu.uc
    print("[*] 第一轮生成 (暖机 + 定位 IV)...")
    sigs1 = generate(URL, HEADERS, freeze_ts=1788485500)
    iv_addrs = find_iv_addrs(uc)
    print("[*] IV RAM 地址:", [hex(a) for a in iv_addrs])
    if not iv_addrs:
        print("[-] 未找到 IV")
        return

    def hook_read(uc_, access, address, size, value, ud):
        cap_count[0] += 1
        if cap_count[0] > 400:
            return
        pc = uc_.reg_read(UC_ARM64_REG_PC)
        lr = uc_.reg_read(UC_ARM64_REG_LR)
        regs = {}
        for i, r in enumerate(XREGS):
            try:
                regs["x%d" % (0 if r == UC_ARM64_REG_SP and False else i)] = \
                    uc_.reg_read(r)
            except Exception:
                pass
        # 指针周边 dump: 每个指向可读内存的寄存器 dump 256B
        dumps = []
        for name, v in list(regs.items())[:30]:
            if 0x1000 < v < 0x7FFFFFFFF:
                try:
                    buf = bytes(uc_.mem_read(v & ~0xF, 256))
                    dumps.append((name, v, buf))
                except Exception:
                    pass
        captures.append({
            "n": cap_count[0], "iv": hex(address), "pc": hex(pc), "lr": hex(lr),
            "regs": {k: hex(v) for k, v in regs.items()},
            "dumps": [(n_, hex(v_), b.hex()) for n_, v_, b in dumps],
        })

    for a in iv_addrs:
        uc.hook_add(UC_HOOK_MEM_READ, hook_read, begin=a, end=a)

    print("[*] 第二轮生成 (带 IV 读钩子)...")
    sigs2 = generate(URL, HEADERS, freeze_ts=1788485500)
    print("[*] IV 读触发 %d 次, 捕获 %d 组" % (cap_count[0], len(captures)))
    with open("_sm3_hooks.json", "w") as f:
        json.dump(captures, f, indent=1)

    # 分析: 找 32B 重复块
    print("[*] 分析 dump 找 key32+rand4+key32...")
    found = 0
    for cap in captures:
        for name, vaddr, hexbuf in cap["dumps"]:
            buf = bytes.fromhex(hexbuf)
            for i in range(0, len(buf) - 68):
                k1 = buf[i:i + 32]
                if k1 == buf[i + 36:i + 68] and k1.count(0) < 28:
                    print("  [%s] pc=%s dump@%s+%d key=%s rand=%s"
                          % (cap["iv"], cap["pc"], name, i,
                             k1.hex(), buf[i + 32:i + 36].hex()))
                    found += 1
    print("[*] 32B 重复消息 %d 处" % found)
    # 保存 medusa 供比对
    with open("_engine_sigs2.json", "w", encoding="utf-8") as f:
        json.dump(sigs2, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

