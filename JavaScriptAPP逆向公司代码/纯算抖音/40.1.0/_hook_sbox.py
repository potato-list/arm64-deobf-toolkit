# -*- coding: utf-8 -*-
"""定位 RAM 中自定义 AES s_box -> 挂读钩子 -> 抓加密现场 (寄存器+栈 dump)。
配合 SM3 msg 扫描拿到当次 hash_rand, 用 hash_rand LE 字节作为缓冲尾标记
离线定位 pre-encryption 缓冲。"""
import base64
import io
import json
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from unicorn import UC_HOOK_MEM_READ
from unicorn.arm64_const import UC_ARM64_REG_PC, UC_ARM64_REG_LR, UC_ARM64_REG_SP
from xperseus import generate, _get_emu
from _scan_key_msg2 import URL, HEADERS, periodic  # 复用常量

SBOX0 = bytes.fromhex("fa7d086b9c59b34b045f39d0384a9199")

XIDS = list(range(29))


def find_ram(uc, pat, min_addr=0x1000000, limit=50):
    out = []
    for region in uc.mem_regions():
        rb, re_, perms = region[0], region[1], region[2]
        if not (perms & 2) or rb < min_addr:
            continue
        try:
            data = bytes(uc.mem_read(rb, re_ - rb + 1))
        except Exception:
            continue
        start = 0
        while True:
            i = data.find(pat, start)
            if i < 0:
                break
            out.append(rb + i)
            start = i + 1
            if len(out) >= limit:
                return out
    return out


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
        for i in range(0, n - 128):
            k0 = data[i:i + 4]
            if k0.count(0) == 4:
                continue
            if data[i + 36:i + 64] == data[i:i + 28]:
                msg = data[i:i + 68]
                if periodic(msg[:32]) or periodic(msg[36:68]):
                    continue
                hits.append((rb + i, msg))
                if len(hits) >= 10:
                    return hits
    return hits


def main():
    emu = _get_emu(verbose=False)
    uc = emu.uc
    print("[*] 第一轮生成 + 扫描 (s_box / SM3 msg)...")
    generate(URL, HEADERS, freeze_ts=1788485500)
    sbox_addrs = find_ram(uc, SBOX0)
    print("[*] s_box RAM: %s" % [hex(a) for a in sbox_addrs[:10]])
    msgs = scan_sm3_msg(uc)
    for a, m in msgs[:5]:
        print("[*] SM3 msg @%x hash_rand_LE=%s" % (a, m[32:36].hex()))

    captures = []
    cap = [0]

    def hook_read(uc_, access, address, size, value, ud):
        cap[0] += 1
        if cap[0] > 300:
            return
        pc = uc_.reg_read(UC_ARM64_REG_PC)
        lr = uc_.reg_read(UC_ARM64_REG_LR)
        sp = uc_.reg_read(UC_ARM64_REG_SP)
        regs = {}
        for i in XIDS:
            try:
                regs["x%d" % i] = uc_.reg_read(i and 0 or 0)  # placeholder
            except Exception:
                pass
        # 重新逐个读寄存器 (unicorn arm64 常量需显式)
        from unicorn.arm64_const import (UC_ARM64_REG_X0, UC_ARM64_REG_X1,
                                         UC_ARM64_REG_X2, UC_ARM64_REG_X3,
                                         UC_ARM64_REG_X4, UC_ARM64_REG_X5,
                                         UC_ARM64_REG_X6, UC_ARM64_REG_X7,
                                         UC_ARM64_REG_X8, UC_ARM64_REG_X9,
                                         UC_ARM64_REG_X10, UC_ARM64_REG_X11,
                                         UC_ARM64_REG_X12, UC_ARM64_REG_X13,
                                         UC_ARM64_REG_X14, UC_ARM64_REG_X15,
                                         UC_ARM64_REG_X16, UC_ARM64_REG_X17,
                                         UC_ARM64_REG_X18, UC_ARM64_REG_X19,
                                         UC_ARM64_REG_X20, UC_ARM64_REG_X21,
                                         UC_ARM64_REG_X22, UC_ARM64_REG_X23,
                                         UC_ARM64_REG_X24, UC_ARM64_REG_X25,
                                         UC_ARM64_REG_X26, UC_ARM64_REG_X27,
                                         UC_ARM64_REG_X28)
        const_list = [UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2,
                      UC_ARM64_REG_X3, UC_ARM64_REG_X4, UC_ARM64_REG_X5,
                      UC_ARM64_REG_X6, UC_ARM64_REG_X7, UC_ARM64_REG_X8,
                      UC_ARM64_REG_X9, UC_ARM64_REG_X10, UC_ARM64_REG_X11,
                      UC_ARM64_REG_X12, UC_ARM64_REG_X13, UC_ARM64_REG_X14,
                      UC_ARM64_REG_X15, UC_ARM64_REG_X16, UC_ARM64_REG_X17,
                      UC_ARM64_REG_X18, UC_ARM64_REG_X19, UC_ARM64_REG_X20,
                      UC_ARM64_REG_X21, UC_ARM64_REG_X22, UC_ARM64_REG_X23,
                      UC_ARM64_REG_X24, UC_ARM64_REG_X25, UC_ARM64_REG_X26,
                      UC_ARM64_REG_X27, UC_ARM64_REG_X28]
        vals = {}
        for i, c in enumerate(const_list):
            try:
                vals["x%d" % i] = uc_.reg_read(c)
            except Exception:
                pass
        dumps = []
        # 栈窗口
        try:
            dumps.append(("sp", sp, bytes(uc_.mem_read(sp, 0x800))))
        except Exception:
            pass
        for name, v in vals.items():
            if 0x1000000 < v < 0x7F0000000000:
                try:
                    dumps.append((name, v, bytes(uc_.mem_read(v, 0x200))))
                except Exception:
                    pass
        captures.append({"n": cap[0], "pc": hex(pc), "lr": hex(lr),
                         "sbox": hex(address), "regs": {k: hex(v) for k, v in vals.items()},
                         "dumps": [(n_, hex(v_), b.hex()) for n_, v_, b in dumps]})

    for a in sbox_addrs[:6]:
        uc.hook_add(UC_HOOK_MEM_READ, hook_read, begin=a, end=a + 1023)

    print("[*] 第二轮生成 (s_box 读钩子)...")
    sigs2 = generate(URL, HEADERS, freeze_ts=1788485500)
    blob = base64.b64decode(sigs2["x-medusa"])
    print("[*] run2 hdr: %s  触发 %d 次" % (blob[:24].hex(), cap[0]))
    with open("_sbox_caps.json", "w") as f:
        json.dump(captures, f, indent=1)
    with open("_engine_sigs.json", "w", encoding="utf-8") as f:
        json.dump(sigs2, f, ensure_ascii=False, indent=1)
    # run2 的 hash_rand
    msgs2 = scan_sm3_msg(uc)
    for a, m in msgs2[:5]:
        print("[*] run2 SM3 msg @%x hash_rand_LE=%s" % (a, m[32:36].hex()))


if __name__ == "__main__":
    main()

