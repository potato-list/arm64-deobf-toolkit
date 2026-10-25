import requests
import struct
import base64
import re
import json



def sha1(data: bytes) -> str:
    # 初始化常量
    h0 = 0x67452301
    h1 = 0xEFCDAB89
    h2 = 0x98BADCFE
    h3 = 0x10325476
    h4 = 0xC3D2E1F0

    # 预处理
    bit_length = len(data) * 8
    data += b'\x80'
    data += b'\x00' * ((56 - (len(data) % 64)) % 64)
    data += struct.pack('>Q', bit_length)

    # 处理每个 512 位块
    for i in range(0, len(data), 64):
        chunk = data[i:i + 64]
        words = list(struct.unpack('>16I', chunk))

        # 扩展到 80 字
        for j in range(16, 80):
            words.append(
                (words[j - 3] ^ words[j - 8] ^ words[j - 14] ^ words[j - 16]) << 1
                | (words[j - 3] ^ words[j - 8] ^ words[j - 14] ^ words[j - 16]) >> 31
            )
            words[j] &= 0xFFFFFFFF
        # 初始化哈希值
        a, b, c, d, e = h0, h1, h2, h3, h4

        # 主循环
        for j in range(80):
            if 0 <= j < 20:
                f = (b & c) | ((~b) & d)
                k = 0x5A827999
            elif 20 <= j < 40:
                f = b ^ c ^ d
                k = 0x6ED9EBA1
            elif 40 <= j < 60:
                f = (b & c) | (b & d) | (c & d)
                k = 0x8F1BBCDC
            else:
                f = b ^ c ^ d
                k = 0xCA62C1D6

            temp = ((a << 5) | (a >> 27)) + f + e + k + words[j]
            temp &= 0xFFFFFFFF
            e = d
            d = c
            c = (b << 30) | (b >> 2)
            c &= 0xFFFFFFFF
            b = a
            a = temp

        # 更新哈希值
        h0 = (h0 + a) & 0xFFFFFFFF
        h1 = (h1 + b) & 0xFFFFFFFF
        h2 = (h2 + c) & 0xFFFFFFFF
        h3 = (h3 + d) & 0xFFFFFFFF
        h4 = (h4 + e) & 0xFFFFFFFF

    # 生成最终哈希值
    return '%08x%08x%08x%08x%08x' % (h0, h1, h2, h3, h4)

def get_s1_s2(data):
    """
    处理字符串下标，得到两串字符串最后拼接
    :param data:
    :return:
    """
    arr1 = [23, 14, 6, 36, 16, 40, 7, 19]
    s1 = ''
    for index in arr1:
        if index < 40:
            s1 += data[index]

    arr2 = [16, 1, 32, 12, 19, 27, 8, 5]
    s2 = ''
    for index in arr2:
        if index < 40:
            s2 += data[index]

    return s1, s2


def get_s3(data):
    """
    从参数中计算得到中间一串字符串，最后进行base64 加密
    :param data:
    :return:
    """
    arr3 = [89, 39, 179, 150, 218, 82, 58, 252, 177, 52, 186, 123, 120, 64, 242, 133, 143, 161, 121, 179]
    char_map = {
        '0': 0, '1': 1, '2': 2, '3': 3, '4': 4, '5': 5,
        '6': 6, '7': 7, '8': 8, '9': 9, 'A': 10, 'B': 11,
        'C': 12, 'D': 13, 'E': 14, 'F': 15
    }
    arr4 = []

    for i in range(len(arr3)):
        # 获取两个十六进制字符
        high_char = data[2 * i]
        low_char = data[2 * i + 1]

        # 转换为十进制数值, 使用 << 4 替代 *16 的乘法运算，更高效地实现十六进制转换：
        decimal = (char_map[high_char] << 4) | char_map[low_char]

        # 异或运算并保存结果
        arr4.append(decimal ^ arr3[i])
    s3 = base64.b64encode(bytes(arr4)).decode('utf-8')
    return s3


def main():
    data = {
        "comm": {
            "cv": 4747474,
            "ct": 24,
            "format": "json",
            "inCharset": "utf-8",
            "outCharset": "utf-8",
            "notice": 0,
            "platform": "yqq.json",
            "needNewCode": 1,
            "uin": 43499756,
            "g_tk_new_20200303": 2037140871,
            "g_tk": 548711403
        },
        "req_1": {
            "module": "music.musicasset.SongFavRead",
            "method": "IsSongFanByMid",
            "param": {
                "v_songMid": [
                    "003xkyuB137F96",
                    "00362ppq38g8Mj",
                    "001ySWVq0jkwMg",
                    "002Rxqhi1Y8NGI",
                    "001choPc4fAMQW"
                ]
            }
        },
        "req_2": {
            "module": "music.musichallSong.PlayLyricInfo",
            "method": "GetPlayLyricInfo",
            "param": {
                "songMID": "003xkyuB137F96",
                "songID": 569424076
            }
        },
        "req_3": {
            "method": "GetCommentCount",
            "module": "music.globalComment.GlobalCommentRead",
            "param": {
                "request_list": [
                    {
                        "biz_type": 1,
                        "biz_id": "569424076",
                        "biz_sub_type": 0
                    }
                ]
            }
        },
        "req_4": {
            "module": "music.musichallAlbum.AlbumInfoServer",
            "method": "GetAlbumDetail",
            "param": {
                "albumMid": "002PA2M42quAty"
            }
        },
        "req_5": {
            "module": "music.vkey.GetEVkey",
            "method": "GetUrl",
            "param": {
                "guid": "7908251508",
                "songmid": [
                    "003xkyuB137F96"
                ],
                "songtype": [
                    0
                ],
                "uin": "43499756",
                "loginflag": 1,
                "platform": "20",
                "xcdn": 1
            }
        }
    }
    data = json.dumps(data, separators=(',', ':'))
    # sha1 加密, 并转成大写
    sha1_str = sha1(data.encode()).upper()
    s1, s2 = get_s1_s2(sha1_str)
    # 计算 s3, 正则去除 / + =
    s3 = re.sub(r'[/+=]', '', get_s3(sha1_str))
    # 最后拼接字符串，并转小写
    sign = ("zzc" + s1 + s3 + s2).lower()
    print(sign)


# 测试用例
if __name__ == '__main__':
    main()






















