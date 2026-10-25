'use strict';

// libmfw.so 11.4.9，IDA image base = 0。
// 默认使用低侵入模式：只 Hook 三个 JNI 边界，避免高频内部 Hook、巨型日志和
// Backtracer.ACCURATE 导致 EventSender 线程阻塞或触发应用主动终止。
const soName = 'libmfw.so';

const config = {
    // 将 maxStringLength 设为 Infinity (不截断) 或一个极大的数值 (如 100000)
    maxStringLength: Infinity, 
    printBacktrace: false,
    hookInternals: false,
    hookCertificateCheck: false
};

// JNI 注册表的真实对应关系：
// signEventData  -> 0x64880
// xAuthencode    -> 0x64484
// xPreAuthencode -> 0x642BC
const offsets = {
    signEventData: 0x64880,
    xAuthencode: 0x64484,
    xPreAuthencode: 0x642BC,
    signatureChecked: 0x64CCC,

    lookupAppSecret: 0x640E0,
    hmacSha1Init: 0x64D90,
    hmacSha1Final: 0x64EBC,
    sha1Update: 0x65798,
    base64EncodeHmac: 0x65A94,
    base64EncodeMd5Hex: 0x65C08,
    md5Update: 0x65DA8,
    md5Final: 0x66878,
    verifyAppCertificate: 0x66944,
    sha1OneShot: 0x67040
};

const attached = new Set();
const activeCalls = new Map();
let moduleBase = null;

function threadId() {
    return Process.getCurrentThreadId();
}

function setActive(kind) {
    activeCalls.set(threadId(), kind);
}

function isActive(kind) {
    return activeCalls.get(threadId()) === kind;
}

function clearActive(kind) {
    const id = threadId();
    if (activeCalls.get(id) === kind) activeCalls.delete(id);
}

function truncate(value) {
    if (value === null || value === undefined) return String(value);
    const text = String(value);
    if (text.length <= config.maxStringLength) return text;
    return text.slice(0, config.maxStringLength) + '\n... <已截断，总长度 ' + text.length + '>';
}

function readJString(handle) {
    if (!handle || handle.isNull()) return null;

    let chars = NULL;
    try {
        const env = Java.vm.getEnv();
        chars = env.getStringUtfChars(handle, NULL);
        if (!chars || chars.isNull()) return null;
        return chars.readCString();
    } catch (e) {
        return '<jstring 读取失败: ' + e + '>';
    } finally {
        if (chars && !chars.isNull()) {
            try {
                Java.vm.getEnv().releaseStringUtfChars(handle, chars);
            } catch (e) {}
        }
    }
}

function safeCString(address, length) {
    if (!address || address.isNull()) return null;
    try {
        return address.readCString(length || config.maxStringLength);
    } catch (e) {
        return null;
    }
}

function safeLength(value, maximum) {
    try {
        return Math.min(value.toUInt32(), maximum);
    } catch (e) {
        return 0;
    }
}

function bytesToHex(address, length) {
    if (!address || address.isNull() || length <= 0) return '';
    try {
        const bytes = new Uint8Array(address.readByteArray(length));
        let output = '';
        for (let i = 0; i < bytes.length; i++) {
            output += ('0' + bytes[i].toString(16)).slice(-2);
        }
        return output;
    } catch (e) {
        return '<字节读取失败: ' + e + '>';
    }
}

function printBacktrace(context) {
    if (!config.printBacktrace) return;

    try {
        // FUZZY 比 ACCURATE 对优化后的 arm64 Native 线程更稳定。
        console.log('[调用栈]\n' + Thread.backtrace(context, Backtracer.FUZZY)
            .slice(0, 16)
            .map(DebugSymbol.fromAddress)
            .join('\n'));
    } catch (e) {
        console.log('[-] 调用栈读取失败: ' + e);
    }
}

function attachOnce(name, offset, callbacks) {
    const address = moduleBase.add(offset);
    const key = address.toString();
    if (attached.has(key)) return;

    try {
        Interceptor.attach(address, callbacks);
        attached.add(key);
        console.log('[+] Hook ' + name + ' @ ' + address + ' (libmfw.so+0x' + offset.toString(16) + ')');
    } catch (e) {
        console.log('[-] Hook ' + name + ' 失败: ' + e);
    }
}

function hookJniEntrypoints() {
    // Java: signEventData(Context, String data, String timestamp, String expectedCertificate)
    // Native: Base64(lowercaseHex(MD5(fixedSecret + timestamp + data)))
    attachOnce('signEventData', offsets.signEventData, {
        onEnter(args) {
            this.data = readJString(args[3]);
            this.timestamp = readJString(args[4]);
            this.expectedCertificate = readJString(args[5]);
            setActive('signEventData');

            console.log('\n========== signEventData ==========' );
            console.log('[data] ' + truncate(this.data));
            console.log('[timestamp] ' + truncate(this.timestamp));
            console.log('[expectedCertificate] ' + truncate(this.expectedCertificate));
            console.log('[原文结构] 6f71d5b32422ac3525a96268edca48bb + timestamp + data');
            printBacktrace(this.context);
        },
        onLeave(retval) {
            console.log('[signEventData 输出] ' + truncate(readJString(retval)));
            clearActive('signEventData');
        }
    });

    // Java: xAuthencode(Context, String data, String secret, String packageName, boolean useProvidedSecret)
    // Native: Base64(HMAC-SHA1(key=data, message=appSecret + "&" + effectiveSecret))
    attachOnce('xAuthencode', offsets.xAuthencode, {
        onEnter(args) {
            this.data = readJString(args[3]);
            this.secret = readJString(args[4]);
            this.packageName = readJString(args[5]);
            this.useProvidedSecret = args[6].toInt32() !== 0;
            setActive('xAuthencode');

            console.log('\n========== xAuthencode ==========' );
            console.log('[data/HMAC key] ' + truncate(this.data));
            console.log('[secret] ' + truncate(this.secret));
            console.log('[packageName] ' + truncate(this.packageName));
            console.log('[useProvidedSecret] ' + this.useProvidedSecret);
            printBacktrace(this.context);
        },
        onLeave(retval) {
            console.log('[xAuthencode 输出] ' + truncate(readJString(retval)));
            clearActive('xAuthencode');
        }
    });

    // Java: xPreAuthencode(Context, String input, String expectedCertificate)
    // Native: lowercaseHex(SHA1(input))，固定输出 40 字符。
    attachOnce('xPreAuthencode', offsets.xPreAuthencode, {
        onEnter(args) {
            this.input = readJString(args[3]);
            this.expectedCertificate = readJString(args[4]);
            setActive('xPreAuthencode');

            console.log('\n========== xPreAuthencode ==========' );
            console.log('[input] ' + truncate(this.input));
            console.log('[expectedCertificate] ' + truncate(this.expectedCertificate));
            printBacktrace(this.context);
        },
        onLeave(retval) {
            console.log('[xPreAuthencode 输出/SHA1 hex] ' + truncate(readJString(retval)));
            clearActive('xPreAuthencode');
        }
    });

    attachOnce('signatureChecked', offsets.signatureChecked, {
        onLeave(retval) {
            console.log('[signatureChecked] ' + (retval.toInt32() !== 0));
        }
    });
}

function hookAlgorithmInternals() {
    attachOnce('lookup_app_secret', offsets.lookupAppSecret, {
        onEnter(args) {
            this.enabled = isActive('xAuthencode');
            if (this.enabled) this.packageName = safeCString(args[0], 128);
        },
        onLeave(retval) {
            if (!this.enabled) return;
            console.log('[appSecret] package=' + this.packageName + ', value=' + safeCString(retval, 128));
        }
    });

    attachOnce('signEventData md5_update', offsets.md5Update, {
        onEnter(args) {
            if (!isActive('signEventData')) return;
            const length = safeLength(args[2], 0x100000);
            console.log('[MD5 原文长度] ' + length);
            console.log('[MD5 原文] ' + truncate(safeCString(args[1], Math.min(length + 1, config.maxStringLength))));
        }
    });

    attachOnce('signEventData md5_final', offsets.md5Final, {
        onEnter(args) {
            this.enabled = isActive('signEventData');
            if (this.enabled) this.output = args[0];
        },
        onLeave() {
            if (this.enabled) console.log('[MD5 摘要] ' + bytesToHex(this.output, 16));
        }
    });

    attachOnce('signEventData Base64', offsets.base64EncodeMd5Hex, {
        onEnter(args) {
            this.enabled = isActive('signEventData');
            if (!this.enabled) return;
            const length = safeLength(args[1], 64);
            console.log('[Base64 前 MD5 hex] ' + safeCString(args[0], length + 1));
        },
        onLeave(retval) {
            if (this.enabled) console.log('[Base64 结果] ' + safeCString(retval, 128));
        }
    });

    attachOnce('xPreAuthencode SHA1', offsets.sha1OneShot, {
        onEnter(args) {
            this.enabled = isActive('xPreAuthencode');
            if (!this.enabled) return;
            this.output = args[1];
            const length = safeLength(args[2], 0x100000);
            console.log('[SHA1 原文长度] ' + length);
        },
        onLeave() {
            if (this.enabled) console.log('[SHA1 摘要] ' + bytesToHex(this.output, 20));
        }
    });

    attachOnce('xAuthencode hmac_sha1_init', offsets.hmacSha1Init, {
        onEnter(args) {
            if (!isActive('xAuthencode')) return;
            const length = safeLength(args[2], 0x100000);
            console.log('[HMAC key] ' + truncate(safeCString(args[1], Math.min(length + 1, config.maxStringLength))));
        }
    });

    attachOnce('xAuthencode sha1_update', offsets.sha1Update, {
        onEnter(args) {
            if (!isActive('xAuthencode')) return;
            const length = safeLength(args[2], 0x100000);
            if (length === 64) return;
            console.log('[HMAC message] ' + truncate(safeCString(args[1], Math.min(length + 1, config.maxStringLength))));
        }
    });

    attachOnce('xAuthencode hmac_sha1_final', offsets.hmacSha1Final, {
        onEnter(args) {
            this.enabled = isActive('xAuthencode');
            if (this.enabled) this.output = args[1];
        },
        onLeave() {
            if (this.enabled) console.log('[HMAC-SHA1 摘要] ' + bytesToHex(this.output, 20));
        }
    });

    attachOnce('xAuthencode Base64', offsets.base64EncodeHmac, {
        onEnter(args) {
            this.enabled = isActive('xAuthencode');
        },
        onLeave(retval) {
            if (this.enabled) console.log('[HMAC Base64] ' + safeCString(retval, 128));
        }
    });
}

function hookCertificateCheck() {
    attachOnce('verify_app_certificate', offsets.verifyAppCertificate, {
        onLeave(retval) {
            console.log('[证书校验结果] ' + (retval.toInt32() !== 0));
        }
    });
}

function installHooks() {
    const module = Process.findModuleByName(soName);
    if (!module) return false;

    moduleBase = module.base;
    console.log('[+] 找到 ' + soName + ': base=' + moduleBase + ', size=0x' + module.size.toString(16));
    console.log('[*] 低侵入模式：backtrace=' + config.printBacktrace +
        ', internals=' + config.hookInternals +
        ', certificate=' + config.hookCertificateCheck);

    hookJniEntrypoints();
    if (config.hookInternals) hookAlgorithmInternals();
    if (config.hookCertificateCheck) hookCertificateCheck();
    console.log('[+] Hook 安装完成');
    return true;
}

setImmediate(function () {
    let attempts = 0;
    const timer = setInterval(function () {
        attempts++;
        if (installHooks() || attempts >= 60) {
            clearInterval(timer);
            if (!moduleBase) console.log('[-] 等待 libmfw.so 超时');
        }
    }, 500);
});

// 建议先以前台 attach 方式验证稳定性：
// frida -U -n com.mfw.roadbook -l 完整加密.js
// 确认稳定后再使用 spawn：
// frida -U -f com.mfw.roadbook -l 完整加密.js
