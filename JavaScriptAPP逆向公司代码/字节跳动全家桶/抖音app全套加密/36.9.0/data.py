import requests
import ssl
from requests.adapters import HTTPAdapter
from urllib3.poolmanager import PoolManager

class SSLAdapter(HTTPAdapter):
    def __init__(self, ssl_context):
        self.ssl_context = ssl_context
        super().__init__()

    def init_poolmanager(self, *args, **kwargs):
        kwargs['ssl_context'] = self.ssl_context
        super().init_poolmanager(*args, **kwargs)

# ========== 核心升级：可传参指定JA4（不写死，灵活配置，想指定哪个JA4就传对应ciphers） ==========
def create_ja3_ja4_ctx(
    tls_ver=ssl.TLSVersion.TLSv1_3,  # 可选指定TLS版本，默认TLS1.3（对应JA4的t13）
    alpn_protocols=['h2', 'http/1.1'],# 可选指定HTTP版本，默认h2（对应JA4的h2）
    # 🌟 关键：传【指定JA4对应的密码套件】，直接决定最终JA3/JA4指纹，不传则用你的原目标配置
    ciphers='TLS_CHACHA20_POLY1305_SHA256:TLS_AES_128_GCM_SHA256:TLS_AES_256_GCM_SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-CBC-SHA:ECDHE-RSA-AES256-CBC-SHA:TLS_RSA_WITH_AES_128_GCM_SHA256:TLS_RSA_WITH_AES_256_GCM_SHA384:TLS_RSA_WITH_AES_128_CBC_SHA:TLS_RSA_WITH_AES_256_CBC_SHA',
):
    ctx = ssl.create_default_context()
    ctx.min_version = ctx.max_version = tls_ver  # 绑定指定TLS版本
    ctx.set_ciphers(ciphers)                     # 绑定指定密码套件（核心，决定JA4）
    ctx.set_alpn_protocols(alpn_protocols)       # 绑定指定HTTP版本（决定JA4的h2/h1）
    ctx.options |= ssl.OP_NO_COMPRESSION         # 固定特征，避免指纹随机
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    return ctx

# ========== 实战：指定任意JA4（3种用法，灵活切换，不写死！） ==========
# --------------------------
# 用法1 ✅ 指定你的目标JA4（t13d1517h2_8daaf6152771_b6f405a00624）【直接用默认参数，一行调用】
# --------------------------
# ========== 替换你原有的"ja3_ja4_ctx = create_ja3_ja4_ctx()"这一行 ==========
# 示例：改成目标JA4 = t13d1517h2_8daaf6152771_b6f405a00624
new_ciphers = "ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384:TLS_AES_128_GCM_SHA256"
ja3_ja4_ctx = create_ja3_ja4_ctx(
    ciphers=new_ciphers,  # 核心：新密码套件
    alpn_protocols=['h2'] # 可选：强制h2
)

# --------------------------
# 用法2 ✅ 指定自定义JA4（传新的密码套件，立即生成新的指定JA4，示例如下）
# --------------------------
# custom_ciphers = "ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384:TLS_AES_128_GCM_SHA256"
# ja3_ja4_ctx = create_ja3_ja4_ctx(ciphers=custom_ciphers)

# --------------------------
# 用法3 ✅ 指定JA4为h1版本（改HTTP为1.1，JA4结尾变成h1）
# --------------------------
# ja3_ja4_ctx = create_ja3_ja4_ctx(alpn_protocols=['http/1.1'])

# 2. 创建session，全局绑定【你指定的JA4】
sess = requests.Session()
sess.mount('https://', SSLAdapter(ja3_ja4_ctx))

# 3. 请求头（可按需修改，不影响JA4核心）
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'Accept-Encoding': 'gzip, deflate, br, zstd',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
}

# ✅ 发送请求，携带【你指定的JA4指纹】
url = 'https://tls.peet.ws/api/all'
resp = sess.get(url, headers=headers, timeout=15)
res = resp.json()

# ========== 验证指定JA4生效结果 ==========
print("✅ 已指定JA4指纹：", res['tls']['ja4'])       # 输出你指定的固定JA4
print("✅ 已指定JA3指纹：", res['tls']['ja3'])
print("✅ HTTP版本(JA4核心)：", res['http_version'])   # 对应你指定的h2/h1
print("✅ 密码套件(JA4核心)：", res['tls']['ciphers'][1])