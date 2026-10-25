// frida -U -f com.shizhuang.duapp -l bypass-dewu-final-fixed.js --no-pause
Java.perform(function () {
    // ========== 1. 完整Hook CertificatePinner 所有核心方法 ==========
    try {
        // 兼容多个包名的CertificatePinner
        let CertificatePinner;
        try {
            CertificatePinner = Java.use("com.tencent.cloud.huiyansdkface.okhttp3.CertificatePinner");
        } catch (e) {
            CertificatePinner = Java.use("okhttp3.CertificatePinner");
        }

        // Hook 所有check重载（包括核心的check$okhttp）
        // 重载1: check(String, List)
        if (CertificatePinner.check.overload('java.lang.String', 'java.util.List')) {
            CertificatePinner.check.overload('java.lang.String', 'java.util.List').implementation = function (domain, chain) {
                console.log(`[+] 跳过CertificatePinner.check（域名：${domain}，List）`);
                // 直接返回，不执行原逻辑
                return;
            };
        }

        // 重载2: check(String, Certificate[])
        if (CertificatePinner.check.overload('java.lang.String', '[Ljava.security.cert.Certificate;')) {
            CertificatePinner.check.overload('java.lang.String', '[Ljava.security.cert.Certificate;').implementation = function (domain, certs) {
                console.log(`[+] 跳过CertificatePinner.check（域名：${domain}，证书数组）`);
                return;
            };
        }

        // 关键：Hook 核心的check$okhttp方法
        if (CertificatePinner.check$okhttp) {
            CertificatePinner.check$okhttp.implementation = function (hostname, cleanedPeerCertificatesFn) {
                console.log(`[+] 跳过核心校验 check$okhttp（域名：${hostname}）`);
                return;
            };
        }

        // Hook findMatchingPins 直接返回空列表（彻底禁用证书固定）
        if (CertificatePinner.findMatchingPins) {
            CertificatePinner.findMatchingPins.implementation = function (hostname) {
                console.log(`[+] 强制返回空Pin列表（域名：${hostname}）`);
                return Java.use("java.util.Collections").emptyList();
            };
        }

        console.log("[+] CertificatePinner 全量Hook成功！");
    } catch (e) {
        console.log(`[!] CertificatePinner Hook失败：${e.message}`);
    }

    // ========== 2. 修复SSLContext Hook（覆盖所有重载+提前Hook） ==========
    try {
        // 注册全局信任所有证书的TrustManager
        const AllTrustManager = Java.registerClass({
            name: 'com.frida.TrustAllManager',
            implements: [Java.use('javax.net.ssl.X509TrustManager')],
            methods: {
                checkClientTrusted: function (chain, authType) {},
                checkServerTrusted: function (chain, authType) {},
                getAcceptedIssuers: function () { return []; }
            }
        });

        const trustAllManager = AllTrustManager.$new();
        const trustManagers = [trustAllManager];

        // Hook SSLContext所有init重载
        const SSLContext = Java.use("javax.net.ssl.SSLContext");
        const initOverloads = SSLContext.init.overloads;
        for (let i = 0; i < initOverloads.length; i++) {
            SSLContext.init.overloads[i].implementation = function () {
                // 无论传入什么参数，都替换为我们的TrustManager
                if (arguments.length >= 2 && arguments[1]) {
                    arguments[1] = trustManagers;
                }
                this.init.apply(this, arguments);
                console.log(`[+] SSLContext.init 重载${i} 已替换TrustManager！`);
            };
        }

        // 额外Hook TrustManagerFactory（防止APP重新生成TrustManager）
        const TrustManagerFactory = Java.use("javax.net.ssl.TrustManagerFactory");
        TrustManagerFactory.getTrustManagers.implementation = function () {
            console.log("[+] TrustManagerFactory 返回信任所有证书的Manager！");
            return trustManagers;
        };

    } catch (e) {
        console.log(`[!] SSLContext/TrustManager Hook失败：${e.message}`);
    }

    // ========== 3. 强化SSLSocket Hook ==========
    try {
        const SSLSocket = Java.use("javax.net.ssl.SSLSocket");

        // Hook setHostname（关闭SNI相关校验）
        if (SSLSocket.setHostname) {
            SSLSocket.setHostname.implementation = function (hostname) {
                console.log(`[+] SSLSocket.setHostname：${hostname}（跳过校验）`);
                return;
            };
        }

        // 强制关闭主机名验证
        SSLSocket.setSSLParameters.implementation = function (params) {
            try {
                params.setEndpointIdentificationAlgorithm(null);
            } catch (e) {
                // 兼容低版本Android
                const SSLParameters = Java.use("javax.net.ssl.SSLParameters");
                if (SSLParameters.prototype.setEndpointIdentificationAlgorithm) {
                    SSLParameters.prototype.setEndpointIdentificationAlgorithm.call(params, null);
                }
            }
            this.setSSLParameters(params);
            console.log("[+] SSLSocket 已关闭主机名校验！");
        };

        // 禁用TLS版本校验
        SSLSocket.setEnabledProtocols.implementation = function (protocols) {
            this.setEnabledProtocols(["TLSv1", "TLSv1.1", "TLSv1.2", "TLSv1.3"]);
            console.log("[+] SSLSocket 启用所有TLS版本！");
        };

    } catch (e) {
        console.log(`[!] SSLSocket Hook失败：${e.message}`);
    }

    // ========== 4. Hook OkHttp CallFactory（兜底） ==========
    try {
        // Hook OkHttp的CallFactory，确保所有请求都使用我们的SSL配置
        let OkHttpClient = null;
        try {
            OkHttpClient = Java.use("com.tencent.cloud.huiyansdkface.okhttp3.OkHttpClient");
        } catch (e) {
            OkHttpClient = Java.use("okhttp3.OkHttpClient");
        }

        if (OkHttpClient.newCall) {
            OkHttpClient.newCall.implementation = function (request) {
                console.log(`[+] OkHttpClient.newCall：${request.url()}`);
                return this.newCall(request);
            };
        }

    } catch (e) {
        console.log(`[!] OkHttpClient Hook失败：${e.message}`);
    }

    console.log("[✅] 得物APP SSL绕过脚本（修复版）加载完成！");
});