# -*- coding: utf-8 -*-
"""读 vm_init_frame.bin 的真实 bank 状态 (sec64_a @0x6070), 检查 CF scratch slots。"""
import struct, os

base = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(base, "vm_init_frame.bin"), "rb") as f:
    fr = f.read()

print("frame size:", len(fr), hex(len(fr)))
print("frame[0:8] qword:", hex(struct.unpack_from("<Q", fr, 0)[0]))
print("frame[0] byte (CF slot idx):", fr[0])
print("frame[0xC] PC u32:", struct.unpack_from("<I", fr, 0xC)[0])

print("\n=== sec64_a slots 0..19 (FP+0x6070) ===")
for i in range(20):
    v = struct.unpack_from("<Q", fr, 0x6070 + 8 * i)[0]
    print(f"  sec64_a[{i}] = 0x{v:016X}")

print("\n=== main32 slots 0..15 (FP+0x6170) ===")
for i in range(16):
    v = struct.unpack_from("<I", fr, 0x6170 + 4 * i)[0]
    print(f"  main32[{i}] = 0x{v:08X}")

print("\n=== sec64_b slots 0..15 (FP+0x61F0) ===")
for i in range(16):
    v = struct.unpack_from("<Q", fr, 0x61F0 + 8 * i)[0]
    print(f"  sec64_b[{i}] = 0x{v:016X}")

# 检查 0x6070 附近原始字节, 确认 bank 边界
print("\nraw bytes FP+0x6050..0x60B0:")
chunk = fr[0x6050:0x60B0]
for i in range(0, len(chunk), 16):
    print("  %04X: %s" % (0x6050 + i, chunk[i:i+16].hex(" ")))
