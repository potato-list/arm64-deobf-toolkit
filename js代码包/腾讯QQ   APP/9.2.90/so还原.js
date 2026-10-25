/**
 * QQ 登录凭证 SO 还原脚本
 *
 * 思路：不在 Python 里重写算法，而是在 App 调用 SO 解密/解析时，
 *       在函数出口 (onLeave) 截获已经还原好的明文。
 *
 * 用法:
 *   frida -Uf com.tencent.mobileqq -l so还原.js
 *   然后退出登录 -> 重新登录，或触发一次需要凭证的网络请求
 */

const WATCH_SOS = [
    "libfekit.so",
    "libkernel.so",
    "libnt_kernel.so",
    "libckeygeneratorV2.so",
];

const WATCH_KEY_RE = /a2|skey|d2|pskey|ticket|login|sig|wtlogin|session|uin/i;
const WATCH_SYM_RE = /decrypt|decode|ticket|login|wtlogin|a2|skey|d2|pskey|session|sig/i;

function bytesToHex(ptrOrArr, len) {
    try {
        if (ptrOrArr instanceof NativePointer) {
            const buf = ptrOrArr.readByteArray(len);
            if (!buf) return "";
            return Array.from(new Uint8Array(buf))
                .map(b => ("0" + b.toString(16)).slice(-2))
                .join("");
        }
    } catch (e) {}
    if (!ptrOrArr || ptrOrArr.length === undefined) return "null";
    const out = [];
    for (let i = 0; i < ptrOrArr.length; i++) {
        const b = (ptrOrArr[i] & 0xff).toString(16);
        out.push(b.length === 1 ? "0" + b : b);
    }
    return out.join("");
}

function tryReadUtf8(ptr) {
    if (!ptr || ptr.isNull()) return null;
    try {
        const s = ptr.readUtf8String();
        if (s && s.length > 0 && s.length < 4096) return s;
    } catch (e) {}
    try {
        const s = ptr.readCString();
        if (s && s.length > 0 && s.length < 4096) return s;
    } catch (e) {}
    return null;
}

function dumpMem(tag, ptr, maxLen) {
    if (!ptr || ptr.isNull()) {
        console.log(`  ${tag}: NULL`);
        return;
    }
    const text = tryReadUtf8(ptr);
    if (text) {
        console.log(`  ${tag} [str]: ${text}`);
        return;
    }
    try {
        const preview = ptr.readByteArray(maxLen || 64);
        if (preview) {
            const hex = Array.from(new Uint8Array(preview))
                .map(b => ("0" + b.toString(16)).slice(-2))
                .join("");
            console.log(`  ${tag} [hex ${preview.byteLength}B]: ${hex}`);
        }
    } catch (e) {
        console.log(`  ${tag}: ${ptr}`);
    }
}

function logBacktrace(ctx, depth) {
    try {
        console.log(Thread.backtrace(ctx, Backtracer.FUZZY)
            .slice(0, depth || 10)
            .map(DebugSymbol.fromAddress)
            .join("\n"));
    } catch (e) {}
}

// ==================== 1. 列出 SO 导出，找可疑符号 ====================
function listSoExports(soName) {
    const mod = Process.findModuleByName(soName);
    if (!mod) {
        console.log(`[-] 未加载: ${soName}`);
        return;
    }
    console.log(`\n[SO导出] ${soName} @ ${mod.base}`);
    const exports = mod.enumerateExports();
    let hit = 0;
    exports.forEach(function (exp) {
        if (WATCH_SYM_RE.test(exp.name)) {
            console.log(`  [命中] ${exp.name} @ ${exp.address} (off ${exp.address.sub(mod.base)})`);
            hit++;
        }
    });
    if (hit === 0) {
        console.log("  (无 ticket/decrypt 相关导出，凭证函数可能在 SO 内部，需 JNI 或偏移 hook)");
    }
}

// ==================== 2. Hook RegisterNatives：定位 JNI 绑定的 native 方法 ====================
function hookRegisterNatives() {
    const names = [
        "RegisterNatives",
        "_ZN3art3JNI15RegisterNativesEP7_JNIEnvP7_jclassPK15JNINativeMethodi",
    ];
    let addr = null;
    for (let i = 0; i < names.length; i++) {
        addr = Module.findExportByName("libart.so", names[i]);
        if (addr) break;
    }
    if (!addr) {
        console.log("[-] 找不到 RegisterNatives");
        return;
    }

    Interceptor.attach(addr, {
        onEnter(args) {
            try {
                const methods = args[2];
                const count = args[3].toInt32();
                let className = "";
                try {
                    const env = Java.vm.getEnv();
                    const jclass = args[1];
                    const classObj = env.getClassName(jclass);
                    if (classObj) className = classObj;
                } catch (e) {}

                if (!/LoginTicket|Ticket|PsKey|Skey|WtLogin|Kernel|fekit|FEKit/i.test(className)) {
                    return;
                }

                console.log(`\n[JNI注册] class=${className} count=${count}`);
                const entrySize = Process.pointerSize * 3;
                for (let i = 0; i < count; i++) {
                    const entry = methods.add(i * entrySize);
                    const name = entry.readPointer().readCString();
                    const sig = entry.add(Process.pointerSize).readPointer().readCString();
                    const fnPtr = entry.add(Process.pointerSize * 2).readPointer();
                    const mod = Process.findModuleByAddress(fnPtr);
                    const modInfo = mod ? `${mod.name}!${fnPtr.sub(mod.base)}` : fnPtr;
                    console.log(`  ${name}${sig} -> ${modInfo}`);
                    hookNativeByAddress(fnPtr, `${className}.${name}`);
                }
            } catch (e) {}
        },
    });
    console.log("[+] RegisterNatives Hook 已挂载");
}

function hookNativeByAddress(fnPtr, label) {
    if (!fnPtr || fnPtr.isNull()) return;
    const key = fnPtr.toString();
    if (hookNativeByAddress._done && hookNativeByAddress._done[key]) return;
    hookNativeByAddress._done = hookNativeByAddress._done || {};
    hookNativeByAddress._done[key] = true;

    try {
        Interceptor.attach(fnPtr, {
            onEnter(args) {
                this._label = label;
                console.log(`\n[Native入] ${label}`);
                for (let i = 0; i < 6; i++) {
                    dumpMem(`args[${i}]`, args[i], 48);
                }
            },
            onLeave(retval) {
                console.log(`[Native出] ${this._label}`);
                dumpMem("retval", retval, 128);
                if (retval && !retval.isNull()) {
                    try {
                        const env = Java.vm.getEnv();
                        const jsStr = env.getStringUtfChars(retval, null);
                        if (jsStr) console.log(`  retval[jstring]: ${jsStr.readCString()}`);
                    } catch (e) {}
                }
            },
        });
    } catch (e) {}
}

// ==================== 3. Hook MMKV：SO 解密后通常会写入/读出 MMKV ====================
function hookMmkv() {
    Java.perform(function () {
        try {
            const MMKV = Java.use("com.tencent.mmkv.MMKV");

            function jdump(v) {
                if (v === null) return "null";
                try {
                    if (v.getClass().getName() === "[B") {
                        return `byte[${v.length}] hex=${bytesToHex(v)}`;
                    }
                } catch (e) {}
                return String(v);
            }

            MMKV.decodeBytes.overload("java.lang.String").implementation = function (key) {
                const ret = this.decodeBytes(key);
                if (WATCH_KEY_RE.test(String(key))) {
                    console.log(`\n[MMKV还原] decodeBytes("${key}")`);
                    console.log(`  => ${jdump(ret)}`);
                }
                return ret;
            };

            MMKV.decodeString.overload("java.lang.String", "java.lang.String").implementation = function (key, def) {
                const ret = this.decodeString(key, def);
                if (WATCH_KEY_RE.test(String(key))) {
                    console.log(`\n[MMKV还原] decodeString("${key}")`);
                    console.log(`  => ${ret}`);
                }
                return ret;
            };

            console.log("[+] MMKV 还原 Hook 已挂载");
        } catch (e) {
            console.log("[-] MMKV Hook 失败: " + e.message);
        }
    });
}

// ==================== 4. Hook SO 内部可疑导出（有符号时） ====================
function hookWatchExports(soName) {
    const mod = Process.findModuleByName(soName);
    if (!mod) return;

    mod.enumerateExports().forEach(function (exp) {
        if (!WATCH_SYM_RE.test(exp.name)) return;
        try {
            Interceptor.attach(exp.address, {
                onEnter(args) {
                    this._name = exp.name;
                    console.log(`\n[SO调用] ${soName}::${exp.name}`);
                    for (let i = 0; i < 4; i++) dumpMem(`args[${i}]`, args[i], 32);
                },
                onLeave(retval) {
                    console.log(`[SO返回] ${this._name}`);
                    dumpMem("retval", retval, 128);
                },
            });
            console.log(`[+] 已 hook 导出: ${soName}::${exp.name}`);
        } catch (e) {}
    });
}

// ==================== 5. dlopen 监控：SO 晚加载时补 hook ====================
function hookDlopen() {
    const dlopen = Module.findExportByName(null, "android_dlopen_ext")
        || Module.findExportByName(null, "dlopen");
    if (!dlopen) return;

    Interceptor.attach(dlopen, {
        onEnter(args) {
            this.path = args[0].readCString();
        },
        onLeave(retval) {
            if (!this.path) return;
            for (let i = 0; i < WATCH_SOS.length; i++) {
                if (this.path.indexOf(WATCH_SOS[i]) >= 0) {
                    console.log(`\n[dlopen] ${this.path}`);
                    setTimeout(function () {
                        listSoExports(WATCH_SOS[i]);
                        hookWatchExports(WATCH_SOS[i]);
                    }, 200);
                }
            }
        },
    });
    console.log("[+] dlopen 监控已挂载");
}

// ==================== 启动 ====================
setImmediate(function () {
    console.log("[*] QQ SO 还原脚本启动");
    console.log("[*] 策略: 在 SO 解密函数出口截获明文，而不是自己重写算法");

    hookDlopen();
    hookRegisterNatives();

    WATCH_SOS.forEach(function (so) {
        listSoExports(so);
        hookWatchExports(so);
    });

    if (Java.available) {
        hookMmkv();
    }

    console.log("\n[*] 操作提示:");
    console.log("  1) 退出登录 -> 重新登录（最容易触发 ticket 解密）");
    console.log("  2) 看 [MMKV还原] / [Native出] / [SO返回] 标签");
    console.log("  3) 若只有 hex 没有明文，把 hex + 调用栈发出来继续跟");
});

// frida -Uf com.tencent.mobileqq -l so还原.js
