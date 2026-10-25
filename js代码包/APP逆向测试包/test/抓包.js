/*
 * 修复版：针对携程、字节系、阿里系底层网络栈
 * 解决 TypeError 报错，并增加 Native 函数搜索稳定性
 */

function bypassNativeSSL() {
    console.log("[*] 正在搜索 Native 层 SSL 校验函数...");

    // 1. 自动定位常见 SSL 校验函数
    var ssl_verify_result_list = [
        "SSL_get_verify_result",
        "SSL_CTX_set_custom_verify",
        "SSL_set_custom_verify",
        "SSL_CTX_set_verify",
        "SSL_set_verify"
    ];

    ssl_verify_result_list.forEach(function (funcName) {
        var addr = Module.findExportByName(null, funcName);
        if (addr) {
            try {
                Interceptor.attach(addr, {
                    onLeave: function (retval) {
                        console.log("[+] Native 层 Hook 命中: " + funcName + " -> 修改返回值为成功(0)");
                        retval.replace(0); // 强制让校验结果返回 0 (成功)
                    }
                });
            } catch (e) {
                console.log("[-] Hook " + funcName + " 失败: " + e);
            }
        }
    });

    // 2. 特别针对 libsscronet.so (携程/字节的核心库)
    // 很多时候导出名不叫 verify_callback，需要根据特征搜寻
    var targetSo = "libsscronet.so";
    var modules = Process.enumerateModules();
    var hasCronet = false;
    for (var i = 0; i < modules.length; i++) {
        if (modules[i].name.indexOf(targetSo) !== -1) {
            hasCronet = true;
            break;
        }
    }

    if (hasCronet) {
        console.log("[*] 检测到 " + targetSo + "，正在尝试暴力绕过...");
        // 尝试 Hook 可能存在的验证回调
        var cronetExports = Module.enumerateExports(targetSo);
        cronetExports.forEach(function (exp) {
            if (exp.name.indexOf("verify") !== -1 || exp.name.indexOf("Cert") !== -1) {
                try {
                    Interceptor.attach(exp.address, {
                        onLeave: function (retval) {
                            // 暴力让所有带 verify 关键字的函数返回 1 或 0 (根据经验通常是 1)
                            retval.replace(1);
                        }
                    });
                } catch (e) {}
            }
        });
    }
}

Java.perform(function () {
    console.log("--- 注入终极绕过脚本 (修复版) ---");

    // 1. Java 层：全面封杀 CertificatePinner
    try {
        var CertificatePinner = Java.use("okhttp3.CertificatePinner");
        CertificatePinner.check.overload('java.lang.String', 'java.util.List').implementation = function (p1, p2) {
            console.log("[+] 绕过 OkHttp Pinning (String, List): " + p1);
            return;
        };
        CertificatePinner.check.overload('java.lang.String', 'java.security.cert.Certificate').implementation = function (p1, p2) {
            console.log("[+] 绕过 OkHttp Pinning (String, Cert): " + p1);
            return;
        };
    } catch (e) {}

    // 2. Java 层：TrustManager 降级 (信任所有证书)
    try {
        var X509TrustManager = Java.use('javax.net.ssl.X509TrustManager');
        var SSLContext = Java.use('javax.net.ssl.SSLContext');
        var TrustManager = Java.registerClass({
            name: 'com.ctrip.bypass.TrustManager',
            implements: [X509TrustManager],
            methods: {
                checkClientTrusted: function (chain, authType) {},
                checkServerTrusted: function (chain, authType) {},
                getAcceptedIssuers: function () { return []; }
            }
        });
        var trustManagers = [TrustManager.$new()];
        SSLContext.init.overload('[javax.net.ssl.KeyManager', '[javax.net.ssl.TrustManager', 'java.security.SecureRandom').implementation = function (km, tm, sr) {
            console.log("[+] SSLContext.init Hooked -> 使用全信任 TrustManager");
            return this.init(km, trustManagers, sr);
        };
    } catch (e) {}

    // 3. 执行 Native Hook
    bypassNativeSSL();

    console.log("--- 脚本加载完成，请观察 Reqable ---");
});