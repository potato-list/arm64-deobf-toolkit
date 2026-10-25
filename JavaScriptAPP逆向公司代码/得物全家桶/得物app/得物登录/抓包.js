// 使用命令：frida -U -f com.xingin.xhs -l bypass-xhs.js --no-pause
Java.perform(function () {
    console.log("[*] ========== 小红书 SSL绕过脚本启动 ==========");

    // 1. 全局绕过主机名校验 HostnameVerifier
    try {
        const HostnameVerifier = Java.use("javax.net.ssl.HostnameVerifier");
        HostnameVerifier.verify.implementation = function (hostname, session) {
            return true;
        };
        console.log("[+] HostnameVerifier Hook成功");
    } catch (e) {
        console.log(`[!] HostnameVerifier:${e.message}`);
    }

    // 2. 小红书只有原生 okhttp3.CertificatePinner，移除得物人脸sdk多余类
    try {
        const CertificatePinner = Java.use("okhttp3.CertificatePinner");

        CertificatePinner.check.overload('java.lang.String', 'java.util.List').implementation = function (domain, chain) {};
        CertificatePinner.check.overload('java.lang.String', '[Ljava.security.cert.Certificate;').implementation = function (domain, certs) {};
        CertificatePinner.checkPin.implementation = function (domain, certs) {};

        if (CertificatePinner.a) {
            CertificatePinner.a.overload('java.lang.String').implementation = function (domain) {
                return Java.use("java.util.Collections").emptyList();
            };
        }
        console.log("[+] okhttp3.CertificatePinner Hook成功");
    } catch (e) {
        console.log(`[!] CertificatePinner:${e.message}`);
    }

    // 3. 信任全部证书 TrustManager + SSLContext
    try {
        const TrustAllManager = Java.registerClass({
            name: "com.frida.TrustAllManager",
            implements: [Java.use("javax.net.ssl.X509TrustManager")],
            methods: {
                checkClientTrusted: function (chain, authType) {},
                checkServerTrusted: function (chain, authType) {},
                getAcceptedIssuers: function () { return []; }
            }
        });
        const trustAll = TrustAllManager.$new();

        const SSLContext = Java.use("javax.net.ssl.SSLContext");
        SSLContext.init.overload('[Ljavax.net.ssl.KeyManager;', '[Ljavax.net.ssl.TrustManager;', 'java.security.SecureRandom').implementation = function (km, tm, sr) {
            this.init(km, [trustAll], sr);
            console.log("[+] SSLContext 替换全信任管理器");
        };
    } catch (e) {
        console.log(`[!] SSLContext:${e.message}`);
    }

    // 4. SSLSocket 关闭主机名校验、兼容TLS
    try {
        const SSLSocket = Java.use("javax.net.ssl.SSLSocket");
        SSLSocket.setEnabledProtocols.implementation = function (protocols) {
            try {
                this.setEnabledProtocols(["TLSv1.2","TLSv1.3"]);
            }catch(e){
                this.setEnabledProtocols(["TLSv1.2"]);
            }
        };
        SSLSocket.setSSLParameters.implementation = function (params) {
            params.setEndpointIdentificationAlgorithm(null);
            this.setSSLParameters(params);
        };
        console.log("[+] SSLSocket Hook成功");
    } catch (e) {
        console.log(`[!] SSLSocket:${e.message}`);
    }

    // 5. 兜底：直接Hook X509TrustManager原始校验方法（最强兜底）
    try {
        const X509TrustManager = Java.use("javax.net.ssl.X509TrustManager");
        const checkServerTrusted = X509TrustManager.checkServerTrusted;
        X509TrustManager.checkServerTrusted.implementation = function (chain, authType) {
            // 直接放行，不执行原有校验
            return;
        };
        console.log("[+] X509TrustManager 兜底校验绕过");
    } catch (e) {
        console.log(`[!] X509TrustManager:${e.message}`);
    }

    console.log("[✅] ========== 小红书脚本加载完成 ==========");
});



