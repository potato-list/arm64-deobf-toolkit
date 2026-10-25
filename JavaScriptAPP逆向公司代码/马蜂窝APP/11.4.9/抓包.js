// frida -U -f com.shizhuang.duapp -l bypass-dewu-final.js --no-pause
Java.perform(function () {
    // ========== 1. 修复：精准Hook CertificatePinner所有重载 ==========
    try {
        const CertificatePinner = Java.use("com.tencent.cloud.huiyansdkface.okhttp3.CertificatePinner");
        
        // Hook check(String, List)
        CertificatePinner.check.overload('java.lang.String', 'java.util.List').implementation = function (domain, chain) {
            console.log(`[+] 跳过CertificatePinner.check（域名：${domain}）`);
        };

        // Hook check(String, List, boolean)
        CertificatePinner.check.overload('java.lang.String', 'java.util.List', 'boolean').implementation = function (domain, chain, flag) {
            console.log(`[+] 跳过CertificatePinner.check（域名：${domain}，flag：${flag}）`);
        };
        
        // Hook check(String, Certificate[])
        CertificatePinner.check.overload('java.lang.String', '[Ljava.security.cert.Certificate;').implementation = function (domain, certs) {
            console.log(`[+] 跳过CertificatePinner.check（域名：${domain}，证书数组）`);
        };
        
        // Hook checkPin
        CertificatePinner.checkPin.implementation = function (domain, certs) {
            console.log(`[+] 跳过CertificatePinner.checkPin（域名：${domain}）`);
        };
        
        // Hook a方法（返回空Pin列表）
        if (CertificatePinner.a) {
            CertificatePinner.a.overload('java.lang.String').implementation = function (domain) {
                console.log(`[+] 强制返回空Pin列表（域名：${domain}）`);
                return Java.use("java.util.Collections").emptyList();
            };
        }
        console.log("[+] CertificatePinner Hook成功！");
    } catch (e) {
        console.log(`[!] CertificatePinner Hook失败：${e.message}`);
    }

    // ========== 2. 修复：正确自定义TrustManager（解决构造错误） ==========
    try {
        // 步骤1：注册信任所有证书的TrustManager类
        const AllTrustManagerCls = Java.registerClass({
            name: 'com.frida.TrustAllX509TrustManager',
            implements: [Java.use('javax.net.ssl.X509TrustManager')],
            methods: {
                checkClientTrusted: function (chain, authType) {},
                checkServerTrusted: function (chain, authType) {},
                getAcceptedIssuers: function () { return []; }
            }
        });

        // 步骤2：创建TrustManager实例（Frida注册类需用$new()）
        const trustAllInstance = AllTrustManagerCls.$new();

        // 步骤3：Hook SSLContext.init（替换为自定义TrustManager）
        const SSLContext = Java.use("javax.net.ssl.SSLContext");
        SSLContext.init.overload('[Ljavax.net.ssl.KeyManager;', '[Ljavax.net.ssl.TrustManager;', 'java.security.SecureRandom').implementation = function (km, tm, sr) {
            // 强制替换为信任所有证书的TrustManager
            this.init(km, [trustAllInstance], sr);
            console.log("[+] SSLContext已强制信任所有证书！");
        };
    } catch (e) {
        console.log(`[!] SSLContext/TrustManager Hook失败：${e.message}`);
    }

    // ========== 3. 修复：SSLSocket Hook（兼容所有版本） ==========
    try {
        const SSLSocket = Java.use("javax.net.ssl.SSLSocket");
        
        // 强制设置TLS版本（兼容低版本Android）
        SSLSocket.setEnabledProtocols.implementation = function (protocols) {
            try {
                this.setEnabledProtocols(["TLSv1.2", "TLSv1.3"]);
                console.log("[+] SSLSocket启用TLS 1.2/1.3成功！");
            } catch (e) {
                this.setEnabledProtocols(["TLSv1.2"]); // 低版本回退
                console.log("[+] SSLSocket启用TLS 1.2成功（低版本兼容）！");
            }
        };
        
        // 关闭主机名验证
        SSLSocket.setSSLParameters.implementation = function (params) {
            params.setEndpointIdentificationAlgorithm(null);
            this.setSSLParameters(params);
            console.log("[+] SSLSocket已关闭主机名校验！");
        };
    } catch (e) {
        console.log(`[!] SSLSocket Hook失败：${e.message}`);
    }

    // ========== 4. 兜底：Hook OkHttp RealCall（得物定制版） ==========
    try {
        // 适配得物定制OkHttp的RealCall类（多包名兼容）
        let RealCall;
        try {
            RealCall = Java.use("com.tencent.cloud.huiyansdkface.okhttp3.RealCall");
        } catch (e) {
            RealCall = Java.use("okhttp3.RealCall"); // 兜底官方OkHttp
        }
        RealCall.execute.implementation = function () {
            console.log("[+] 跳过RealCall.execute拦截逻辑！");
            return this.execute();
        };
    } catch (e) {
        console.log(`[!] RealCall Hook失败：${e.message}`);
    }

    console.log("[✅] 得物APP SSL绕过脚本加载完成（无语法错误）！");
});

// frida -Uf com.xingin.xhs -l 抓包.js
// frida -Uf com.ss.android.ugc.aweme -l 上传日志.js
// 小红书             com.xingin.xhs
// frida -Uf com.mfw.roadbook -l 抓包.js



