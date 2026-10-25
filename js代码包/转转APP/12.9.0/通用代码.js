// ==================== 配置区（已按 IDA MCP 修正） ====================
// 当前 IDA 分析样本：libsignLib.so（转转 12.9.0）
const soName = "libsignLib.so";
const offsets = {
    getSign: 0xED94,          // Java_com_zhuanzhuan_sign_SignUtil_getSign
    getMD5: 0xEAF8,           // _Z6getMD5P7_JNIEnvP11_jbyteArray
    getAppSignSha1: 0xDF88    // _Z17get_app_sign_sha1P7_JNIEnvP8_jobject
};
const ENABLE_BACKTRACE = false;

// 由反编译得到的核心算法（用于核对日志）：
// 1) 校验 app 签名 SHA1 == 57245B122E927B9DDD4B01CD67B9202B96C3ABED
// 2) dataBytes = inputStr.getBytes("-8")utf
// 3) deviceBytes = getDeviceId().getBytes("utf-8")
// 4) mix[i] = dataBytes[i] ^ deviceBytes[(2*i+1) % deviceBytes.length]
// 5) finalBytes = mix + "smiletozz"
// 6) sign = MD5(finalBytes).toLowerCaseHex(32)

function ptrHex(p) {
    return "0x" + p.toString(16);
}

function bytesToHex(byteArray) {
    const out = [];
    for (let i = 0; i < byteArray.length; i++) {
        let b = byteArray[i];
        if (b < 0) b += 256;
        out.push((b < 16 ? "0" : "") + b.toString(16));
    }
    return out.join("");
}

function safeReadCString(p) {
    try {
        if (!p || p.isNull()) return null;
        return p.readCString();
    } catch (e) {
        return null;
    }
}

function jstringToString(jstrPtr) {
    if (!jstrPtr || jstrPtr.isNull()) return null;
    try {
        const env = Java.vm.tryGetEnv();
        if (!env) return null;
        const isCopy = Memory.alloc(1);
        const cStr = env.getStringUtfChars(jstrPtr, isCopy);
        if (!cStr || cStr.isNull()) return null;
        const out = cStr.readCString();
        env.releaseStringUtfChars(jstrPtr, cStr);
        return out;
    } catch (e) {
        return null;
    }
}

function jbyteArrayToHex(arrPtr) {
    if (!arrPtr || arrPtr.isNull()) return null;
    try {
        const env = Java.vm.tryGetEnv();
        if (!env) return null;
        const length = env.getArrayLength(arrPtr);
        if (!length || length <= 0) return "";
        const isCopy = Memory.alloc(1);
        const elems = env.getByteArrayElements(arrPtr, isCopy);
        if (!elems || elems.isNull()) return null;
        const bytes = Memory.readByteArray(elems, length);
        env.releaseByteArrayElements(arrPtr, elems, 0);
        if (!bytes) return null;
        return bytesToHex(new Int8Array(bytes));
    } catch (e) {
        return null;
    }
}

function parseKvFromEncodedQuery(s) {
    if (!s) return [];
    const parts = s.split("&");
    const out = [];
    for (let i = 0; i < parts.length; i++) {
        const kv = parts[i];
        if (!kv) continue;
        const idx = kv.indexOf("=");
        let k = kv;
        let v = "";
        if (idx >= 0) {
            k = kv.slice(0, idx);
            v = kv.slice(idx + 1);
        }
        try { k = decodeURIComponent(k); } catch (e) {}
        try { v = decodeURIComponent(v); } catch (e) {}
        out.push({ key: k, value: v });
    }
    return out;
}

function printParsedParams(raw) {
    const items = parseKvFromEncodedQuery(raw);
    if (!items.length) {
        console.log("[getSign] params: <empty>");
        return;
    }
    console.log("[getSign] params(" + items.length + "):");
    for (let i = 0; i < items.length; i++) {
        console.log("  - " + items[i].key + " = " + items[i].value);
    }
}

function printBacktrace(ctx, title) {
    try {
        const bt = Thread.backtrace(ctx, Backtracer.FUZZY)
            .map(function (addr) {
                const mod = Process.findModuleByAddress(addr);
                if (!mod) return addr.toString();
                return mod.name + "!" + addr.sub(mod.base);
            })
            .join("\n");
        console.log("[*] " + title + " 调用栈:\n" + bt);
    } catch (e) {}
}

function hookAlgorithmChain() {
    const mod = Process.findModuleByName(soName);
    if (!mod) {
        console.error("[-] 未找到模块: " + soName);
        return;
    }

    const getSignPtr = mod.base.add(offsets.getSign);
    const getMD5Ptr = mod.base.add(offsets.getMD5);
    const getAppSignSha1Ptr = mod.base.add(offsets.getAppSignSha1);

    console.log("[+] 模块基址:", mod.base);
    console.log("[+] getSign      @", getSignPtr, "(off", ptrHex(offsets.getSign), ")");
    console.log("[+] getMD5       @", getMD5Ptr, "(off", ptrHex(offsets.getMD5), ")");
    console.log("[+] getAppSign   @", getAppSignSha1Ptr, "(off", ptrHex(offsets.getAppSignSha1), ")");

    // 1) 证书签名校验链
    Interceptor.attach(getAppSignSha1Ptr, {
        onEnter: function (args) {
            this.ctx = args[1];
            console.log("\n================ [get_app_sign_sha1] ================");
            console.log("[get_app_sign_sha1] arg0(JNIEnv*):", args[0], "arg1(context):", args[1]);
        },
        onLeave: function (retval) {
            const sha1 = safeReadCString(retval);
            console.log("[get_app_sign_sha1] ctx:", this.ctx);
            console.log("[get_app_sign_sha1] sha1:", sha1);
            if (sha1 === "57245B122E927B9DDD4B01CD67B9202B96C3ABED") {
                console.log("[get_app_sign_sha1] [+] 签名白名单校验通过");
            }
        }
    });

    // 2) 最终 MD5 输入（finalBytes）和输出
    Interceptor.attach(getMD5Ptr, {
        onEnter: function (args) {
            this.inputHex = jbyteArrayToHex(args[1]);
            console.log("\n==================== [getMD5] ====================");
            console.log("[getMD5] arg0(JNIEnv*):", args[0], "arg1(byteArray):", args[1]);
            console.log("[getMD5] input(byte[]) hex:", this.inputHex);
            if (this.inputHex && this.inputHex.endsWith("736d696c65746f7a7a")) {
                console.log("[getMD5] [+] 尾部命中常量 smiletozz");
            }
        },
        onLeave: function (retval) {
            const md5Text = jstringToString(retval);
            console.log("[getMD5] output(md5):", md5Text);
        }
    });

    // 3) 总入口：记录入参与最终 sign
    Interceptor.attach(getSignPtr, {
        onEnter: function (args) {
            this.inStr = jstringToString(args[2]);
            this.ctx = args[3];
            console.log("\n==================== [getSign] ====================");
            console.log("[getSign] arg0(JNIEnv*):", args[0], "arg1(clazz/obj):", args[1], "arg2(input jstring):", args[2], "arg3(context):", args[3]);
            console.log("[getSign] input:", this.inStr);
            printParsedParams(this.inStr);
            if (ENABLE_BACKTRACE) {
                printBacktrace(this.context, "getSign");
            }
        },
        onLeave: function (retval) {
            const sign = jstringToString(retval);
            console.log("[getSign] ctx:", this.ctx);
            console.log("[getSign] output sign:", sign);
        }
    });

    console.log("[*] 算法链路 Hook 已启动");
}

setImmediate(function () {
    setTimeout(function () {
        Java.perform(function () {
            hookAlgorithmChain();
        });
    }, 1200);
});

// frida -U -f com.wuba.zhuanzhuan -l 通用代码.js --no-pause









