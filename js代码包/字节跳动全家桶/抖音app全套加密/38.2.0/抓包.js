Java.perform(function () {
    const Color = { RESET: "\x1b[0m", RED: "\x1b[31m", GREEN: "\x1b[32m", YELLOW: "\x1b[33m", BLUE: "\x1b[34m" };
    function log(msg, color) { console.log(color + msg + Color.RESET); }

    log("[*] 启动全方位 SSL Unpinning 绕过...", Color.BLUE);

    // --- 1. 绕过 Java 层校验 (OkHttp / TrustManager / Hostname) ---
    function bypassJava() {
        try {
            var CertificatePinner = Java.use("okhttp3.CertificatePinner");
            CertificatePinner.check.overload('java.lang.String', 'java.util.List').implementation = function (h, l) { return; };
            CertificatePinner.check.overload('java.lang.String', '[Ljava.security.cert.Certificate;').implementation = function (h, l) { return; };
        } catch (e) {}

        try {
            var X509TrustManager = Java.use('javax.net.ssl.X509TrustManager');
            var SSLContext = Java.use('javax.net.ssl.SSLContext');
            var TrustManager = Java.registerClass({
                name: 'com.bypass.CustomTrustManager',
                implements: [X509TrustManager],
                methods: {
                    checkClientTrusted: function (chain, authType) {},
                    checkServerTrusted: function (chain, authType) {},
                    getAcceptedIssuers: function () { return []; }
                }
            });
            var PreparedTrustManagers = [TrustManager.$new()];
            SSLContext.init.overload('[Ljavax.net.ssl.KeyManager;', '[Ljavax.net.ssl.TrustManager;', 'java.security.SecureRandom').implementation = function (km, tm, sr) {
                log("[+] 已替换 SSLContext TrustManager (强制信任)", Color.GREEN);
                this.init(km, PreparedTrustManagers, sr);
            };
        } catch (e) {}

        try {
            var HostnameVerifier = Java.use("javax.net.ssl.HostnameVerifier");
            HostnameVerifier.verify.implementation = function (h, s) { return true; };
        } catch (e) {}
    }

    // --- 2. 针对 Native 层 libsscronet.so 的绕过 ---
    function hook_native_logic() {
        var moduleName = "libsscronet.so";
        var m = Process.findModuleByName(moduleName);

        if (m) {
            log("[!] 发现 " + moduleName + "，地址: " + m.base + "，开始注入...", Color.YELLOW);

            // 常见的 BoringSSL 符号名
            var symbols = [
                "SSL_CTX_set_custom_verify",
                "SSL_set_custom_verify",
                "SSL_get_verify_result",
                "verify_callback"
            ];

            symbols.forEach(function(symbol) {
                var addr = Module.findExportByName(moduleName, symbol);
                if (addr) {
                    try {
                        Interceptor.replace(addr, new NativeCallback(function () {
                            log("[+] 已拦截 Native 校验函数: " + symbol, Color.GREEN);
                            return 0;
                        }, 'int', ['pointer', 'int', 'pointer'])); // 补全了参数类型定义
                    } catch(e) {
                        // 某些符号可能无法 replace，尝试 attach
                        Interceptor.attach(addr, {
                            onLeave: function(retval) { retval.replace(0); }
                        });
                    }
                }
            });
        }
    }

    // --- 3. 修复后的 dlopen 监听逻辑 ---
    // --- 3. 增强版的 dlopen 监听逻辑 ---
    function monitorDlopen() {
        // 尝试获取各种可能的 dlopen 变体
        var dlopenPtr = Module.findExportByName(null, "dlopen");
        var androidDlopenExtPtr = Module.findExportByName(null, "android_dlopen_ext");

        var handleDlopen = function(pathPtr) {
            try {
                if (pathPtr && !pathPtr.isNull()) {
                    // 使用 readUtf8String 或 readCString，并捕获异常
                    var path = null;
                    try {
                        path = pathPtr.readCString();
                    } catch (e) {
                        try {
                            path = pathPtr.readUtf8String();
                        } catch (e2) {
                            // 如果还是读不了，说明可能不是合法的字符串指针，跳过
                            return;
                        }
                    }

                    if (path && path.indexOf("libsscronet.so") !== -1) {
                        log("[*] 检测到 libsscronet.so 正在加载...", Color.YELLOW);
                        // 稍微延迟，确保 so 映射完成
                        setTimeout(hook_native_logic, 1000);
                    }
                }
            } catch (err) {
                // 防止脚本因为读取指针失败而崩溃
            }
        };

        if (dlopenPtr) {
            Interceptor.attach(dlopenPtr, {
                onEnter: function (args) { handleDlopen(args[0]); }
            });
        }
        if (androidDlopenExtPtr) {
            Interceptor.attach(androidDlopenExtPtr, {
                onEnter: function (args) { handleDlopen(args[0]); }
            });
        }
    }

    // 执行
    bypassJava();
    monitorDlopen();
    hook_native_logic();

    log("[*] 脚本修复完毕，请观察是否输出 Native 拦截日志。", Color.BLUE);
});