/*
 * 支付宝 v12.x (XRiver 容器 / MYWeb 引擎) 抓包与证书绑定 Bypass 脚本
 */

Java.perform(function () {
    console.log("[*] 开始注入 支付宝 v12.x Bypass 脚本...");

    // 辅助函数：安全 Hook 指定类的方法
    function hookClass(className, callback) {
        Java.enumerateClassLoaders({
            onMatch: function (loader) {
                try {
                    if (loader.findClass(className)) {
                        Java.classFactory.loader = loader;
                        callback(Java.use(className));
                    }
                } catch (e) {}
            },
            onComplete: function () {}
        });
    }

    // ==========================================
    // 1. 通用 Java SSLContext & TrustManager 绕过
    // ==========================================
    try {
        const X509TrustManager = Java.use('javax.net.ssl.X509TrustManager');
        const SSLContext = Java.use('javax.net.ssl.SSLContext');

        const TrustManager = Java.registerClass({
            name: 'com.alipay.fix.TrustAllManager',
            implements: [X509TrustManager],
            methods: {
                checkClientTrusted: function (chain, authType) {},
                checkServerTrusted: function (chain, authType) {},
                getAcceptedIssuers: function () { return []; }
            }
        });

        const trustAllCerts = [TrustManager.$new()];
        const SSLContext_init = SSLContext.init.overload(
            '[Ljavax.net.ssl.KeyManager;',
            '[Ljavax.net.ssl.TrustManager;',
            'java.security.SecureRandom'
        );

        SSLContext_init.implementation = function (keyManager, trustManager, secureRandom) {
            console.log("[+] SSLContext.init Hooked -> 强制替换为 TrustAllManager");
            SSLContext_init.call(this, keyManager, trustAllCerts, secureRandom);
        };
    } catch (err) {
        console.log("[-] SSLContext Bypass 异常: " + err);
    }

    // ==========================================
    // 2. 传统 H5 容器 (Nebula) SslError 绕过
    // ==========================================
    hookClass("com.alipay.mobile.nebulacore.web.H5WebViewClient", function (H5WebViewClient) {
        const SslErrorHandler = Java.use("android.webkit.SslErrorHandler");
        H5WebViewClient.onReceivedSslError.implementation = function (webview, sslHandler, sslError) {
            console.log("[+] H5WebViewClient.onReceivedSslError 触发 -> 强制 proceed()");
            var handler = Java.cast(sslHandler, SslErrorHandler);
            handler.proceed();
        };
        console.log("[+] Hook H5WebViewClient 成功！");
    });

    // ==========================================
    // 3. 新版 XRiver 容器 (NebulaX) SslError 绕过
    // ==========================================
    hookClass("com.alipay.mobile.nebulax.engine.webview.v8.engine.NXSslErrorHandler", function (NXSslErrorHandler) {
        NXSslErrorHandler.proceed.implementation = function () {
            console.log("[+] XRiver NXSslErrorHandler.proceed 被调用");
            this.proceed();
        };
        console.log("[+] Hook NXSslErrorHandler 成功！");
    });

    // ==========================================
    // 4. HostnameVerifier 域名校验绕过
    // ==========================================
    try {
        const AbstractVerifier = Java.use("org.apache.http.conn.ssl.AbstractVerifier");
        AbstractVerifier.verify.overload('java.lang.String', '[Ljava.lang.String;', '[Ljava.lang.String;', 'boolean').implementation = function (a, b, c, d) {
            console.log('[+] 绕过 HostnameVerifier: ' + a);
            return;
        };
    } catch (e) {}

    // ==========================================
    // 5. 打印 / 监听 H5 与 Native 通信 (可选调试)
    // ==========================================
    hookClass("com.alipay.mobile.nebulax.engine.webview.viewwarp.NXWebChromeClient", function (NXWebChromeClient) {
        NXWebChromeClient.handleMsgFromJs.implementation = function (str1, str2) {
            if (str2 && str2.indexOf("h5container.message") !== -1) {
                console.log("[JSBridge Message] " + str2);
            }
            return this.handleMsgFromJs(str1, str2);
        };
        console.log("[+] Hook NXWebChromeClient.handleMsgFromJs 成功！");
    });
});