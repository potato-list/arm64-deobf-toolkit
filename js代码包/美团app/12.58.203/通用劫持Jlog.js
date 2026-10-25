/**
 * 美团 mtgsig / libmtguard 定位脚本
 * 用法: frida -Uf com.sankuai.meituan -l 通用劫持Jlog.js
 * 注入后请在 App 里触发一次网络请求（浏览首页/搜索），否则 libmtguard 可能尚未加载。
 */
'use strict';

const TARGET_SO = 'libmtguard.so';
const HOOK_ALL_REGISTER_NATIVES = true;
const TARGET_CLASS_KEYWORDS = ['mtguard', 'MTGuard', 'NBridge', 'CommonCandy'];

// 你抓到的核心链路（IDA/MCP）：sub_1F1EC <- sub_AFD28 -> sub_29820
const OFF_SUB_1F1EC = 0x1f1ec;
const OFF_SUB_AFD28 = 0xafd28;
const OFF_SUB_29820 = 0x29820;
const TRACK_OPCODE = 2;

// ==========================================
// 工具函数
// ==========================================
function safeReadCString(p) {
    try {
        if (!p || p.isNull()) return null;
        return p.readCString();
    } catch (_) {
        return null;
    }
}

/** Frida 17+ 兼容：解析模块导出（勿用 Module.findExportByName(null, …)） */
function resolveModuleExport(exportName, moduleCandidates) {
    const mods = moduleCandidates || ['libdl.so', 'libc.so', 'linker64', 'linker', 'libart.so'];

    for (let i = 0; i < mods.length; i++) {
        const modName = mods[i];
        try {
            if (typeof Module.getExportByName === 'function') {
                const addr = Module.getExportByName(modName, exportName);
                if (addr) return addr;
            }
        } catch (_) {}

        const mod = Process.findModuleByName(modName);
        if (!mod) continue;

        try {
            if (typeof mod.getExportByName === 'function') {
                const addr = mod.getExportByName(exportName);
                if (addr) return addr;
            }
        } catch (_) {}
        try {
            if (typeof mod.findExportByName === 'function') {
                const addr = mod.findExportByName(exportName);
                if (addr) return addr;
            }
        } catch (_) {}
    }

    // 旧版 Frida 兜底
    try {
        if (typeof Module.findExportByName === 'function') {
            for (let j = 0; j < mods.length; j++) {
                const addr = Module.findExportByName(mods[j], exportName);
                if (addr) return addr;
            }
        }
    } catch (_) {}

    return null;
}

function resolveClassName(clazz) {
    if (!Java.available) return `jclass@${clazz}`;
    try {
        return Java.cast(clazz, Java.use('java.lang.Class')).getName();
    } catch (_) {
        return `jclass@${clazz}`;
    }
}

function isTargetClass(className) {
    if (!className) return false;
    return TARGET_CLASS_KEYWORDS.some((kw) => className.indexOf(kw) !== -1);
}

function isMtguardRegisterNatives(callerModule, className, fnModules) {
    if (HOOK_ALL_REGISTER_NATIVES) return true;
    if (callerModule && callerModule.name === TARGET_SO) return true;
    if (isTargetClass(className)) return true;
    return fnModules.some((m) => m && m.name === TARGET_SO);
}

function isMtgsigLikeString(cstr) {
    if (!cstr || cstr.length < 32) return false;
    if (cstr.indexOf('mtgsig') !== -1 || cstr.indexOf('mtgsign') !== -1) return true;
    // mtgsig 常见为较长 JSON / 编码串
    if (cstr.length >= 80 && (cstr.startsWith('{') || cstr.startsWith('['))) return true;
    if (cstr.length >= 52 && cstr.indexOf('"a0"') !== -1) return true;
    return false;
}

function logRegisterNativesBlock(callerModule, callerAddr, className, method_count, methods_ptr) {
    const callerModuleName = callerModule ? callerModule.name : 'UnknownModule';
    const callerModuleBase = callerModule ? callerModule.base : ptr(0);
    const callerRel = callerModule ? callerAddr.sub(callerModule.base) : ptr(0);

    console.log('\n[====== mtguard RegisterNatives ======]');
    console.log(`[*] 调用方: ${callerModuleName} (caller=${callerAddr}, rel=${callerRel})`);
    console.log(`[*] Java 类: ${className}`);
    console.log(`[*] 方法数: ${method_count}`);

    if (method_count <= 0 || method_count > 4096 || !methods_ptr || methods_ptr.isNull()) {
        console.log('[-] 非法 methods 参数，跳过');
        console.log('--------------------------------------------------');
        return;
    }

    for (let i = 0; i < method_count; i++) {
        const offset = i * (Process.pointerSize * 3);
        const name_ptr = methods_ptr.add(offset).readPointer();
        const sig_ptr = methods_ptr.add(offset + Process.pointerSize).readPointer();
        const fn_ptr = methods_ptr.add(offset + Process.pointerSize * 2).readPointer();

        const methodName = safeReadCString(name_ptr) || `<bad_name@${name_ptr}>`;
        const signature = safeReadCString(sig_ptr) || `<bad_sig@${sig_ptr}>`;
        const fnModule = Process.findModuleByAddress(fn_ptr);
        let fnOffsetStr = '';
        if (fnModule) {
            fnOffsetStr = `(module=${fnModule.name}, base=${fnModule.base}, rel=${fn_ptr.sub(fnModule.base)})`;
        }

        console.log(`  [#${i}] ${methodName}`);
        console.log(`       sig: ${signature}`);
        console.log(`       fn:  ${fn_ptr} ${fnOffsetStr}`);
    }
    console.log('--------------------------------------------------');
}

function getJniVtableAddrs() {
    // 优先 JNIEnv 虚表（与旧脚本一致）
    try {
        const handle = Java.vm.getEnv().handle.readPointer();
        return {
            newStringUTF: handle.add(167 * Process.pointerSize).readPointer(),
            registerNatives: handle.add(215 * Process.pointerSize).readPointer(),
        };
    } catch (_) {}

    // 兜底：libart RegisterNatives（Java 未就绪时仍可 hook）
    const artSym = resolveModuleExport(
        '_ZN3art3JNI15RegisterNativesEP7_JNIEnvP7_jclassPK15JNINativeMethodi',
        ['libart.so']
    );
    if (artSym) {
        console.log('[*] 使用 libart RegisterNatives 符号兜底');
        return { newStringUTF: null, registerNatives: artSym };
    }
    return null;
}

function archAddr(addr) {
    // ARM32 上很多函数是 Thumb；用“先直连、失败再 Thumb”更稳。
    return ptr(addr);
}

function tryAttachAt(name, absAddr, callbacks) {
    const a0 = archAddr(absAddr);
    try {
        Interceptor.attach(a0, callbacks);
        console.log(`[+] hook ${name} @ ${a0}`);
        return true;
    } catch (e0) {
        // ARM32 Thumb 兜底（仅 arm）
        if (Process.arch === 'arm') {
            const a1 = a0.or(1);
            try {
                Interceptor.attach(a1, callbacks);
                console.log(`[+] hook ${name} @ ${a1} (thumb)`);
                return true;
            } catch (e1) {
                console.log(`[-] hook ${name} 失败: ${e1}`);
                return false;
            }
        }
        console.log(`[-] hook ${name} 失败: ${e0}`);
        return false;
    }
}

let mtguardOffsetsHooked = false;
function hookMtguardOffsetsWhenReady() {
    if (mtguardOffsetsHooked) return;
    const mod = Process.findModuleByName(TARGET_SO);
    if (!mod) return;
    mtguardOffsetsHooked = true;

    const sub1f1ec = mod.base.add(OFF_SUB_1F1EC);
    const subafd28 = mod.base.add(OFF_SUB_AFD28);
    const sub29820 = mod.base.add(OFF_SUB_29820);

    // sub_1F1EC(a1, opcode) —— opcode 在 args[1]
    tryAttachAt(`libmtguard.so!sub_1F1EC(0x${OFF_SUB_1F1EC.toString(16)})`, sub1f1ec, {
        onEnter(args) {
            try {
                const opcode = args[1].toInt32();
                if (opcode !== TRACK_OPCODE) return;
                this._track = true;
                console.log(`\n[sub_1F1EC] opcode=${opcode} a1=${args[0]}`);
                try {
                    console.log(
                        Thread.backtrace(this.context, Backtracer.ACCURATE)
                            .map(DebugSymbol.fromAddress)
                            .join('\n')
                    );
                } catch (_) {}
            } catch (_) {}
        },
        onLeave(retval) {
            if (!this._track) return;
            console.log(`[sub_1F1EC] -> ret=${retval}`);
        },
    });

    // sub_AFD28(out, ctx, opcode) —— opcode 在 args[2]
    tryAttachAt(`libmtguard.so!sub_AFD28(0x${OFF_SUB_AFD28.toString(16)})`, subafd28, {
        onEnter(args) {
            try {
                const opcode = args[2].toInt32();
                if (opcode !== TRACK_OPCODE) return;
                this._track = true;
                console.log(`\n[sub_AFD28] opcode=${opcode} out=${args[0]} ctx=${args[1]}`);
            } catch (_) {}
        },
        onLeave(retval) {
            if (!this._track) return;
            console.log(`[sub_AFD28] -> ret=${retval}`);
        },
    });

    // sub_29820(out, ctx, native_ret) —— 把 native_ret 封装回 Java，离返回非常近
    tryAttachAt(`libmtguard.so!sub_29820(0x${OFF_SUB_29820.toString(16)})`, sub29820, {
        onEnter(args) {
            // 这里没有 opcode；只在紧邻 sub_AFD28 的场景打印更有用
            this._out = args[0];
            this._ctx = args[1];
            this._nativeRet = args[2];
            console.log(`\n[sub_29820] out=${this._out} ctx=${this._ctx} nativeRet=${this._nativeRet}`);
        },
        onLeave(retval) {
            console.log(`[sub_29820] -> ret=${retval}`);
        },
    });
}

// ==========================================
// 1. dlopen：捕获 libmtguard 何时加载
// ==========================================
function hookDlopen() {
    const tryHook = (name) => {
        const addr = resolveModuleExport(name, ['libdl.so', 'libc.so', 'linker64', 'linker']);
        if (!addr) {
            console.log(`[-] 未找到导出: ${name}`);
            return false;
        }

        Interceptor.attach(addr, {
            onEnter(args) {
                this.path = safeReadCString(args[0]);
            },
            onLeave() {
                if (!this.path || this.path.indexOf('libmtguard') === -1) return;
                const mod = Process.findModuleByName(TARGET_SO);
                console.log(`\n[+] ${TARGET_SO} 已通过 ${name} 加载`);
                console.log(`    path: ${this.path}`);
                if (mod) console.log(`    base: ${mod.base}`);
                console.log('[*] 若下方无 RegisterNatives，说明 JNI 在 Frida 注入前已注册，请用 Java 层 hook 或 attach 更早时机\n');
                // libmtguard 出现后，立刻挂 3 个关键偏移
                try {
                    hookMtguardOffsetsWhenReady();
                } catch (e) {
                    console.log('[-] hookMtguardOffsetsWhenReady 异常: ' + e);
                }
            },
        });
        console.log(`[+] 已 hook ${name} @ ${addr}`);
        return true;
    };

    try {
        if (!tryHook('android_dlopen_ext')) tryHook('dlopen');
    } catch (e) {
        console.log('[-] hookDlopen 失败（可忽略）: ' + e);
    }
}

// ==========================================
// 2. RegisterNatives：只打 mtguard 相关
// ==========================================
function hookRegisterNatives(registerNatives_addr) {
    Interceptor.attach(registerNatives_addr, {
        onEnter(args) {
            try {
                const callerAddr = this.returnAddress;
                const callerModule = Process.findModuleByAddress(callerAddr);
                const clazz = args[1];
                const methods_ptr = args[2];
                const method_count = args[3].toInt32();
                const className = resolveClassName(clazz);

                const fnModules = [];
                if (methods_ptr && !methods_ptr.isNull() && method_count > 0 && method_count <= 4096) {
                    for (let i = 0; i < method_count; i++) {
                        const off = i * (Process.pointerSize * 3);
                        const fn_ptr = methods_ptr.add(off + Process.pointerSize * 2).readPointer();
                        fnModules.push(Process.findModuleByAddress(fn_ptr));
                    }
                }

                if (!isMtguardRegisterNatives(callerModule, className, fnModules)) return;

                logRegisterNativesBlock(callerModule, callerAddr, className, method_count, methods_ptr);
            } catch (err) {
                console.log('[-] RegisterNatives 异常: ' + err);
            }
        },
    });
    console.log('[+] RegisterNatives hook 已安装');
}

// ==========================================
// 3. NewStringUTF：libmtguard 内可疑签名字符串
// ==========================================
function hookNewStringUTF(newStringUTF_addr) {
    Interceptor.attach(newStringUTF_addr, {
        onEnter(args) {
            try {
                const callerAddr = this.returnAddress;
                const module = Process.findModuleByAddress(callerAddr);
                if (!module || module.name !== TARGET_SO) return;
                if (!args[1] || args[1].isNull()) return;

                const cstr = safeReadCString(args[1]);
                if (!isMtgsigLikeString(cstr)) return;

                const rel = callerAddr.sub(module.base);
                console.log(`\n[mtguard NewStringUTF] rel=${rel} len=${cstr.length}`);
                console.log(`内容: ${cstr.slice(0, 512)}${cstr.length > 512 ? '...' : ''}`);
                try {
                    console.log(
                        Thread.backtrace(this.context, Backtracer.FUZZY)
                            .map(DebugSymbol.fromAddress)
                            .join('\n')
                    );
                } catch (_) {}
                console.log('--------------------------------------------------');
            } catch (_) {}
        },
    });
    console.log('[+] NewStringUTF hook 已安装 (仅 ' + TARGET_SO + ')');
}

// ==========================================
// 4. Java：mtgsig 业务入口（最稳）
// ==========================================
function hookJavaMtguard(retryLeft) {
    Java.perform(function () {
        try {
            const InterceptorCls = Java.use(
                'com.meituan.android.common.mtguard.wtscore.plugin.sign.interceptors.CommonCandyInterceptor'
            );
            InterceptorCls.getRequestSignature.overload(
                'java.lang.String',
                'java.net.URI',
                'java.lang.String',
                'java.lang.String',
                'java.lang.String',
                '[B'
            ).implementation = function (method, uri, s2, s3, s4, body) {
                console.log('\n[Java getRequestSignature]');
                console.log('  method:', method);
                console.log('  uri:', uri.toString());
                console.log('  s2/s3/s4:', s2, s3, s4);
                console.log('  body:', body ? body.length + ' bytes' : 'null');

                const ret = this.getRequestSignature(method, uri, s2, s3, s4, body);
                console.log('  => mtgsig:', ret);
                console.log('--------------------------------------------------');
                return ret;
            };
            console.log('[+] Java CommonCandyInterceptor.getRequestSignature 已 hook');
        } catch (e) {
            console.log('[-] Java hook 失败: ' + e);
            if (retryLeft > 0) {
                setTimeout(function () {
                    hookJavaMtguard(retryLeft - 1);
                }, 2000);
            }
        }
    });
}

// ==========================================
// 启动
// ==========================================
let jniHooksInstalled = false;

function installJniHooks(retryLeft) {
    if (jniHooksInstalled) return;

    const addrs = getJniVtableAddrs();
    if (!addrs || !addrs.registerNatives) {
        if (retryLeft > 0) {
            setTimeout(function () {
                installJniHooks(retryLeft - 1);
            }, 500);
            return;
        }
        console.log('[-] 无法解析 RegisterNatives 地址（Java hook 仍可用）');
        return;
    }

    hookRegisterNatives(addrs.registerNatives);
    if (addrs.newStringUTF) hookNewStringUTF(addrs.newStringUTF);
    jniHooksInstalled = true;

    // 如果 libmtguard 已经在内存（例如很早加载），这里也尝试挂偏移
    try {
        hookMtguardOffsetsWhenReady();
    } catch (e) {
        console.log('[-] hookMtguardOffsetsWhenReady 异常: ' + e);
    }
}

function main() {
    console.log('[*] 美团 mtguard / mtgsig 监控启动');
    console.log('[*] TARGET_SO = ' + TARGET_SO);

    const existing = Process.findModuleByName(TARGET_SO);
    if (existing) {
        console.log('[+] ' + TARGET_SO + ' 已在内存 base=' + existing.base);
    } else {
        console.log('[*] ' + TARGET_SO + ' 尚未加载，等待 dlopen / 发请求...');
    }

    try {
        hookDlopen();
    } catch (e) {
        console.log('[-] hookDlopen 异常（可忽略）: ' + e);
    }

    installJniHooks(20);
    hookJavaMtguard(5);
}

// native hook 尽量早；Java hook 走 perform
setImmediate(main);

// frida -Uf com.sankuai.meituan -l 通用劫持Jlog.js
// frida -Uf com.sankuai.meituan -l 完整加密.js
// 美团包名: com.sankuai.meituan


