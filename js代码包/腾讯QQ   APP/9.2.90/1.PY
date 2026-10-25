import struct

def tea_encrypt(data: bytes, key: bytes) -> bytes:
    v0, v1 = 0, 0
    delta = 0x9E3779B9
    n = len(data)
    # 补齐到8字节倍数
    if n % 8 != 0:
        data += b'\x00' * (8 - n % 8)
    ret = b''
    key_list = [
        struct.unpack('>I', key[0:4])[0] & 0xFFFFFFFF,
        struct.unpack('>I', key[4:8])[0] & 0xFFFFFFFF,
        struct.unpack('>I', key[8:12])[0] & 0xFFFFFFFF,
        struct.unpack('>I', key[12:16])[0] & 0xFFFFFFFF
    ]
    for i in range(0, len(data), 8):
        block = data[i:i+8]
        v0 = struct.unpack('>I', block[:4])[0] & 0xFFFFFFFF
        v1 = struct.unpack('>I', block[4:])[0] & 0xFFFFFFFF
        sum_ = 0
        for _ in range(32):
            sum_ = (sum_ + delta) & 0xFFFFFFFF
            # 每一步运算都 & 0xFFFFFFFF 限制为32位无符号整数
            v0 = (v0 + (((v1 << 4) + key_list[0]) ^ (v1 + sum_) ^ ((v1 >> 5) + key_list[1]))) & 0xFFFFFFFF
            v1 = (v1 + (((v0 << 4) + key_list[2]) ^ (v0 + sum_) ^ ((v0 >> 5) + key_list[3]))) & 0xFFFFFFFF
        ret += struct.pack('>II', v0, v1)
    return ret
def pack_be_int(value: int, length: int) -> bytes:
    """大端字节打包"""
    fmt = {1: 'B', 2: '>H', 4: '>I'}[length]
    return struct.pack(fmt, value)

# ====================== 配置区，自行填入参数 ======================
qq_num = 12345678          # QQ数字账号
appid = 16000002           # APPID数值
request_id = 10001         # mRequestID
msg_cookie = 0
imei_str = "861234567890123"
version_bin = b"8.9.63"
sign_bin = b""
share_key = bytes.fromhex("00000000000000000000000000000000")  # 内层TLV加密key
zero_tea_key = bytes.fromhex("00000000000000000000000000000000")#外层零密钥

# 你粘贴进来的全部十六进制字符串
full_hex = """
02 07 F6 1F 41 08 10 00 01 5D C9 C2 7F 03 87 00
00 00 00 02 00 00 00 00 00 00 00 00 02 01 C7 5A
75 B4 61 C5 98 5C 2B 3D 2D D6 C9 CF 79 78 01 31
00 02 00 41 04 70 BB C6 BB 62 43 5D 7C DC 03 FE
A3 D2 4A 03 CC A7 37 18 7F D2 6B 95 3F 71 87 29
7F B7 1C 8B 06 71 95 10 7A 85 B4 DF 5B 40 80 57
3D 6E D2 22 20 7A 11 7B 87 3A 31 CC 93 C9 8C 79
29 FC 87 47 03 3F 3D 56 CA DE A3 BD F9 85 13 EC
B8 5C 93 88 F9 52 49 5D BA 70 CC 7C C2 8D 1E 5F
36 A3 3B CF 73 33 93 A5 ED AC EE 7D 15 11 04 BB
59 85 25 A4 F6 AB 36 03 45 27 9F 63 43 66 55 12
D4 A4 27 C3 AD B5 F0 05 14 FB 49 31 32 32 25 40
A5 D2 83 7A E8 A2 DD AA 43 8B 83 03 53 BE 62 90
C0 2F F7 F3 3C CD 7E FC C6 89 0B 9E 42 D4 FD E7
E4 87 F7 69 A0 E6 30 1B B0 06 70 D3 2A 78 D2 E3
8C 68 89 D2 46 1B AB 8A 72 FE 78 7B 84 1C 8F F2
E1 86 42 09 D8 4B 3E 0A BA 46 F4 E1 41 25 90 3F
A5 F3 EA C3 77 ED 38 6E A0 92 FF 89 90 33 A0 43
1B F3 5F 10 37 0B B5 85 19 62 77 9A 72 40 38 C0
CD 80 8F 43 E4 DF B8 DA AE 00 FA 9D 07 E7 A4 27
38 98 7C FF FA 85 D5 29 68 15 9D C6 B4 0C 2A F8
27 33 D4 6A 49 A1 3C 04 5E AC 29 6E C5 45 4B 8D
BF 8F 00 B7 8F 93 A7 5D DF 47 63 99 55 90 08 E0
99 6F 1D 0B 8A 93 CA 29 45 03 31 9A B5 D6 90 94
74 20 19 41 E6 DA ED DA AB 74 B8 A7 6E B5 42 88
D1 2E DA AC 2B E0 1E 40 C9 18 2E 9B 64 68 73 B5
77 B8 FA 7C 1B 28 6F 17 2A 04 A1 49 D1 E1 FD F9
8E 43 E3 31 27 6B 71 64 47 69 E2 A8 C3 BC E9 0B
2E DE 61 64 4E A8 08 7D 33 88 8C 9F 70 8D 73 2E
B9 F6 8D A3 9A 05 38 9D 8B CB 11 88 4E 38 15 8F
10 B1 06 55 CF 82 4F 5D F1 B0 0C 99 E3 CB 59 51
6E 67 BD F3 A5 C6 BD 0E 7D D5 E8 7C 9F 6C 58 C4
17 4A 44 58 68 DD 13 8D F3 3F 53 E4 03 9C DF 69
D1 F1 05 16 28 CF F4 31 2B DB 47 E3 52 09 C0 37
91 09 1F CC 14 02 A1 D8 0A 0F 37 B2 D6 B1 D9 00
72 E7 33 22 E6 98 87 99 33 31 34 E8 BE 42 5F B4
21 42 B2 82 26 4B 63 03 D1 28 77 87 FB 4B 7C 3A
F1 13 83 02 CA F7 B7 03 C3 E8 65 E9 4B 42 49 CF
8B 10 F6 A2 6F 12 04 05 E7 2F F7 71 5F DC E0 2E
89 14 E6 E7 09 31 AB B3 E4 6E F3 2D 84 92 33 2B
1A CF 60 FE 33 46 D4 41 CE 7B 9C E6 DF 43 C4 0D
D9 3E A0 90 4A A8 0A C2 D0 E1 99 C7 78 5A 60 A8
FD BA 41 FF 65 2D F6 C8 3A DA D7 AD E3 85 88 84
73 15 75 FA A6 0F 8C 16 4D F6 9B 9C 2E AD 71 E5
ED 9A 12 13 3A 30 6E 26 27 A7 90 68 D3 44 BC B0
86 09 D2 DF 67 14 F3 28 78 E6 1E 82 98 70 39 93
98 85 FF 8D 45 4B 08 D3 29 2D CB E2 DD C6 AA 49
D0 95 AC 21 41 A0 70 46 C5 A5 0B 4E 97 27 71 28
B7 8E 48 AD 30 72 4E D5 45 DB BC B7 15 DD D2 64
C0 80 CC D6 68 8A D3 AF 0E 96 49 45 FE BB 13 6B
60 C2 49 B5 E8 EE 44 2E AC 74 84 FA AD BF BA CF
1E 96 8E 05 F2 6B E7 DC C2 AC 40 DA 42 B0 25 6F
42 C2 5D 3F 4A 89 29 4B CE 8A 7C 00 57 47 86 6D
E4 5E 75 78 4D 23 22 91 C8 3F E0 01 40 F5 DC 09
05 DF A9 C0 B1 D4 60 DB 26 BF 80 42 21 01 33 E8
A5 A1 74 D8 B3 A7 36 68 B4 71 07 6F B9 4A 7B EA
40 9E CB 0D 1A FA B7 24 C5 2E 33 2E 84 A7 52 05
2C 15 FB F4 35 21 03 6D ED 6E D5 1A C7 47 34 12
F3 4F 89 6D 20 9E 3A 42 46 93 46 C5 08 E8 7C F9
DD E0 0D 42 45 EB 82 6E B6 BB 61 4B AA 95 6F AA
40 CB B2 4E 45 8D 6C 13 18 FE DD 5E B9 7D E0 AE
00 90 C0 9B 18 69 AF E7 0A 1B E9 DB F5 4D 20 84
84 FE 12 D8 58 A0 EF 53 78 86 B8 00 2E AE 2E BE
0F EF B9 C5 89 EE B9 BE 9D 20 5F FD 03 B5 CD DD
1E 6E C9 E9 8B E9 8D D5 D2 B1 7C E8 9A 4A 2B 24
32 B3 A9 3D 10 FC 83 B7 56 D4 60 53 66 1F 89 A4
C7 63 A5 7F 05 E2 12 F8 B5 9F 96 1B 32 A2 0C 12
AC CF FE E0 6F E6 20 9D 26 08 E0 25 0B B6 7A 9F
47 A2 EB 27 D7 30 2C D6 49 B3 26 C6 D8 16 C3 1E
95 04 2D 69 3B 4C 12 98 5A AB 1E D0 EE 5A 53 65
8A E5 BE A1 73 38 25 35 D1 5E 7E 52 F5 21 04 05
17 A0 56 EE 81 98 25 1B 06 5A 6D 92 BF 22 8F 01
50 ED C7 50 24 80 C3 0F 79 34 0A 9F C3 0B ED D1
BF 9A 20 73 F1 B1 F4 15 82 49 06 6E AB C9 58 7E
C8 17 8F EE 1A 1E F1 FA 6C A7 E7 27 10 6B 4C AB
75 6B A2 1E 3A 66 6A AA A4 1B 1E 0F 5D 49 73 FD
68 A7 42 E5 17 71 1D 3E 8D 5A BF F4 70 B1 EF 57
2D EC 94 BD D8 38 E2 89 10 4D BF D2 AC 06 4C 00
A1 96 7C 7C 9E 2D 2A 7F 43 90 37 AB CC 3F BE A1
65 80 95 26 80 E2 E8 3A F8 E1 3F 69 C5 FF 2E 71
38 11 94 7E E6 16 4C 53 AF F7 16 07 9F A1 8E 92
C5 78 2D 9A F1 45 01 7F E7 BB CB 2A 78 E8 3B 44
16 85 84 5D BA B9 12 A2 E5 47 53 14 B2 5F 01 A4
EE D4 39 A6 2F 10 40 55 85 7B D9 52 4B 7B 77 DB
59 4A 76 55 02 E0 06 A1 BE A6 9E A1 60 5C 88 E7
DA BA 80 C1 26 CA 4E 1A 8E 53 99 4C 6C F3 F7 39
92 0A A9 CA 51 FA 34 DF 3C 0E 4A 46 B7 CA A7 4B
FC 26 97 63 50 FA C5 31 BC 20 D7 C1 CB C2 3A 93
7B CB C1 01 22 8A CF 30 5B BE 16 25 7B 32 82 5E
79 D2 70 B7 70 23 A6 CA EF C0 FE 55 C9 4A 47 0F
F4 71 FE E0 5B 57 FC EF BB D6 3E AB 86 61 E3 33
71 5D 10 47 15 A8 5A 0D B3 16 E3 F7 AF DE 07 16
44 40 61 CE 78 22 7D BB CA 87 94 D0 BB 33 A7 EA
5E D7 7C F7 21 08 F2 DB DA E4 8D 28 E1 EA 31 16
7C 58 92 E5 18 6D 50 92 14 65 EA D5 88 BB 43 15
F6 4E E9 A3 5B 82 53 7C 23 D8 6B 8D 65 8A 45 C6
E5 96 A4 BF 1E C1 1F 00 AD AD 7F 57 69 AF BB 2B
B7 5E F1 2E 06 2F 3C A7 A4 A3 49 C9 57 C2 B2 33
1F 52 69 42 F2 02 E8 28 01 13 8B 53 37 51 FC 95
5B BF 05 CF 52 A8 E3 D1 3F E6 47 69 14 F1 19 F8
52 B9 CE 25 78 E5 3B 7D B3 C7 EC A3 D8 1E E1 69
73 D8 FB 92 C0 01 18 4C 58 06 16 B4 24 38 B0 37
A5 4C 44 67 DE 9A 5B D3 C8 C9 EA B5 36 2E B6 2E
CC CC E1 79 29 38 1C 2B 77 E6 67 34 65 8B FA 83
3E 31 F1 CD ED 93 5E 7D DC 63 AB F7 EA E5 61 B1
4A 4F 7F E5 C5 68 AF 19 96 9D E8 6F EA C0 3C 51
82 4C 9E A9 61 BC E2 C1 B0 01 9B 08 49 D0 BB 53
39 D6 57 CC C4 BE BA B4 04 EA E6 2E 11 D1 70 ED
7B 21 02 6A 47 5A 91 1D 17 7A 4C 5E 90 CD BE 05
09 E4 18 61 05 89 96 BB 3E 8E DC 0D F0 6D EE A7
D5 67 60 00 91 1B FE 5A 05 89 59 D3 DA 09 1E CE
A1 6B 13 A4 E0 D2 97 85 2F 8A 82 31 8F 91 22 6B
93 6F A3 36 30 15 25 F3 F1 4F 0B B5 CB 28 B9 69
31 3C 74 26 65 F7 2E 81 D6 AF 11 D2 36 4C F2 75
FE EB EE 3C 91 60 D1 16 6F EF 4C CE 8F BF C5 62
E1 BC F8 F5 D1 FB 40 02 35 46 02 CE 5A 06 D1 29
B1 9C 9F 39 C8 BD DE A7 3B 7F 35 52 E8 BF 8E A9
4B DC 44 F5 96 E5 D6 95 64 0C 14 D7 29 E5 55 8C
78 F4 E2 BB DF 7A 8D 41 AD A7 F1 63 1A 54 66 26
E4 6E D3 B0 60 0D 5E D5 F6 BF E0 07 7E 0B 1A B8
59 A1 49 B7 0E E1 23 29 E6 8E B7 B5 EF 0B A0 AE
D1 37 A1 16 2F 42 26 42 8B DC 23 23 2D F5 A4 5C
A8 B8 E5 36 8E 5D B2 C7 FE F5 31 59 D5 98 B4 AA
50 05 4B 8D F2 BC A1 E8 01 B0 A1 D0 AF 5A 07 B0
B6 C3 58 11 98 AA 5C 1E 87 59 FB 3A 5D 65 1A E5
0D A3 28 D9 5D B1 F4 74 E8 BF 2E 2D 2A 8E A6 AB
DD 5B E7 F2 EB E8 D4 23 1E 52 F1 B7 19 D5 85 A2
F9 DE AC 73 62 03
"""
# 清理空格换行
hex_clean = full_hex.replace('\n','').replace(' ','')
raw_bytes = bytes.fromhex(hex_clean)

# 拆分：前16字节=randkey，剩余=公钥+内层TLV数据
randkey = raw_bytes[:16]
pubkey_tlv_data = raw_bytes[16:]

# -------------------------- 组装 Part1 --------------------------
cmd_str = b"wtlogin.login"
fixed_16 = bytes.fromhex("01000000000000000000010000000004")

part1_body = b''
part1_body += pack_be_int(request_id, 4)
part1_body += pack_be_int(appid, 4)
part1_body += pack_be_int(appid, 4)
part1_body += fixed_16
# 命令名长度+4
part1_body += pack_be_int(len(cmd_str)+4, 4)
part1_body += cmd_str
part1_body += pack_be_int(8, 4)
part1_body += pack_be_int(msg_cookie, 4)
# IMEI长度+4
imei_bin = imei_str.encode("utf-8")
part1_body += pack_be_int(len(imei_bin)+4, 4)
part1_body += imei_bin
part1_body += pack_be_int(4, 4)
# 版本号长度+2
part1_body += pack_be_int(len(version_bin)+2, 2)
part1_body += version_bin
# sign
part1_body += pack_be_int(len(sign_bin), 4)
part1_body += sign_bin
# 加上自身4字节长度头
part1 = pack_be_int(len(part1_body)+4, 4) + part1_body

# -------------------------- 组装 Part2 --------------------------
part2_body = b''
part2_body += b'\x02'
part2_body += pack_be_int(0, 2) # 先占位，后面修正长度
part2_body += bytes.fromhex("1F4108100001")
part2_body += pack_be_int(qq_num, 4)
part2_body += bytes.fromhex("0387000000000200000000000000000201")
part2_body += randkey
part2_body += bytes.fromhex("01310001")
# 写入公钥
pubkey_bin = pubkey_tlv_data
part2_body += pack_be_int(len(pubkey_bin), 2)
part2_body += pubkey_bin
# 内层TEA加密TLV（你自行填入subcmd+ltv二进制）
tlv_plain = b"" # 在这里填入TLV明文二进制
part2_body += tea_encrypt(tlv_plain, share_key)
# 补全Part2长度
part2_len = len(part2_body) + 4
part2_body = part2_body[:1] + pack_be_int(part2_len-4, 2) + part2_body[3:]
part2 = pack_be_int(part2_len, 4) + part2_body

# -------------------------- 外层TEA明文 = part1+part2+0x03 --------------------------
outer_plain = part1 + part2 + b'\x03'
outer_enc = tea_encrypt(outer_plain, zero_tea_key)

# -------------------------- 拼接外层包头 --------------------------
# QQ号GB2312编码
qq_gb2312 = str(qq_num).encode("gb2312")
header = b''
header += pack_be_int(0, 4) # 总长度占位
# 前置固定包头（你协议里的xxx二进制，自行补充）
pre_bin = b''
header += pre_bin
header += pack_be_int(len(qq_gb2312)+4, 2)
header += qq_gb2312
# 拼接加密包
full_packet_body = header + outer_enc
# 回填总包长
full_packet = pack_be_int(len(full_packet_body), 4) + full_packet_body

# 输出最终TIV数据包HEX
print(full_packet.hex().upper())