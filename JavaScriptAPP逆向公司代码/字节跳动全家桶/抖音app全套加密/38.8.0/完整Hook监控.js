/**
 * 抖音 38.8 / libmetasec_ml.so — 七神签名全链路 Frida 监控
 *
 * 用法:
 *   frida -U -f com.ss.android.ugc.aweme -l 完整Hook监控.js --no-pause
 *   frida -U com.ss.android.ugc.aweme -l 完整Hook监控.js
 *
 * 说明:
 *   JNI_OnLoad 只在 SO 加载时执行一次，用于 RegisterNatives / 初始化，不会携带 x-gorgon。
 *   x-gorgon 在每次 HTTP 请求时由 sub_2C7148 → sub_2C7118(369) 等路径生成，属于运行时出口。
 */

"use strict";

// ==================== 配置 ====================
const CONFIG = {
    TARGET_SO: "libmetasec_ml.so",
    CRONET_SO: "libsscronet.so",
    HOOK_ALL_REGISTER_NATIVES: true,
    AUTO_HOOK_REGISTERED_NATIVES: true,
    HOOK_JNI_ONLOAD: true,
    HOOK_DLOPEN: true,
    HOOK_JAVA_HEADERS: true,
    HOOK_NATIVE_SIGN_ENTRY: true,
    HOOK_NEWSTRINGUTF: true,
    HOOK_GETSTRINGUTFCHARS: true,
    HOOK_ANDROID_LOG: false,
    MAX_LOG_PER_SEC: 30,
};

// 38.8 真机/IDA 常用偏移（可按版本改）
const NATIVE_OFFSETS = {
    SUB_2C7148: 0x2BAAC8,
    // SUB_2C7118: 0x2c7118,
    // SUB_2C712C: 0x2c712c,
    // SUB_2BA844: 0x2ba844,
    // SUB_2BAAC8: 0x2baac8,
};

const registeredNativeFns = new Map();
let signSessionActive = false;
const medusaRands = [];
let logBudget = CONFIG.MAX_LOG_PER_SEC;
let logBudgetTimer = null;

// Frida 16 / 17 API 兼容（17 移除了 Module.findExportByName / findBaseAddress）
function findModuleBase(soName) {
    const mod = Process.findModuleByName(soName);
    return mod ? mod.base : null;
}

function findGlobalExport(symbol) {
    if (typeof Module.findGlobalExportByName === "function") {
        return Module.findGlobalExportByName(symbol);
    }
    if (typeof Module.findExportByName === "function") {
        return Module.findExportByName(null, symbol);
    }
    const linker = Process.findModuleByName("linker64") || Process.findModuleByName("linker");
    if (linker && typeof linker.findExportByName === "function") {
        return linker.findExportByName(symbol);
    }
    return null;
}

function findModExport(soName, symbol) {
    const mod = Process.findModuleByName(soName);
    if (!mod) return null;
    if (typeof mod.findExportByName === "function") {
        return mod.findExportByName(symbol);
    }
    if (typeof Module.findExportByName === "function") {
        return Module.findExportByName(soName, symbol);
    }
    return null;
}

function resetLogBudget() {
    logBudget = CONFIG.MAX_LOG_PER_SEC;
    if (!logBudgetTimer) {
        logBudgetTimer = setInterval(function () {
            logBudget = CONFIG.MAX_LOG_PER_SEC;
        }, 1000);
    }
}

function throttledLog(tag, msg) {
    if (logBudget <= 0) return;
    logBudget--;
    console.log("[" + tag + "] " + msg);
}

function safeReadCString(p) {
    try {
        if (!p || p.isNull()) return null;
        return p.readCString();
    } catch (_) {
        return null;
    }
}

function moduleRel(addr) {
    const m = Process.findModuleByAddress(addr);
    if (!m) return { name: "?", base: ptr(0), rel: ptr(0) };
    return { name: m.name, base: m.base, rel: addr.sub(m.base) };
}

function fmtMod(addr) {
    const r = moduleRel(addr);
    return r.name + "+0x" + r.rel.toString(16);
}

function fuzzyBacktrace(ctx) {
    try {
        return Thread.backtrace(ctx, Backtracer.FUZZY)
            .map(DebugSymbol.fromAddress)
            .slice(0, 16)
            .join("\n    ");
    } catch (_) {
        return "(backtrace failed)";
    }
}

function isInterestingSignString(s) {
    if (!s || typeof s !== "string") return false;
    const lower = s.toLowerCase();
    if (lower.indexOf("x-gorgon") >= 0) return true;
    if (lower.indexOf("x-medusa") >= 0) return true;
    if (lower.indexOf("x-argus") >= 0) return true;
    if (lower.indexOf("x-helios") >= 0) return true;
    if (lower.indexOf("x-ladon") >= 0) return true;
    if (lower.indexOf("x-khronos") >= 0) return true;
    if (lower.indexOf("x-perseus") >= 0) return true;
    if (/^04[0-9a-f]{48,}$/i.test(s.replace(/\s/g, ""))) return true;
    if (/^[0-9a-f]{52}$/i.test(s)) return true;
    if (s.length >= 52 && s.indexOf("565b") >= 0) return true;
    return false;
}

function dumpArgs(args, maxN) {
    const lines = [];
    for (let i = 0; i < maxN; i++) {
        try {
            const p = args[i];
            if (!p || p.isNull()) {
                lines.push("  args[" + i + "]: " + p);
                continue;
            }
            const cstr = safeReadCString(p);
            if (cstr !== null && cstr.length > 0 && cstr.length < 4096) {
                lines.push('  args[' + i + ']: "' + cstr.substring(0, 200) + (cstr.length > 200 ? "..." : "") + '"');
            } else {
                lines.push("  args[" + i + "]: " + p);
            }
        } catch (_) {
            break;
        }
    }
    return lines.join("\n");
}

// ==================== JNIEnv 虚表索引 (Android ART 常见) ====================
const JNI_INDEX = {
    NewStringUTF: 167,
    GetStringUTFChars: 169,
    ReleaseStringUTFChars: 170,
    NewByteArray: 174,
    SetByteArrayRegion: 176,
    RegisterNatives: 215,
};

function getJniFn(index) {
    const env = Java.vm.getEnv();
    const vtable = env.handle.readPointer();
    return vtable.add(index * Process.pointerSize).readPointer();
}

// ==================== 1. dlopen：SO 加载时机 ====================
function hookDlopen() {
    if (!CONFIG.HOOK_DLOPEN) return;

    const names = ["android_dlopen_ext", "dlopen"];
    names.forEach(function (sym) {
        const addr = findGlobalExport(sym);
        if (!addr) return;
        Interceptor.attach(addr, {
            onEnter: function (args) {
                this.path = safeReadCString(args[0]);
            },
            onLeave: function () {
                if (!this.path) return;
                if (this.path.indexOf(CONFIG.TARGET_SO) >= 0) {
                    console.log("\n[dlopen] 已加载 " + CONFIG.TARGET_SO + " ← " + this.path);
                    hookNativeSignEntry();
                    hookJniOnLoadExport();
                }
            },
        });
        console.log("[*] hooked " + sym);
    });
}

// ==================== 2. JNI_OnLoad：仅初始化，不含业务密文 ====================
function hookJniOnLoadExport() {
    if (!CONFIG.HOOK_JNI_ONLOAD) return;
    const base = findModuleBase(CONFIG.TARGET_SO);
    if (!base) return;

    const onLoad = findModExport(CONFIG.TARGET_SO, "JNI_OnLoad");
    if (!onLoad) {
        console.log("[-] 未导出 JNI_OnLoad，可能已被 strip；依赖 RegisterNatives / 固定偏移");
        return;
    }

    if (hookJniOnLoadExport._done) return;
    hookJniOnLoadExport._done = true;

    Interceptor.attach(onLoad, {
        onEnter: function (args) {
            console.log("\n[JNI_OnLoad] 进入 " + CONFIG.TARGET_SO + " (仅执行一次)");
            console.log("  JavaVM* = " + args[0]);
            console.log("  提示: 此处只会 RegisterNatives/初始化，不会出现 x-gorgon");
            console.log("  堆栈:\n    " + fuzzyBacktrace(this.context));
        },
        onLeave: function (retval) {
            console.log("[JNI_OnLoad] 返回 JNI 版本 = " + retval + " (正常为 0x10006 等)");
            console.log("  后续请在发请求时观察 sub_2C7148 / NewStringUTF / Java 请求头\n");
        },
    });
    console.log("[*] hooked JNI_OnLoad @ " + onLoad);
}

// ==================== 3. RegisterNatives + 可选自动 hook native 实现 ====================
function hookRegisterNatives() {
    const addr = getJniFn(JNI_INDEX.RegisterNatives);
    Interceptor.attach(addr, {
        onEnter: function (args) {
            try {
                const callerAddr = this.returnAddress;
                const mod = Process.findModuleByAddress(callerAddr);
                if (!CONFIG.HOOK_ALL_REGISTER_NATIVES) {
                    if (!mod || mod.name !== CONFIG.TARGET_SO) return;
                }

                const clazz = args[1];
                const methodsPtr = args[2];
                const count = args[3].toInt32();
                if (count <= 0 || count > 4096 || !methodsPtr || methodsPtr.isNull()) return;

                let className = "UnknownClass";
                try {
                    className = Java.cast(clazz, Java.use("java.lang.Class")).getName();
                } catch (_) {
                    className = "jclass@" + clazz;
                }

                console.log("\n[RegisterNatives] " + (mod ? mod.name : "?") + " +" + (mod ? callerAddr.sub(mod.base) : ptr(0)));
                console.log("  class=" + className + " count=" + count);

                for (let i = 0; i < count; i++) {
                    const off = i * Process.pointerSize * 3;
                    const namePtr = methodsPtr.add(off).readPointer();
                    const sigPtr = methodsPtr.add(off + Process.pointerSize).readPointer();
                    const fnPtr = methodsPtr.add(off + Process.pointerSize * 2).readPointer();
                    const name = safeReadCString(namePtr) || "?";
                    const sig = safeReadCString(sigPtr) || "?";
                    const fnMod = Process.findModuleByAddress(fnPtr);
                    const rel = fnMod ? fnPtr.sub(fnMod.base) : ptr(0);
                    console.log("  [" + i + "] " + name + sig + " → " + fnPtr + (fnMod ? " (" + fnMod.name + "+0x" + rel.toString(16) + ")" : ""));

                    if (CONFIG.AUTO_HOOK_REGISTERED_NATIVES && fnMod && fnMod.name === CONFIG.TARGET_SO) {
                        const key = name + sig;
                        if (!registeredNativeFns.has(key)) {
                            registeredNativeFns.set(key, fnPtr);
                            attachRegisteredNativeWatcher(name, sig, fnPtr);
                        }
                    }
                }
            } catch (e) {
                console.log("[-] RegisterNatives: " + e);
            }
        },
    });
    console.log("[*] hooked RegisterNatives");
}

function attachRegisteredNativeWatcher(name, sig, fnPtr) {
    try {
        Interceptor.attach(fnPtr, {
            onEnter: function (args) {
                this._jniName = name;
                throttledLog("JNI." + name, "onEnter " + fmtMod(this.returnAddress));
            },
            onLeave: function (retval) {
                if (!retval || retval.isNull()) return;
                const s = safeReadCString(retval);
                if (s && isInterestingSignString(s)) {
                    console.log("\n[JNI." + this._jniName + " onLeave] 可能含七神:\n  " + s.substring(0, 512));
                    console.log("  caller: " + fmtMod(this.returnAddress));
                    console.log("  bt:\n    " + fuzzyBacktrace(this.context));
                }
            },
        });
        console.log("[*] auto-hook native: " + name);
    } catch (e) {
        console.log("[-] auto-hook " + name + " failed: " + e);
    }
}

// ==================== 4. JNI 字符串出口 (NewStringUTF / GetStringUTFChars) ====================
function hookJniStringExports() {
    if (CONFIG.HOOK_NEWSTRINGUTF) {
        const newUtf = getJniFn(JNI_INDEX.NewStringUTF);
        Interceptor.attach(newUtf, {
            onEnter: function (args) {
                try {
                    const mod = Process.findModuleByAddress(this.returnAddress);
                    if (!mod || mod.name !== CONFIG.TARGET_SO) return;
                    const cstr = safeReadCString(args[1]);
                    if (!cstr || !isInterestingSignString(cstr)) return;
                    console.log("\n[NewStringUTF] " + fmtMod(this.returnAddress));
                    console.log("  value(len=" + cstr.length + "): " + cstr.substring(0, 300));
                    console.log(dumpArgs(args, 8));
                    console.log("  bt:\n    " + fuzzyBacktrace(this.context));
                } catch (_) {}
            },
        });
        console.log("[*] hooked NewStringUTF");
    }

    if (CONFIG.HOOK_GETSTRINGUTFCHARS) {
        const getUtf = getJniFn(JNI_INDEX.GetStringUTFChars);
        Interceptor.attach(getUtf, {
            onLeave: function (retval) {
                try {
                    const mod = Process.findModuleByAddress(this.returnAddress);
                    if (!mod || mod.name !== CONFIG.TARGET_SO) return;
                    const cstr = safeReadCString(retval);
                    if (!cstr || !isInterestingSignString(cstr)) return;
                    console.log("\n[GetStringUTFChars←] " + fmtMod(this.returnAddress));
                    console.log("  value: " + cstr.substring(0, 300));
                } catch (_) {}
            },
        });
        console.log("[*] hooked GetStringUTFChars");
    }
}

// ==================== 5. Native 签名主链 (比 JNI_OnLoad 更接近 x-gorgon) ====================
function hookNativeSignEntry() {
    if (!CONFIG.HOOK_NATIVE_SIGN_ENTRY) return;
    const base = findModuleBase(CONFIG.TARGET_SO);
    if (!base) return;
    if (hookNativeSignEntry._done) return;
    hookNativeSignEntry._done = true;

    const off7148 = NATIVE_OFFSETS.SUB_2C7148;
    try {
        Interceptor.attach(base.add(off7148), {
            onEnter: function (args) {
                this.url = "";
                this.headersBlob = "";
                for (let i = 0; i < 12; i++) {
                    try {
                        const s = safeReadCString(args[i]);
                        if (!s) continue;
                        if (s.indexOf("http") === 0) this.url = s;
                        if (s.indexOf("x-") >= 0 || s.indexOf("X-") >= 0 || s.indexOf("cookie") === 0) {
                            this.headersBlob = s.substring(0, 400) + (s.length > 400 ? "..." : "");
                        }
                    } catch (_) {}
                }
                console.log("\n[sub_2C7148] ★ 七神入口 (每次请求)");
                if (this.url) console.log("  URL: " + this.url.substring(0, 120));
                if (this.headersBlob) console.log("  headers_blob: " + this.headersBlob);
                console.log(dumpArgs(args, 6));
            },
            onLeave: function (ret) {
                if (!ret || ret.isNull()) return;
                const out = safeReadCString(ret);
                if (!out) return;
                console.log("[sub_2C7148] onLeave 返回 CRLF 块 (len=" + out.length + ")");
                const lines = out.split(/\r?\n/).filter(function (l) { return l.length > 0; });
                lines.forEach(function (line) {
                    const l = line.toLowerCase();
                    if (l.indexOf("x-gorgon") >= 0 || l.indexOf("x-medusa") >= 0 || l.indexOf("x-argus") >= 0 ||
                        l.indexOf("x-helios") >= 0 || l.indexOf("x-ladon") >= 0 || l.indexOf("x-khronos") >= 0 ||
                        l.indexOf("x-perseus") >= 0) {
                        console.log("  ★ " + line);
                    }
                });
                if (lines.length <= 3) console.log("  raw: " + out.substring(0, 600));
            },
        });
        console.log("[*] hooked sub_2C7148 @ lib+0x" + off7148.toString(16));
    } catch (e) {
        console.log("[-] sub_2C7148: " + e);
    }

    try {
        Interceptor.attach(base.add(NATIVE_OFFSETS.SUB_2C7118), {
            onEnter: function () {
                signSessionActive = true;
                medusaRands.length = 0;
                const op = this.context.x2 ? this.context.x2.toInt32() : -1;
                console.log("[sub_2C7118] opcode(W2)=" + op + " (369=七神生成)");
            },
            onLeave: function () {
                signSessionActive = false;
                if (medusaRands.length > 0) {
                    console.log("[sub_2C7118] medusa rand samples: " + JSON.stringify(medusaRands.slice(0, 8)));
                }
            },
        });
        Interceptor.attach(base.add(NATIVE_OFFSETS.SUB_2C712C), {
            onEnter: function () {
                const fn = this.context.x3;
                const rel = fn.sub(base);
                console.log("[sub_2C712C] BR → " + fn + " (lib+0x" + rel.toString(16) + ", expect 0x" + NATIVE_OFFSETS.SUB_2BA844.toString(16) + ")");
            },
        });
        console.log("[*] hooked sub_2C7118 / sub_2C712C");
    } catch (e2) {
        console.log("[-] sub_2C7118 chain: " + e2);
    }

    const randPtr = findModExport("libc.so", "rand");
    if (randPtr) {
        Interceptor.attach(randPtr, {
            onLeave: function (retval) {
                if (!signSessionActive) return;
                if (medusaRands.length < 12) medusaRands.push(retval.toInt32() >>> 0);
            },
        });
    }
}

// ==================== 6. Java 层：请求真正发出前的 Header（兜底） ====================
function hookJavaHeaders() {
    if (!CONFIG.HOOK_JAVA_HEADERS) return;

    Java.perform(function () {
        function logHeaderMap(tag, url, headers) {
            if (!headers) return;
            const keys = headers.keySet().toArray();
            let hit = false;
            let buf = "\n[" + tag + "] " + (url || "") + "\n";
            for (let i = 0; i < keys.length; i++) {
                const k = keys[i].toString();
                const kl = k.toLowerCase();
                if (kl.indexOf("x-gorgon") >= 0 || kl.indexOf("x-medusa") >= 0 || kl.indexOf("x-argus") >= 0 ||
                    kl.indexOf("x-helios") >= 0 || kl.indexOf("x-ladon") >= 0 || kl.indexOf("x-khronos") >= 0 ||
                    kl.indexOf("x-perseus") >= 0) {
                    hit = true;
                    buf += "  " + k + ": " + headers.get(keys[i]) + "\n";
                }
            }
            if (hit) console.log(buf);
        }

        try {
            const RequestBuilder = Java.use("okhttp3.Request$Builder");
            RequestBuilder.build.implementation = function () {
                const req = this.build();
                try {
                    const h = req.headers();
                    logHeaderMap("OkHttp3", req.url().toString(), h);
                } catch (_) {}
                return req;
            };
            console.log("[*] hooked okhttp3.Request$Builder.build");
        } catch (_) {}

        try {
            const CronetUrlRequest = Java.use("com.ttnet.org.chromium.net.impl.CronetUrlRequest");
            CronetUrlRequest.addHeader.implementation = function (name, value) {
                const nl = name.toLowerCase();
                if (nl.indexOf("x-gorgon") >= 0 || nl.indexOf("x-medusa") >= 0 || nl.indexOf("x-argus") >= 0) {
                    console.log("\n[CronetUrlRequest.addHeader] " + name + ": " + value);
                }
                return this.addHeader(name, value);
            };
            console.log("[*] hooked CronetUrlRequest.addHeader");
        } catch (_) {}

        try {
            const RetrofitRequest = Java.use("com.bytedance.retrofit2.client.Request");
            const orig = RetrofitRequest.getHeaders;
            if (orig) {
                RetrofitRequest.getHeaders.implementation = function () {
                    const list = orig.call(this);
                    try {
                        const url = this.getUrl();
                        const headers = Java.use("java.util.HashMap").$new();
                        const it = list.iterator();
                        while (it.hasNext()) {
                            const h = it.next();
                            headers.put(h.getName(), h.getValue());
                        }
                        logHeaderMap("Retrofit2", url, headers);
                    } catch (_) {}
                    return list;
                };
                console.log("[*] hooked retrofit2.client.Request.getHeaders");
            }
        } catch (_) {}
    });
}

// ==================== 7. __android_log_print (可选) ====================
function hookAndroidLog() {
    if (!CONFIG.HOOK_ANDROID_LOG) return;
    const logPrint = findModExport("liblog.so", "__android_log_print");
    if (!logPrint) return;
    Interceptor.attach(logPrint, {
        onEnter: function (args) {
            const msg = safeReadCString(args[2]);
            if (msg && isInterestingSignString(msg)) {
                console.log("[log] " + msg.substring(0, 200));
            }
        },
    });
}

// ==================== 启动 ====================
function main() {
    resetLogBudget();
    console.log("========================================");
    console.log(" 完整Hook监控 — " + CONFIG.TARGET_SO + " (38.8)");
    console.log(" JNI_OnLoad = 初始化 | sub_2C7148 = 每次请求的七神出口");
    console.log("========================================\n");

    hookDlopen();
    hookRegisterNatives();
    hookJniStringExports();
    hookAndroidLog();

    const base = findModuleBase(CONFIG.TARGET_SO);
    if (base) {
        console.log("[*] " + CONFIG.TARGET_SO + " 已加载 @ " + base);
        hookJniOnLoadExport();
        hookNativeSignEntry();
    } else {
        console.log("[*] 等待 " + CONFIG.TARGET_SO + " 加载 (dlopen)...");
    }

    if (CONFIG.HOOK_JAVA_HEADERS) {
        if (Java.available) {
            hookJavaHeaders();
        } else {
            console.log("[*] Java 未就绪，延迟 hook Java 层");
            setTimeout(hookJavaHeaders, 2000);
        }
    }
}

setImmediate(main);

// frida -U -f com.ss.android.ugc.aweme -l 完整Hook监控.js --no-pause

