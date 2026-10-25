'use strict';
/**
 * 小红书 libxyass.so 9.40.0 完整 Hook + RPC导出 脚本
 */
const SO_NAME = 'libxyass.so';
// ── 关键偏移量 (相对 SO 基址) ──────────────────────────────────
const OFF = {
    sub_45764:   0x45764,  // JNI 入口
    sub_467DC:   0x467DC,  // 加密包装器
    sub_4B3D0:   0x4B3D0,  // 核心 RC4 + Base64
    sub_1E08C:   0x1E08C,  // 字符串拼接
    sub_2879C:   0x2879C,  // 序列化 (旧 0x28820)
    OFF_93090:   0x93090,  // off_93090 数据段指针 (RC4 密钥间接寻址)
    RC4_KEY_OFF: 0xA5BE58, // off_93090 解引用后 + 此偏移 = RC4 密钥 (13 字节)
};
// ── 工具函数 ────────────────────────────────────────────────────
function waitModule(name, timeoutMs) {
    return new Promise((resolve, reject) => {
        const startedAt = Date.now();
        const timer = setInterval(() => {
            const module = Process.findModuleByName(name);
            if (module) {
                clearInterval(timer);
                resolve(module);
                return;
            }
            if (Date.now() - startedAt >= timeoutMs) {
                clearInterval(timer);
                reject(new Error('等待模块超时: ' + name));
            }
        }, 200);
    });
}
function safeU32(value) {
    try {
        return value.toUInt32();
    } catch (_) {
        return 0;
    }
}
function ptrToHex(pointer, length) {
    try {
        if (!pointer || pointer.isNull()) return 'NULL';
        const bytes = pointer.readByteArray(length);
        if (!bytes) return 'EMPTY';
        const arr = new Uint8Array(bytes);
        let hex = '';
        for (let i = 0; i < arr.length; i++) {
            hex += ('0' + arr[i].toString(16)).slice(-2) + ' ';
        }
        return hex.trim();
    } catch (_) {
        return 'READ_ERROR';
    }
}
function dumpPointer(label, pointer, requestedLength) {
    try {
        if (!pointer || pointer.isNull()) {
            console.log(label + ': NULL');
            return;
        }
        const range = Process.findRangeByAddress(pointer);
        if (!range || range.protection.indexOf('r') === -1) {
            console.log(label + ': ' + pointer + ' 不可读');
            return;
        }
        let length = requestedLength || 64;
        length = Math.max(1, Math.min(length, 512));
        console.log(
            label + ' @ ' + pointer + '\n' +
            hexdump(pointer, {
                offset: 0,
                length: length,
                header: true,
                ansi: false
            })
        );
        try {
            const text = pointer.readUtf8String(Math.min(length, 512));
            if (text) {
                console.log(label + ' UTF-8: ' + JSON.stringify(text));
            }
        } catch (_) {}
    } catch (error) {
        console.log(label + ' dump error: ' + error.message);
    }
}
// 读取 libc++ std::string (SSO 或 heap)
function readStdString(obj) {
    try {
        if (!obj || obj.isNull()) return null;
        const firstByte = obj.readU8();
        const isLong = (firstByte & 1) !== 0;
        if (isLong) {
            const capacity = obj.readU64().toNumber();
            const size = obj.add(8).readU64().toNumber();
            const data = obj.add(16).readPointer();
            if (size < 0 || size > 0x100000) return null;
            return { data, size, capacity, isLong: true };
        } else {
            const size = firstByte >> 1;
            const data = obj.add(1);
            if (size > 22) return null;
            return { data, size, capacity: 22, isLong: false };
        }
    } catch (_) {
        return null;
    }
}
function dumpStdString(label, obj) {
    const result = readStdString(obj);
    if (!result) {
        console.log(label + ': 无法读取 std::string');
        return null;
    }
    console.log(
        label + ' (size=' + result.size + ', long=' + result.isLong + ')'
    );
    if (result.size > 0 && result.size < 0x100000) {
        dumpPointer(label, result.data, Math.min(result.size, 512));
    }
    return result;
}
// 读取类似 vector 的结构 {data*, size}
function readVectorLike(object) {
    try {
        if (!object || object.isNull()) return null;
        const data = object.readPointer();
        const size = object.add(8).readU64().toNumber();
        if (size < 0 || size > 0x100000) return null;
        return { data, size };
    } catch (_) {
        return null;
    }
}
// 读取 DynamicBuffer {data*, length, capacity}
function readDynamicBuffer(object) {
    try {
        if (!object || object.isNull()) return null;
        const data = object.readPointer();
        const length = object.add(8).readU64().toNumber();
        const capacity = object.add(16).readU64().toNumber();
        if (length < 0 || length > 0x100000) return null;
        if (capacity < length || capacity > 0x1000000) return null;
        return { data, length, capacity };
    } catch (_) {
        return null;
    }
}
// 从数据段读取 RC4 密钥 (替代中段 Hook)
// 链路: base+0x93090 -> 解引用得到指针 ptr -> ptr + 0xA5BE58 = 13字节RC4密钥
function readRC4KeyFromData(base) {
    try {
        const offPtr = base.add(OFF.OFF_93090);
        const derefed = offPtr.readPointer();
        if (!derefed || derefed.isNull()) {
            return { error: 'off_93090 解引用为 NULL' };
        }
        const keyPtr = derefed.add(OFF.RC4_KEY_OFF);
        const range = Process.findRangeByAddress(keyPtr);
        if (!range || range.protection.indexOf('r') === -1) {
            return { error: '密钥地址不可读: ' + keyPtr };
        }
        const keyBytes = keyPtr.readByteArray(13);
        if (!keyBytes) {
            return { error: '读取 13 字节失败' };
        }
        const arr = new Uint8Array(keyBytes);
        let hex = '';
        let ascii = '';
        for (let i = 0; i < arr.length; i++) {
            hex += ('0' + arr[i].toString(16)).slice(-2) + ' ';
            ascii += (arr[i] >= 32 && arr[i] < 127) ? String.fromCharCode(arr[i]) : '.';
        }
        return {
            keyPtr: keyPtr,
            hex: hex.trim(),
            ascii: ascii,
            bytes: arr
        };
    } catch (e) {
        return { error: 'readRC4KeyFromData 异常: ' + e.message };
    }
}
// ── Hook: 核心 RC4 + Base64 加密 sub_4B3D0 ─────────────────────
// sub_4B3D0(W0 mode, X1 input1, W2 len1, W3 version,
//           X4 input2, X5 data, W6 datalen, X8 output)
function hookCoreEncryption(base) {
    const address = base.add(OFF.sub_4B3D0);
    const moduleBase = base;
    console.log('[+] Hook sub_4B3D0 (核心RC4+Base64) @ ' + address);
    console.log('[+] 首条指令: ' + Instruction.parse(address));
    Interceptor.attach(address, {
        onEnter(args) {
            this.resultObject = this.context.x8;
            const mode = safeU32(args[0]);
            const input1 = args[1];
            const len1 = safeU32(args[2]);
            const version = safeU32(args[3]);
            const input2 = args[4];
            const data = args[5];
            const dataLen = safeU32(args[6]);
            const keyInfo = readRC4KeyFromData(moduleBase);
            if (keyInfo.error) {
                console.log('[RC4 KEY] 读取失败: ' + keyInfo.error);
            } else {
                console.log('[RC4 KEY] 密钥地址 = ' + keyInfo.keyPtr);
                console.log('[RC4 KEY] 13字节密钥: ' + keyInfo.hex);
                console.log('[RC4 KEY] ASCII: ' + keyInfo.ascii);
            }
            if (input1 && !input1.isNull()) {
                dumpStdString('[sub_4B3D0] input1 (a2)', input1);
            }
            if (input2 && !input2.isNull()) {
                dumpStdString('[sub_4B3D0] input2 (a5)', input2);
            }
            if (dataLen > 0 && dataLen < 0x10000) {
                dumpPointer('[sub_4B3D0] data (a6)', data, Math.min(dataLen, 256));
            }
        },
        onLeave(retval) {
            console.log('┌──────────────────────────────────────────────┐');
            console.log('│       sub_4B3D0 核心加密 LEAVE                │');
            console.log('└──────────────────────────────────────────────┘');
            console.log('  X0/return = ' + retval);
            const result = readStdString(this.resultObject);
            if (result) {
                console.log(
                    '[sub_4B3D0] 输出 Base64 (size=' + result.size + ')'
                );
                if (result.size > 0 && result.size < 0x100000) {
                    dumpPointer('[sub_4B3D0] Base64输出', result.data, Math.min(result.size, 512));
                }
            } else {
                console.log('[sub_4B3D0] 无法读取输出 std::string');
                dumpPointer('[sub_4B3D0] raw output', this.resultObject, 64);
            }
            console.log('════════════════════════════════════════════════\n');
        }
    });
}
// ── Hook: 加密包装器 sub_467DC ───────────────────────────────────
function hookEncryptionWrapper(base) {
    const address = base.add(OFF.sub_467DC);
    console.log('[+] Hook sub_467DC (加密包装器) @ ' + address);
    console.log('[+] 首条指令: ' + Instruction.parse(address));
    Interceptor.attach(address, {
        onEnter(args) {
            this.arg1 = args[0];
            this.arg2 = args[1];
            this.arg3 = args[2];
            console.log('\n┌──────────────────────────────────────────────┐');
            console.log('│       sub_467DC 加密包装器 ENTER             │');
            console.log('└──────────────────────────────────────────────┘');
            console.log('  X1 = ' + args[0]);
            console.log('  X2 = ' + args[1]);
            console.log('  X3 = ' + args[2]);
            try {
                const version = args[2].readU32();
                console.log('  *X3 (version) = ' + version);
            } catch (_) {}
        },
        onLeave(retval) {
            console.log('┌──────────────────────────────────────────────┐');
            console.log('│       sub_467DC 加密包装器 LEAVE              │');
            console.log('└──────────────────────────────────────────────┘');
            console.log('  X0/return = ' + retval);
            console.log('─────────────────────────────────────────────────\n');
        }
    });
}
// ── Hook: 字符串拼接 sub_1E08C ───────────────────────────────────
function hookShieldAssembly(base) {
    const address = base.add(OFF.sub_1E08C);
    console.log('[+] Hook sub_1E08C (Shield拼接) @ ' + address);
    console.log('[+] 首条指令: ' + Instruction.parse(address));
    Interceptor.attach(address, {
        onEnter(args) {
            this.outputStr = this.context.x8;
            this.prefix = args[0];
            this.encResult = args[1];
            try {
                const prefixStr = args[0].readUtf8String(64);
                if (prefixStr) {
                    console.log('  前缀内容: ' + JSON.stringify(prefixStr));
                }
            } catch (_) {
                dumpPointer('[sub_1E08C] 前缀', args[0], 16);
            }
            dumpStdString('[sub_1E08C] encResult', args[1]);
        },
        onLeave() {
            const result = readStdString(this.outputStr);
            if (result && result.size > 0 && result.size < 0x100000) {
                console.log('[sub_1E08C] ★ Shield最终输出 (size=' + result.size + '):');
                dumpPointer('[sub_1E08C] ★ Shield输出', result.data, Math.min(result.size, 512));
                try {
                    const shieldStr = result.data.readUtf8String(Math.min(result.size, 512));
                    if (shieldStr) {
                        console.log('[sub_1E08C] ★ Shield字符串: ' + JSON.stringify(shieldStr));
                    }
                } catch (_) {}
            }
            console.log('─────────────────────────────────────────────────\n');
        }
    });
}
// ── Hook: 序列化函数 sub_2879C ────
function hookSerialization(base) {
    const address = base.add(OFF.sub_2879C);
    const oldOffsetAddr = base.add(0x28820);
    console.log('[+] Hook sub_2879C (序列化函数) @ ' + address);
    console.log('[+] 旧版偏移 0x28820 现在地址: ' + oldOffsetAddr);
    console.log('[+] 0x28820 处指令: ' + Instruction.parse(oldOffsetAddr));
    console.log('[+] 首条指令: ' + Instruction.parse(address));
    Interceptor.attach(address, {
        onEnter(args) {
            this.resultObj = args[0];
            this.outputBuf = args[1];
            console.log('\n┌──────────────────────────────────────────────┐');
            console.log('│       sub_2879C 序列化函数 ENTER             │');
            console.log('│  (旧版 0x28820 现在此外函数内)               │');
            console.log('└──────────────────────────────────────────────┘');
            console.log('  X0/result_obj   = ' + args[0]);
            console.log('  X2/output_buf   = ' + args[1]);
            const before = readDynamicBuffer(this.outputBuf);
            if (before) {
                console.log(
                    '[sub_2879C] before: length=' + before.length +
                    ', capacity=' + before.capacity
                );
                if (before.length > 0) {
                    dumpPointer('[sub_2879C] before', before.data, Math.min(before.length, 256));
                }
            } else {
                dumpStdString('[sub_2879C] output_buf', this.outputBuf);
            }
            try {
                for (let i = 2; i <= 5; i++) {
                    const fieldPtr = args[0].add(i * 8).readPointer();
                    const fieldEnd = args[0].add(i * 8 + 8).readPointer();
                    const fieldLen = fieldEnd.sub(fieldPtr).toInt32();
                    if (fieldLen > 0 && fieldLen < 0x10000) {
                        console.log('  字段' + i + ': ptr=' + fieldPtr + ', len=' + fieldLen);
                        dumpPointer('  字段' + i + ' 数据', fieldPtr, Math.min(fieldLen, 64));
                    }
                }
            } catch (_) {}
        },
        onLeave() {
            const after = readDynamicBuffer(this.outputBuf);
            if (after) {
                console.log(
                    '[sub_2879C] after: length=' + after.length +
                    ', capacity=' + after.capacity
                );
                if (after.length > 0) {
                    dumpPointer('[sub_2879C] after', after.data, Math.min(after.length, 512));
                    try {
                        const text = after.data.readUtf8String(Math.min(after.length, 512));
                        if (text) {
                            console.log('[sub_2879C] 序列化输出: ' + JSON.stringify(text));
                        }
                    } catch (_) {}
                }
            } else {
                const strResult = readStdString(this.outputBuf);
                if (strResult) {
                    console.log('[sub_2879C] after (std::string, size=' + strResult.size + '):');
                    if (strResult.size > 0) {
                        dumpPointer('[sub_2879C] after', strResult.data, Math.min(strResult.size, 512));
                    }
                }
            }
            console.log('─────────────────────────────────────────────────\n');
        }
    });
}
// ── Hook: JNI 入口 sub_45764 ────────────────────────────────────
function hookJNIEntry(base) {
    const address = base.add(OFF.sub_45764);
    console.log('[+] Hook sub_45764 (JNI入口) @ ' + address);
    console.log('[+] 首条指令: ' + Instruction.parse(address));
    Interceptor.attach(address, {
        onEnter(args) {
            try {
                const bt = Thread.backtrace(this.context, Backtracer.FUZZY)
                    .map(DebugSymbol.fromAddress)
                    .join('\n');
                console.log('  Backtrace:\n' + bt);
            } catch (e) {
                console.log('  Backtrace 失败: ' + e.message);
            }
        },
        onLeave(retval) {
        }
    });
}
// ── Hook: HTTP 请求头打印 (Java 层 OkHttp3) ──────────────────────
function printOkHttpRequest(request, tag) {
    try {
        const url = request.url();
        const urlStr = url.toString();
        const method = request.method();
        const headers = request.headers();
        console.log('\n╔════════════════════════════════════════════╗');
        console.log('║  ' + tag + ' OkHttp3 Request');
        console.log('╚════════════════════════════════════════════╝');
        console.log('  Method   = ' + method);
        console.log('  URL      = ' + urlStr);
        try {
            const querySize = url.querySize();
            if (querySize > 0) {
                console.log('  Params (' + querySize + ' 项):');
                for (let i = 0; i < querySize; i++) {
                    const name = url.queryParameterName(i);
                    const value = url.queryParameterValue(i);
                    console.log('    ' + name + ' = ' + (value ? value : ''));
                }
            }
        } catch (e) {
            try {
                const query = url.query();
                if (query && query.length > 0) {
                    console.log('  Params (raw query):');
                    console.log('    ' + query);
                }
            } catch (_) {}
        }
        try {
            const body = request.body();
            if (body !== null) {
                let contentType = '';
                try {
                    const ct = body.contentType();
                    if (ct !== null) contentType = ct.toString();
                } catch (_) {}
                const Buffer = Java.use('okio.Buffer');
                const buffer = Buffer.$new();
                body.writeTo(buffer);
                const bodyStr = buffer.readUtf8();
                console.log('  Body (' + contentType + ', ' + bodyStr.length + ' 字节):');
                if (bodyStr.length > 1000) {
                    console.log('    ' + bodyStr.substring(0, 1000) + '... [截断]');
                } else {
                    console.log('    ' + bodyStr);
                }
            }
        } catch (e) {}
        console.log('  Headers (' + headers.size() + ' 项):');
        const size = headers.size();
        for (let i = 0; i < size; i++) {
            const name = headers.name(i);
            const value = headers.value(i);
            console.log('    ' + name + ': ' + value);
        }
    } catch (e) {
        console.log('  [printOkHttpRequest] error: ' + e.message);
    }
}
function hookHttpHeaders() {
    Java.perform(function () {
        try {
            const Builder = Java.use('okhttp3.Request$Builder');
            Builder.build.implementation = function () {
                const request = this.build();
                printOkHttpRequest(request, '[Builder.build]');
                return request;
            };
            console.log('[+] OkHttp3 Request$Builder.build() hooked');
        } catch (e) {
            console.log('[-] OkHttp3 Builder.build hook failed: ' + e.message);
        }
    });
}
// ========== RPC 导出【重点】给Python调用生成shield ==========
let moduleBase = null;
rpc.exports = {
    setBase: function(baseStr){
        moduleBase = ptr(baseStr);
        return "ok";
    },
    // 核心：输入序列化后的原始字符串，返回最终shield
    genShield: async function(serializedData){
        if(!moduleBase) return {err:"so模块未加载"};
        // 这里你后续调试确认：sub_467DC / sub_4B3D0 的入参组装
        // 现阶段先用你原有链路，你可以先跑，抓真实入参后完善
        // 【重要】你先运行frida脚本，手动触发一次homefeed请求，拿到：
        // 1.sub_2879C输出的序列化原始串
        // 2.sub_1E08C的固定前缀
        // 3.sub_4B3D0的mode/version等固定入参
        return {tip:"需要先抓真实序列化原始串+固定前缀，我可以补全直接调用so函数生成shield的代码"};
    }
}
// ── 主函数 ──────────────────────────────────────────────────────
async function main() {
    const module = await waitModule(SO_NAME, 30000);
    moduleBase = module.base;
    console.log('\n');
    console.log('══════════════════════════════════════════════════');
    console.log('  小红书 libxyass.so 9.40.0 完整 Hook + RPC');
    console.log('══════════════════════════════════════════════════');
    console.log('[+] ' + SO_NAME);
    console.log('[+] base = ' + module.base);
    console.log('[+] size = 0x' + module.size.toString(16));
    console.log('');
    console.log('[+] 关键偏移汇总:');
    console.log('    sub_45764 (JNI入口)     = 0x' + OFF.sub_45764.toString(16));
    console.log('    sub_467DC (加密包装器)  = 0x' + OFF.sub_467DC.toString(16));
    console.log('    sub_4B3D0 (核心RC4+Base64) = 0x' + OFF.sub_4B3D0.toString(16));
    console.log('    sub_1E08C (Shield拼接)  = 0x' + OFF.sub_1E08C.toString(16));
    console.log('    sub_2879C (序列化/旧0x28820) = 0x' + OFF.sub_2879C.toString(16));
    console.log('    off_93090 (RC4密钥间接指针) = 0x' + OFF.OFF_93090.toString(16));
    console.log('    RC4密钥偏移 (+0xA5BE58)   = 0x' + OFF.RC4_KEY_OFF.toString(16));
    console.log('');
    hookCoreEncryption(module.base);
    hookEncryptionWrapper(module.base);
    hookShieldAssembly(module.base);
    hookSerialization(module.base);
    hookJNIEntry(module.base);
    hookHttpHeaders();
    console.log('');
    console.log('[+] 所有 Hook 已就绪, 请操作 App 触发网络请求');
    console.log('[+] 重点抓取：sub_2879C序列化输出、sub_1E08C前缀、最终shield');
    console.log('[+] 抓完这3样，rpc.genShield就可以直接全自动生成shield');
    console.log('');
}
setImmediate(() => {
    main().catch(error => {
        console.log('[-] ' + error.stack);
    });
});




// frida -Uf com.xingin.xhs -l test.js
