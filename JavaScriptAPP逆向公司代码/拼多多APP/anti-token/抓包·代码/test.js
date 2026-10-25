'use strict';

// ========== 前置：兼容处理+反调试 ==========
function getNativeFunction(name, retType, argTypes) {
    // 兼容不同系统的函数查找方式
    const addr = Module.findExportByName(null, name) || Module.findExportByName('libc.so', name);
    if (!addr) return null;
    try {
        return new NativeFunction(addr, retType, argTypes);
    } catch (e) {
        return null;
    }
}

// ========== 1. Hook memcmp（兼容版） ==========
setImmediate(() => {
    try {
        const memcmp = getNativeFunction('memcmp', 'int', ['pointer', 'pointer', 'size_t']);
        if (!memcmp) {
            console.log('[-] 未找到memcmp，跳过Hook');
            return;
        }
        const memcmpAddr = memcmp.address;
        Interceptor.replace(memcmpAddr, new NativeCallback((ptr1, ptr2, size) => {
            if (size === 64 || size === 16 || size === 32) { // 覆盖所有哈希长度
                console.log(`[+] 强制证书哈希匹配成功（长度：${size}）`);
                return 0;
            }
            return memcmp(ptr1, ptr2, size);
        }, 'int', ['pointer', 'pointer', 'size_t']));
        console.log('[+] memcmp Hook 完成');
    } catch (e) {
        console.log(`[-] memcmp Hook 失败（兼容模式）: ${e.message}`);
    }
});

// ========== 2. Hook libpdd_secure.so（兼容版：不依赖sections） ==========
setImmediate(() => {
    try {
        const targetModule = Process.findModuleByName('libpdd_secure.so');
        if (!targetModule) {
            console.log('[-] 未找到 libpdd_secure.so');
            return;
        }
        // 不依赖sections，直接扫描模块地址范围
        const startAddr = targetModule.base;
        const endAddr = targetModule.base.add(targetModule.size);
        let hookCount = 0;

        // 扫描ARM64函数开头（兼容不同指令）
        for (let addr = startAddr; addr.compare(endAddr) < 0; addr = addr.add(4)) {
            try {
                const insn = Instruction.parse(addr);
                if (insn.toString().startsWith('stp x29, x30') || insn.toString().startsWith('mov x29, sp')) {
                    Interceptor.attach(addr, {
                        onLeave: (retval) => {
                            retval.replace(0);
                        }
                    });
                    hookCount++;
                }
            } catch (e) {}
        }
        console.log(`[+] Hook ${targetModule.name} 共 ${hookCount} 个函数`);
    } catch (e) {
        console.log(`[-] libpdd_secure.so Hook 失败: ${e.message}`);
    }
});

// ========== 3. Java层（极简兜底版：不依赖重载） ==========
Java.perform(() => {
    try {
        // 方案1：直接替换X509TrustManager的实现（最底层）
        const TrustManagerFactory = Java.use('javax.net.ssl.TrustManagerFactory');
        const TrustManager = Java.use('javax.net.ssl.TrustManager');
        const X509TrustManager = Java.use('javax.net.ssl.X509TrustManager');

        // 创建空TrustManager
        const EmptyTrustManager = Java.registerClass({
            name: 'com.pdd.EmptyTrustManager',
            implements: [X509TrustManager],
            methods: {
                checkClientTrusted: function (chain, authType) {},
                checkServerTrusted: function (chain, authType) {},
                getAcceptedIssuers: function () { return []; }
            }
        });

        // 替换所有SSLContext的TrustManager
        const SSLContext = Java.use('javax.net.ssl.SSLContext');
        SSLContext.init.overload('[Ljavax.net.ssl.KeyManager;', '[Ljavax.net.ssl.TrustManager;', 'java.security.SecureRandom').implementation = function (km, tm, sr) {
            this.init(km, [EmptyTrustManager.$new()], sr);
        };
        console.log('[+] 全局替换SSLContext TrustManager完成');
        const HostnameVerifier = Java.use('javax.net.ssl.HostnameVerifier');
        HostnameVerifier.verify.implementation = function () {
            return true;
        };
        console.log('[+] 全局信任所有主机名完成');
        // 方案2：直接修改OkHttpClient的SSLSocketFactory（跳过所有开关）
        const OkHttpClient = Java.use('okhttp3.OkHttpClient');
        OkHttpClient.$init.overload('okhttp3.OkHttpClient$b').implementation = function (builder) {
            this.$init(builder);
            // 强制替换为信任所有证书的SSLSocketFactory
            const sslContext = SSLContext.getInstance('TLS');
            sslContext.init(null, [EmptyTrustManager.$new()], null);
            this.f79586m = sslContext.getSocketFactory();
            // 清空证书固定
            try {
                const CertPinner = Java.use('okhttp3.h');
                this.f79590q = CertPinner.f79759c;
            } catch (e) {}
        };
        console.log('[+] OkHttpClient SSL配置替换完成');
    } catch (e) {
        console.log(`[-] Java层Hook失败: ${e.message}`);
    }
});