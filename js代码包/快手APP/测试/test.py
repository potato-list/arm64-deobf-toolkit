import requests
import ssl
from requests.adapters import HTTPAdapter
from urllib3.poolmanager import PoolManager
from typing import List, Optional


# ========== 核心适配器：兼容所有Python版本 ==========
class SSLAdapter(HTTPAdapter):
    def __init__(self, ssl_context: ssl.SSLContext):
        self.ssl_context = ssl_context
        super().__init__()

    def init_poolmanager(self, *args, **kwargs):
        kwargs['ssl_context'] = self.ssl_context
        super().init_poolmanager(*args, **kwargs)


def clean_ciphers(ciphers_str: str, tls_ver_min: ssl.TLSVersion, tls_ver_max: ssl.TLSVersion) -> str:
    cipher_list = [c.strip() for c in ciphers_str.split(':') if c.strip() and not ('GREASE' in c or '0x' in c)]
    clean_list = []
    tls13_suites = ['TLS_AES_256_GCM_SHA384', 'TLS_CHACHA20_POLY1305_SHA256', 'TLS_AES_128_GCM_SHA256']
    tls12_suites = [
        'ECDHE-RSA-AES128-GCM-SHA256', 'ECDHE-RSA-AES256-GCM-SHA384',
        'ECDHE-ECDSA-AES128-GCM-SHA256', 'ECDHE-ECDSA-AES256-GCM-SHA384',
        'AES128-GCM-SHA256', 'AES256-GCM-SHA384'
    ]

    # 混合筛选：先保留用户传入的合法套件，无则用兜底
    for c in cipher_list:
        # 兼容TLS1.3格式
        if c in tls13_suites and tls_ver_max >= ssl.TLSVersion.TLSv1_3:
            clean_list.append(c)
        # 兼容TLS1.2格式（自动转换WITH格式）
        elif 'WITH' in c:
            clean_c = c.replace('TLS_', '').replace('WITH_', '-').replace('_', '-')
            if clean_c in tls12_suites:
                clean_list.append(clean_c)
        # 直接保留标准TLS1.2套件
        elif c in tls12_suites:
            clean_list.append(c)

    # 3. 去重 + 兜底（优先TLS1.2，兼容性最好）
    clean_list = list(dict.fromkeys(clean_list))
    if not clean_list:
        clean_list = tls12_suites  # 兜底用TLS1.2，避免环境不支持TLS1.3

    return ':'.join(clean_list)


# ========== 核心函数：创建上下文（兼容所有环境） ==========
def create_ja3_ja4_ctx(
        tls_ver_min: ssl.TLSVersion = ssl.TLSVersion.TLSv1_2,  # 最低TLS1.2
        tls_ver_max: ssl.TLSVersion = ssl.TLSVersion.TLSv1_3,  # 最高TLS1.3（自动协商）
        alpn_protocols: List[str] = ['h2', 'http/1.1'],
        ciphers: Optional[str] = None,
) -> ssl.SSLContext:
    """
    兼容低版本Python/OpenSSL，放弃强制锁定TLS版本，改为自动协商
    """
    # 初始化上下文（兼容模式）
    ctx = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)

    # 关键：放开版本范围，自动协商（避免强制TLS1.3报错）
    ctx.min_version = tls_ver_min
    ctx.max_version = tls_ver_max

    # 基础配置（兼容所有环境）
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.options |= ssl.OP_NO_COMPRESSION
    # 关闭不必要的扩展，减少兼容性问题
    ctx.options |= ssl.OP_NO_SSLv2 | ssl.OP_NO_SSLv3 | ssl.OP_NO_TLSv1 | ssl.OP_NO_TLSv1_1

    # 处理密码套件
    if ciphers is None:
        # 默认用TLS1.2套件（兼容性最好）
        ciphers = 'ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384'
    else:
        ciphers = clean_ciphers(ciphers, tls_ver_min, tls_ver_max)

    # 绑定套件（终极兜底：用系统默认套件）
    try:
        ctx.set_ciphers(ciphers)
    except ssl.SSLError:
        try:
            # 兜底1：用TLS1.2通用套件
            ctx.set_ciphers('ECDHE-RSA-AES128-GCM-SHA256:AES128-GCM-SHA256')
        except ssl.SSLError:
            # 兜底2：用系统默认套件（放弃自定义，保证不报错）
            ctx.set_ciphers(ssl._DEFAULT_CIPHERS)

    # 绑定ALPN（兼容h2/h1）
    try:
        ctx.set_alpn_protocols(alpn_protocols)
    except Exception:
        # 低版本Python不支持h2，降级为http/1.1
        ctx.set_alpn_protocols(['http/1.1'])

    return ctx


if __name__ == '__main__':
    raw_ciphers = 'TLS_CHACHA20_POLY1305_SHA256:TLS_AES_128_GCM_SHA256:TLS_AES_256_GCM_SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-CBC-SHA:ECDHE-RSA-AES256-CBC-SHA:TLS_RSA_WITH_AES_128_GCM_SHA256:TLS_RSA_WITH_AES_256_GCM_SHA384:TLS_RSA_WITH_AES_128_CBC_SHA:TLS_RSA_WITH_AES_256_CBC_SHA'
    # 1. 创建上下文（兼容模式，放弃强制TLS1.3）
    ja3_ja4_ctx = create_ja3_ja4_ctx(
        tls_ver_min=ssl.TLSVersion.TLSv1_2,
        tls_ver_max=ssl.TLSVersion.TLSv1_3,
        alpn_protocols=['h2'],
        ciphers=raw_ciphers
    )

    sess = requests.Session()
    sess.mount('https://', SSLAdapter(ja3_ja4_ctx))
    sess.adapters.DEFAULT_RETRIES = 0

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/143.0.0.0 Safari/537.36',
        'Accept': '*/*',
        'Accept-Encoding': 'gzip, deflate',
        'Accept-Language': 'zh-CN,zh;q=0.9',
    }
    url = 'https://tls.peet.ws/api/all'
    resp = sess.get(
        url,
        headers=headers,
        timeout=20,
        verify=True,
        stream=False
    )
    resp.raise_for_status()
    res = resp.json()
    print(f"✅ JA4指纹：{res['tls']['ja4']}")
    print(f"✅ JA3指纹：{res['tls']['ja3']}")
    print(f"✅ HTTP版本：{res['http_version']}")
    print(f"✅ 协商套件：{res['tls']['ciphers'][1]}")
    print("=" * 60)



