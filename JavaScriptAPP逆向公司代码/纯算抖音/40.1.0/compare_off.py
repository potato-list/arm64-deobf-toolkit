import struct
d = open('vm_init_frame.bin', 'rb').read()
print('--- meta claims sec64_a @ 0x6064 ---')
for i in range(16):
    v = struct.unpack_from('<Q', d, 0x6064 + 8*i)[0]
    print(f'[{i}] 0x{v:X}')
print('--- actual sec64_a @ 0x6070 (per ASM) ---')
for i in range(16):
    v = struct.unpack_from('<Q', d, 0x6070 + 8*i)[0]
    print(f'[{i}] 0x{v:X}')
print('--- main32 @ 0x6164 vs 0x6170 ---')
for i in range(8):
    a = struct.unpack_from('<I', d, 0x6164 + 4*i)[0]
    b = struct.unpack_from('<I', d, 0x6170 + 4*i)[0]
    print(f'[{i}] meta=0x{a:X}  actual=0x{b:X}')
