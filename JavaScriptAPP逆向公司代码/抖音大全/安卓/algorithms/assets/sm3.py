# -*- coding: utf-8 -*-
"""
Pure-Python SM3 Hash (GB/T 32905-2016)
=====================================
Standard SM3 cryptographic hash implementation with no external dependency.
Provided as a drop-in replacement for the unavailable `pysmx.SM3` package.

Interface (identical to the original dependency):
    SM3(data: bytes) -> object with `.digest()` returning 32-byte digest.

Outputs conform to the official SM3 test vectors, so the downstream
X-Medusa signing logic is unchanged.
"""

IV = [
    0x7380166F, 0x4914B2B9, 0x172442D7, 0xDA8A0600,
    0xA96F30BC, 0x163138AA, 0xE38DEE4D, 0xB0FB0E4E,
]

from typing import Union

T_J = [0x79CC4519] * 16 + [0x7A879D8A] * 48


def _rotl(x: int, n: int) -> int:
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


def _p0(x: int) -> int:
    return x ^ _rotl(x, 9) ^ _rotl(x, 17)


def _p1(x: int) -> int:
    return x ^ _rotl(x, 15) ^ _rotl(x, 23)


def _ff(x: int, y: int, z: int, j: int) -> int:
    if j < 16:
        return x ^ y ^ z
    return (x & y) | (x & z) | (y & z)


def _gg(x: int, y: int, z: int, j: int) -> int:
    if j < 16:
        return x ^ y ^ z
    return (x & y) | ((~x) & z)


def _compress(h: list, block: bytes) -> list:
    w = [int.from_bytes(block[i:i + 4], 'big') for i in range(0, 64, 4)]
    for j in range(16, 68):
        w.append(_p1(w[j - 16] ^ w[j - 9] ^ _rotl(w[j - 3], 15))
                 ^ _rotl(w[j - 13], 7) ^ w[j - 6])
    w1 = [w[j] ^ w[j + 4] for j in range(64)]

    a, b, c, d, e, f, g, hh = h
    for j in range(64):
        ss1 = _rotl((_rotl(a, 12) + e + _rotl(T_J[j], j)) & 0xFFFFFFFF, 7)
        ss2 = ss1 ^ _rotl(a, 12)
        tt1 = (_ff(a, b, c, j) + d + ss2 + w1[j]) & 0xFFFFFFFF
        tt2 = (_gg(e, f, g, j) + hh + ss1 + w[j]) & 0xFFFFFFFF
        d, c, b, a = c, _rotl(b, 9), a, tt1
        hh, g, f, e = g, _rotl(f, 19), e, _p0(tt2)

    return [(x ^ y) & 0xFFFFFFFF for x, y in zip(h, [a, b, c, d, e, f, g, hh])]


class SM3:
    """Incremental SM3 hasher with a `digest()` method (bytes). Accepts str/bytes input."""

    def __init__(self, data: Union[bytes, str, bytearray] = b''):
        self._h = list(IV)
        self._buf = b''
        self._bitlen = 0
        if data:
            self.update(data)

    def update(self, data: Union[bytes, str, bytearray]) -> None:
        if isinstance(data, str):
            data = data.encode("utf-8")
        self._buf += data
        self._bitlen += len(data) * 8
        while len(self._buf) >= 64:
            self._h = _compress(self._h, self._buf[:64])
            self._buf = self._buf[64:]

    def digest(self) -> bytes:
        h = list(self._h)
        buf = self._buf
        bitlen = self._bitlen
        buf += b'\x80'
        while len(buf) % 64 != 56:
            buf += b'\x00'
        buf += bitlen.to_bytes(8, 'big')
        for i in range(0, len(buf), 64):
            h = _compress(h, buf[i:i + 64])
        return b''.join(x.to_bytes(4, 'big') for x in h)

    def hexdigest(self) -> str:
        return self.digest().hex()


if __name__ == "__main__":
    # Official SM3 test vectors
    assert SM3(b"abc").hexdigest() == \
        "66c7f0f462eeedd9d1f2d46bdc10e4e24167c4875cf2f7a2297da02b8f4ba8e0"
    assert SM3(b"abcd" * 16).hexdigest() == \
        "debe9ff92275b8a138604889c18e5a4d6fdb70e5387e5765293dcba39c0c5732"
    print("[+] SM3 self-test PASSED")
