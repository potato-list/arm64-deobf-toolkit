# -*- coding: utf-8 -*-
"""扫描引擎内存: 找 get_key_hash 的 SM3 输入缓冲 (key32 + rand4 + key32,
结构特征: 两个 32 字节块相同, 中隔 4 字节 rand) -> 提取 VM 真实 sign key + hash_rand。
利用引擎 medusa hdr[20:22]=b0df 定位 rand 位置做加速, 同时做无假设全扫描。"""
import io
import json
import os
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from xperseus import _get_emu

def main():
    print("[*] 引擎初始化 (复用单例, 首次约 20-40s)...")
    emu = _get_emu(verbose=False)
    uc = emu.uc

    # 若本进程还没生成过 medusa, 先生成一次 (hash_rand 缓冲才会存在)
    if not os.path.isfile("_engine_sigs.json"):
        print("[-] 先跑 _memscan_medusa.py 生成 _engine_sigs.json")
        return

    print("[*] 全内存扫描 32B 重复块结构 (key+rand4+key)...")
    found = []
    for region in uc.mem_regions():
        try:
            data = bytes(uc.mem_read(region.begin, region.end - region.begin + 1))
        except Exception:
            continue
        n = len(data)
        if n < 68:
            continue
        base = region.begin
        # 快速路径: 找 rand 高位字节对 b0df (engine hdr[20:22])
        start = 0
        while True:
            i = data.find(b"\xb0\xdf", start)
            if i < 0:
                break
            start = i + 1
            # rand 可能位于缓冲 offset 32 (LE int 低字节在前 -> b0 是低字节? hi 字节序未知, 都试)
            for r_off in (i - 32, i - 30, i - 34, i - 36):
                if r_off < 0 or r_off + 68 > n:
                    continue
                k1 = data[r_off:r_off + 32]
                k2 = data[r_off + 36:r_off + 68]
                if k1 == k2 and k1.count(0) < 32:
                    found.append((base + r_off, k1, data[r_off + 32:r_off + 36]))
        # 每 region 限量
        if len(found) > 40:
            break
    print("[*] 结构命中 %d 处" % len(found))
    seen = set()
    for addr, key, rand in found:
        kk = key.hex()
        if kk in seen:
            continue
        seen.add(kk)
        print("  @%x key=%s rand=%s (LE=%08x BE=%08x)"
              % (addr, kk, rand.hex(),
                 struct.unpack("<I", rand)[0], struct.unpack(">I", rand)[0]))
    with open("_sm3buf.json", "w") as f:
        json.dump([(hex(a), k.hex(), r.hex()) for a, k, r in found[:60]], f, indent=1)

    # 无假设补充扫描: 任意位置 32B 重复 (采样 region 限 4MB, 防过慢)
    if not found:
        print("[*] 快速路径未中, 做有限全扫 (前 8MB)...")
        total = 0
        for region in uc.mem_regions():
            try:
                data = bytes(uc.mem_read(region.begin,
                                         min(region.end - region.begin + 1, 4 << 20)))
            except Exception:
                continue
            for i in range(0, len(data) - 68):
                k1 = data[i:i + 32]
                if k1 == data[i + 36:i + 68] and k1.count(0) < 28:
                    print("  @%x key=%s rand=%s"
                          % (region.begin + i, k1.hex(),
                             data[i + 32:i + 36].hex()))
                    total += 1
                    if total > 20:
                        return

if __name__ == "__main__":
    main()

