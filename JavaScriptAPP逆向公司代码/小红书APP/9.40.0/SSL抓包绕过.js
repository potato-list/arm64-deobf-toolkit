// ============================================================================
// 小红书 APP 9.40.0 SSL 证书校验完整绕过脚本
// 目标 SO: libcronet.114.0.5735.38.so (Cronet/Chromium 网络栈)
// 用途: 配合 mitmproxy/Charles/HttpCanary 抓 HTTPS 包
// 覆盖层级: BoringSSL→CertVerifyProc→Android JNI→Java TrustManager (全链路)
// 用法: frida -U -f com.xingin.xhs -l SSL抓包绕过.js --no-pause
// ============================================================================

var soName = "libcronet.114.0.5735.38.so";

// ==================== 1. Native 层 Hook ====================
function waitForSo(cb) {
    var base = Module.findBaseAddress(soName);
    if (base) { cb(base); return; }
    console.log("[*] 等待 " + soName + " 加载...");
    var dlopen = Module.findExportByName(null, "android_dlopen_ext") ||
                 Module.findExportByName(null, "dlopen");
    if (!dlopen) { console.log("[!] dlopen 未找到"); return; }
    Interceptor.attach(dlopen, {
        onEnter: function (args) { this.path = args[0].readCString(); },
        onLeave: function (retval) {
            if (this.path && this.path.indexOf(soName) >= 0) {
                var b = Module.findBaseAddress(soName);
                if (b) cb(b);
            }
        }
    });
}

function hookNative(base) {
    console.log("[+] " + soName + " base = " + base);

    // ① bypass_getter @ 0x27B124
    //    读取 enable_public_key_pinning_bypass_for_local_trust_anchors 标志
    //    原返回 0 = 不信任用户证书; 改为 1 = 信任 local trust anchor (绕过 pinning)
    try {
        Interceptor.attach(base.add(0x27B124), {
            onLeave: function (retval) { retval.replace(1); }
        });
        console.log("[+] ① bypass_getter @ 0x27B124 → 返回 1 (允许用户证书绕过 pinning)");
    } catch (e) { console.log("[-] ① bypass_getter hook 失败: " + e); }

    // ② CertVerifyProc::Verify @ 0x329850 (cert_verify_proc.cc:480)
    //    Chromium 证书验证核心入口,返回 net_error (0=OK, 非0=错误码)
    //    改为 0 = 证书链验证通过 (这是最关键的一层,等价于抖音的 ssl_verify_peer_cert)
    try {
        Interceptor.attach(base.add(0x329850), {
            onLeave: function (retval) {
                if (retval.toInt32() !== 0) {
                    console.log("[+] ② CertVerifyProc 原返回 " + retval + " → 改为 0 (OK)");
                    retval.replace(0);
                }
            }
        });
        console.log("[+] ② CertVerifyProc::Verify @ 0x329850 → 返回 0 (证书链验证 OK)");
    } catch (e) { console.log("[-] ② CertVerifyProc hook 失败: " + e); }

    // ③ 公钥 pinning 校验 @ 0x271634
    //    比对证书公钥 SHA256 与白名单,返回 1=通过, 0=拒绝
    //    失败日志: "Rejecting public key chain for domain ..."
    try {
        Interceptor.attach(base.add(0x271634), {
            onLeave: function (retval) {
                if (retval.toInt32() !== 1) retval.replace(1);
            }
        });
        console.log("[+] ③ 公钥 pinning 校验 @ 0x271634 → 返回 1 (pin 通过)");
    } catch (e) { console.log("[-] ③ 公钥 pinning hook 失败: " + e); }

    // ④ HPKP 强制校验入口 @ 0x271074 (transport_security_state.cc)
    //    源码路径: ../../net/http/transport_security_state.cc
    //    返回 1 = 校验通过
    try {
        Interceptor.attach(base.add(0x271074), {
            onLeave: function (retval) {
                if (retval.toInt32() !== 1) retval.replace(1);
            }
        });
        console.log("[+] ④ HPKP 强制校验 @ 0x271074 → 返回 1 (HPKP 通过)");
    } catch (e) { console.log("[-] ④ HPKP hook 失败: " + e); }

    // ⑤ AndroidCertVerifyResult 处理 @ 0x46BCE4
    //    解析 Java 层返回的 AndroidCertVerifyResult 对象
    //    a2 = status (int*, 0=OK), a3 = is_issued_by_known_root (bool*)
    //    强制 status=0, is_known_root=true (双保险,防止 CertVerifyProc 被 short-circuit)
    try {
        Interceptor.attach(base.add(0x46BCE4), {
            onEnter: function (args) {
                this.statusPtr = args[1];      // int* status
                this.isRootPtr = args[2];      // bool* is_issued_by_known_root
            },
            onLeave: function (retval) {
                try {
                    this.statusPtr.writeU32(0);  // status = 0 (OK)
                    this.isRootPtr.writeU8(1);   // is_issued_by_known_root = true
                    console.log("[+] ⑤ AndroidCertVerifyResult 强制 status=0, is_known_root=true");
                } catch (e) { /* 指针可能无效,忽略 */ }
            }
        });
        console.log("[+] ⑤ AndroidCertVerifyResult @ 0x46BCE4 → status=0, is_known_root=true");
    } catch (e) { console.log("[-] ⑤ AndroidCertVerifyResult hook 失败: " + e); }

    console.log("[+] Native 层全部 hook 安装完成");
}

// ==================== 2. Java 层 Hook ====================
function hookJava() {
    Java.perform(function () {
        console.log("[*] 开始安装 Java 层 hook...");

        // ⑥ Cronet 的 AndroidNetworkLibrary.verifyServerCertificates
        //    native 层 sub_46E7A4 通过 JNI 调用此方法,返回 AndroidCertVerifyResult
        //    这是 Cronet 在 Android 上的证书验证最终入口
        try {
            // 类名可能随版本变化,尝试多个候选
            var candidates = [
                "org.chromium.net.apiimpl.AndroidNetworkLibrary",
                "org.chromium.net.AndroidNetworkLibrary"
            ];
            var hooked = false;
            for (var i = 0; i < candidates.length && !hooked; i++) {
                try {
                    var ANL = Java.use(candidates[i]);
                    // verifyServerCertificates(byte[][] chain, String authType, String host)
                    // 返回 AndroidCertVerifyResult
                    var methods = ANL.class.getDeclaredMethods();
                    for (var j = 0; j < methods.length; j++) {
                        var m = methods[j];
                        if (m.getName().indexOf("verifyServerCertificates") === 0 ||
                            m.getName().indexOf("verifyServerCert") === 0) {
                            console.log("[+] 找到 Java 方法: " + candidates[i] + "." + m.getName());
                            hooked = true;
                        }
                    }
                    if (hooked) {
                        // 尝试 hook 所有重载
                        try {
                            ANL.verifyServerCertificates.overloads.forEach(function (overload) {
                                overload.implementation = function () {
                                    console.log("[+] ⑥ verifyServerCertificates 放行");
                                    // 构造成功结果 (需要拿到 AndroidCertVerifyResult 类)
                                    try {
                                        var ResultCls = Java.use("org.chromium.net.AndroidCertVerifyResult");
                                        // status=0(OK), isIssuedByKnownRoot=true, chain=传入的证书链
                                        var chain = arguments[0];
                                        return ResultCls.$new(0, true, chain);
                                    } catch (e2) {
                                        console.log("[!] 构造 Result 失败,走原方法: " + e2);
                                        return this.verifyServerCertificates.apply(this, arguments);
                                    }
                                };
                            });
                            console.log("[+] ⑥ " + candidates[i] + ".verifyServerCertificates 已绕过");
                        } catch (e3) {
                            console.log("[!] hook 重载失败: " + e3);
                        }
                    }
                } catch (e) { /* 类不存在,继续尝试 */ }
            }
            if (!hooked) console.log("[!] 未找到 AndroidNetworkLibrary,跳过 ⑥");
        } catch (e) { console.log("[-] ⑥ AndroidNetworkLibrary hook 失败: " + e); }

        // ⑦ 通用 TrustManager 绕过 (兜底,处理非 Cronet 的 HTTPS 请求)
        try {
            var X509TrustManager = Java.use("javax.net.ssl.X509TrustManager");
            var SSLContext = Java.use("javax.net.ssl.SSLContext");
            var TrustManager = Java.registerClass({
                name: "com.frida.TrustAllManager",
                implements: [X509TrustManager],
                methods: {
                    checkClientTrusted: function (chain, authType) {},
                    checkServerTrusted: function (chain, authType) {},
                    getAcceptedIssuers: function () { return []; }
                }
            });
            SSLContext.init.overload(
                "[Ljavax.net.ssl.KeyManager;",
                "[Ljavax.net.ssl.TrustManager;",
                "java.security.SecureRandom"
            ).implementation = function (km, tm, sr) {
                console.log("[+] ⑦ SSLContext.init 替换 TrustManager");
                this.init(km, [TrustManager.$new()], sr);
            };
            console.log("[+] ⑦ SSLContext.init TrustManager 替换已安装");
        } catch (e) { console.log("[-] ⑦ TrustManager hook 失败: " + e); }

        // ⑧ OkHttp CertificatePinner (处理 OkHttp 自带的 pinning,小红书部分 SDK 用 OkHttp)
        try {
            var CertificatePinner = Java.use("okhttp3.CertificatePinner");
            CertificatePiner.check.overload("java.lang.String", "java.util.List").implementation = function (host, peerCertificates) {
                console.log("[+] ⑧ OkHttp CertificatePinner.check 放行: " + host);
                return;
            };
            console.log("[+] ⑧ OkHttp CertificatePinner 已绕过");
        } catch (e) { /* 小红书可能不用 OkHttp,忽略 */ }

        // ⑨ Android Conscrypt TrustManager (Android 7+ 默认 TLS 实现)
        try {
            var TrustManagerImpl = Java.use("com.android.org.conscrypt.TrustManagerImpl");
            TrustManagerImpl.checkTrustedRecursive.implementation = function (chain, authType, host, clientAuth, ocspData, tlsSctData) {
                console.log("[+] ⑨ Conscrypt TrustManagerImpl.checkTrustedRecursive 放行: " + host);
                return Java.use("java.util.ArrayList").$new();
            };
            console.log("[+] ⑨ Conscrypt TrustManagerImpl 已绕过");
        } catch (e) { /* 部分版本无此类,忽略 */ }

        console.log("[+] Java 层 hook 安装完成");
    });
}

// ==================== 3. 启动 ====================
console.log("============================================");
console.log("小红书 SSL 证书校验绕过脚本 v1.0");
console.log("目标: " + soName);
console.log("覆盖: Native(5点) + Java(4点) = 9 处 hook");
console.log("============================================");

// Java 层立即安装 (App 启动时 Java 层先就绪)
hookJava();

// Native 层等 SO 加载后安装
waitForSo(hookNative);

console.log("[*] 脚本已启动,等待网络请求触发校验...");


// frida -Uf com.xingin.xhs -l SSL抓包绕过.js


