// 小红书SSL Pinning绕过 + 证书校验放行 完整脚本
Java.perform(function() {
    console.log("=== 开始绕过小红书SSL Pinning ===");

    // ========== 1. 绕过系统层证书校验（TrustManager） ==========
    try {
        var TrustManagerImpl = Java.use("com.android.org.conscrypt.TrustManagerImpl");
        
        // Hook checkTrusted 所有重载，强制放行
        TrustManagerImpl.checkTrusted.overload(
            "[Ljava.security.cert.X509Certificate;", 
            "java.lang.String", 
            "javax.net.ssl.SSLSession", 
            "javax.net.ssl.SSLParameters", 
            "boolean"
        ).implementation = function(chain, authType, sslSession, sslParams, isClient) {
            console.log("\n[系统层] 触发证书校验，强制放行");
            console.log("目标域名：", sslSession ? sslSession.getPeerHost() : "未知");
            // 直接返回null，跳过所有校验（核心：不执行原方法）
            return null;
        };

        TrustManagerImpl.checkTrusted.overload(
            "[Ljava.security.cert.X509Certificate;", 
            "[B", 
            "[B", 
            "java.lang.String", 
            "java.lang.String", 
            "boolean"
        ).implementation = function(chain, arg2, arg3, arg4, arg5, isClient) {
            console.log("\n[系统层] 触发备用证书校验，强制放行");
            return null;
        };
        console.log("✅ 系统层TrustManager Hook成功");
    } catch (e) {
        console.log("❌ 系统层TrustManager Hook失败：", e.message);
    }

    // ========== 2. 绕过OkHttp的SSL Pinning（核心） ==========
    try {
        // Hook OkHttp3的CertificatePinner（证书固定器）
        var CertificatePinner = Java.use("okhttp3.CertificatePinner");
        CertificatePinner.check.overload(
            "java.lang.String", 
            "java.util.List"
        ).implementation = function(hostname, certificates) {
            console.log("\n[OkHttp] 触发SSL Pinning校验，强制放行");
            console.log("被校验的域名：", hostname);
            // 空实现，跳过Pin校验
            return;
        };

        // 兼容OkHttp的其他check重载
        var overloads = CertificatePinner.check.overloads;
        for (var i = 0; i < overloads.length; i++) {
            CertificatePinner.check.overloads[i].implementation = function() {
                console.log("[OkHttp] 触发其他SSL Pinning校验，强制放行");
                return;
            };
        }
        console.log("✅ OkHttp SSL Pinning Hook成功");
    } catch (e) {
        console.log("❌ OkHttp SSL Pinning Hook失败：", e.message);
    }

    // ========== 3. 绕过OkHttp的SSL Socket校验 ==========
    try {
        var SSLSocketFactory = Java.use("okhttp3.internal.platform.ConscryptPlatform");
        SSLSocketFactory.configureSslSocket.implementation = function(sslSocket) {
            console.log("[OkHttp] 配置SSL Socket，跳过校验");
            return sslSocket;
        };
        console.log("✅ OkHttp SSL Socket Hook成功");
    } catch (e) {
        console.log("❌ OkHttp SSL Socket Hook失败：", e.message);
    }

    // ========== 4. 屏蔽代理检测（可选） ==========
    try {
        var Proxy = Java.use("java.net.Proxy");
        var ProxySelector = Java.use("java.net.ProxySelector");
        ProxySelector.getDefault.implementation = function() {
            var selector = this.getDefault();
            // 重写select方法，返回直连（或保留代理）
            selector.select.implementation = function(uri) {
                console.log("[代理检测] 屏蔽代理检测，放行代理");
                return Java.use("java.util.Collections").singletonList(Proxy.NO_PROXY);
            };
            return selector;
        };
        console.log("✅ 代理检测屏蔽成功");
    } catch (e) {
        console.log("❌ 代理检测屏蔽失败：", e.message);
    }

    console.log("=== SSL Pinning绕过脚本加载完成 ===");
});


// frida -U -n 小红书 -l test.js

