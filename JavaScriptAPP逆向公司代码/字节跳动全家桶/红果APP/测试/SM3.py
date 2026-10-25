class SM3:
    def __init__(self, data):
        if isinstance(data, str):
            self.data = data.encode('utf-8')
        else:
            self.data = bytes(data)

    def digest(self) -> bytes:
        return self._sm3_digest(self.data)

    @staticmethod
    def _sm3_digest(msg: bytes) -> bytes:
        IV = [
            0x7380166F, 0x4914B2B9, 0x172442D7, 0xDA8A0600,
            0xA96F0382, 0x5D1FF75B, 0x9B05688C, 0x2B3E6C1F
        ]

        # 🔥 修复：移位绝对安全，永不出现负数
        def rol(x, n):
            n = n & 31  # 强制锁死在 0~31，永不负数
            return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF

        def ff(x, y, z, j):
            return x ^ y ^ z if j < 16 else (x & y) | (x & z) | (y & z)

        def gg(x, y, z, j):
            return x ^ y ^ z if j < 16 else (x & y) | ((~x) & z)

        def p0(x):
            return x ^ rol(x, 9) ^ rol(x, 17)

        def p1(x):
            return x ^ rol(x, 15) ^ rol(x, 23)

        msg = bytearray(msg)
        length = len(msg) * 8
        msg.append(0x80)
        while len(msg) % 64 != 56:
            msg.append(0)
        msg += length.to_bytes(8, byteorder='big')

        v = IV.copy()
        for i in range(0, len(msg), 64):
            w = [0] * 68
            block = msg[i:i+64]
            for j in range(16):
                w[j] = int.from_bytes(block[j*4 : j*4+4], byteorder='big')
            for j in range(16, 68):
                w[j] = p1(w[j-16] ^ w[j-9] ^ rol(w[j-3],15)) ^ rol(w[j-13],7) ^ w[j-6]

            a, b, c, d, e, f, g, h = v
            for j in range(64):
                t = 0x79CC4519 if j < 16 else 0x7A879D8A
                # 🔥 全部用安全 rol
                ss1 = rol( (rol(a,12) + e + rol(t, j)) & 0xFFFFFFFF, 7 )
                ss2 = ss1 ^ rol(a, 12)
                tt1 = (ff(a,b,c,j) + d + ss2 + (w[j] ^ w[j+4])) & 0xFFFFFFFF
                tt2 = (gg(e,f,g,j) + h + ss1 + w[j]) & 0xFFFFFFFF
                d, c, b, a = c, rol(b,9), a, tt1
                h, g, f, e = g, rol(f,19), e, p0(tt2)

            v = [v[i] ^ [a,b,c,d,e,f,g,h][i] for i in range(8)]

        return b''.join(x.to_bytes(4, byteorder='big') for x in v)
