'use strict';

const TARGET_SO = 'libmetasec_ml.so';

const OFFSET = {
    CALLBACK_LOOKUP: 0x6A760,
    CALLBACK_LOOKUP_RETURN_IN_DISPATCHER: 0x12FE6,
    KEY_NEW_STRING_UTF_RETURN: 0x706BA,
    VALUE_NEW_STRING_UTF_RETURN: 0x706D2
};

const CONFIG = {
    hookCallbackLookup: true,
    printBacktrace: true,
    printOtherHeaders: false
};

const threadStates = new Map();
let targetModule = null;
let installed = false;

function normalizeThumb(address) {
    return Process.arch === 'arm' ? address.and(ptr('0xfffffffe')) : address;
}

function moduleOffset(address) {
    const normalized = normalizeThumb(address);
    const owner = Process.findModuleByAddress(normalized);
    if (owner === null) {
        return normalized.toString();
    }
    return `${owner.name}+0x${normalized.sub(owner.base).toString(16)}`;
}

function targetOffset(address) {
    return normalizeThumb(address).sub(targetModule.base).toUInt32();
}

function isInsideTarget(address) {
    const normalized = normalizeThumb(address);
    return normalized.compare(targetModule.base) >= 0
        && normalized.compare(targetModule.base.add(targetModule.size)) < 0;
}

function safeReadCString(address, length) {
    try {
        if (address === null || address.isNull()) {
            return null;
        }
        const range = Process.findRangeByAddress(address);
        if (range === null || range.protection.indexOf('r') === -1) {
            return null;
        }
        return address.readCString(length);
    } catch (e) {
        return null;
    }
}

function safeReadPointer(address) {
    try {
        if (address === null || address.isNull()) {
            return null;
        }
        const range = Process.findRangeByAddress(address);
        if (range === null || range.protection.indexOf('r') === -1) {
            return null;
        }
        return address.readPointer();
    } catch (e) {
        return null;
    }
}

function normalizeHeaderName(rawKey) {
    if (!rawKey) return null;
    const lowerKey = rawKey.toLowerCase();
    if (lowerKey.includes('x-gorgon')) return 'X-Gorgon';
    if (lowerKey.includes('x-khronos')) return 'X-Khronos';
    if (lowerKey.includes('x-tyhon')) return 'X-Tyhon';
    return null;
}

function extractHeaderValue(headerName, rawValue) {
    if (!rawValue) return null;

    if (headerName === 'X-Gorgon') {
        const match = rawValue.match(/0404[0-9a-fA-F]{48}/);
        return match ? match[0] : null;
    } else if (headerName === 'X-Khronos') {
        const match = rawValue.match(/\d{10}/);
        return match ? match[0] : null;
    } else if (headerName === 'X-Tyhon') {
        const match = rawValue.match(/[A-Za-z0-9+/=]{10,}/);
        return match ? match[0] : null;
    }
    return null;
}

function getThreadState(threadId) {
    let state = threadStates.get(threadId);
    if (state === undefined) {
        state = {
            pendingKey: null,
            pendingKeyCaller: null,
            callbackCandidates: [],
            latestCallback: null
        };
        threadStates.set(threadId, state);
    }
    return state;
}

function printNativeBacktrace(context) {
    if (!CONFIG.printBacktrace) {
        return;
    }

    try {
        const trace = Thread.backtrace(context, Backtracer.ACCURATE)
            .map(address => `    ${moduleOffset(address)}  ${DebugSymbol.fromAddress(normalizeThumb(address))}`)
            .join('\n');
        console.log(`[Native 调用栈]\n${trace}`);
    } catch (e) {
        console.log(`[!] 获取调用栈失败: ${e}`);
    }
}

function installCallbackLookupHook() {
    if (!CONFIG.hookCallbackLookup) {
        console.log('[!] 真实回调地址探针已关闭');
        return;
    }

    let hookAddress = targetModule.base.add(OFFSET.CALLBACK_LOOKUP);
    if (Process.arch === 'arm') {
        hookAddress = hookAddress.or(1);
    }

    try {
        Interceptor.attach(hookAddress, {
            onEnter() {
                const callerOffset = targetOffset(this.returnAddress);
                this.fromGorgonDispatcher = callerOffset === OFFSET.CALLBACK_LOOKUP_RETURN_IN_DISPATCHER;
                // 修复点：使用内置 this.threadId，避免自定义赋值触发只读错误
                this.curThreadId = this.threadId;
            },
            onLeave(retval) {
                if (!this.fromGorgonDispatcher || retval.isNull()) {
                    return;
                }

                const callback = safeReadPointer(retval);
                const callbackContext = safeReadPointer(retval.add(Process.pointerSize));
                if (callback === null || callback.isNull()) {
                    return;
                }

                const state = getThreadState(this.curThreadId);
                const callbackInfo = {
                    record: retval,
                    address: callback,
                    context: callbackContext,
                    location: moduleOffset(callback)
                };

                state.latestCallback = callbackInfo;
                if (!state.callbackCandidates.some(item => normalizeThumb(item.address).equals(normalizeThumb(callback)))) {
                    state.callbackCandidates.push(callbackInfo);
                    console.log(`[算法候选] thread=${this.curThreadId} record=${retval}`);
                    console.log(`    实际函数: ${callback} (${callbackInfo.location})`);
                    console.log(`    上下文: ${callbackContext}`);
                }
            }
        });

        console.log(`[+] 已安装真实回调地址探针: ${TARGET_SO}+0x${OFFSET.CALLBACK_LOOKUP.toString(16)}`);
    } catch (e) {
        console.log(`[!] 回调地址探针安装失败: ${e}`);
    }
}

function installNewStringUTFHook() {
    let env;
    let newStringUTF;

    try {
        env = Java.vm.getEnv();
        const functionTable = env.handle.readPointer();
        newStringUTF = functionTable.add(167 * Process.pointerSize).readPointer();
    } catch (e) {
        console.log(`[!] 获取 JNIEnv->NewStringUTF 失败: ${e}`);
        return false;
    }

    Interceptor.attach(newStringUTF, {
        onEnter(args) {
            if (!isInsideTarget(this.returnAddress)) {
                return;
            }

            const callerOffset = targetOffset(this.returnAddress);
            if (callerOffset !== OFFSET.KEY_NEW_STRING_UTF_RETURN
                && callerOffset !== OFFSET.VALUE_NEW_STRING_UTF_RETURN) {
                return;
            }

            const threadId = this.threadId;
            const state = getThreadState(threadId);
            const raw = safeReadCString(args[1], 512);
            if (raw === null) {
                return;
            }

            if (callerOffset === OFFSET.KEY_NEW_STRING_UTF_RETURN) {
                state.pendingKey = raw;
                state.pendingKeyCaller = callerOffset;
                return;
            }

            const key = state.pendingKey;
            state.pendingKey = null;
            if (key === null) {
                return;
            }

            const header = normalizeHeaderName(key);
            if (header === null) {
                if (CONFIG.printOtherHeaders) {
                    console.log(`[其他参数] ${key} = ${raw.substring(0, 128)}`);
                }
                return;
            }

            const extractedValue = extractHeaderValue(header, raw);
            const value = extractedValue === null ? raw.substring(0, 128) : extractedValue;

            console.log('\n================================================================');
            console.log(`[+] 捕获到 ${header}: ${value}`);
            console.log(`[长度] ${value.length}`);
            console.log(`[Native 键转换位置] ${TARGET_SO}+0x${state.pendingKeyCaller.toString(16)}`);
            console.log(`[Native 值转换位置] ${TARGET_SO}+0x${callerOffset.toString(16)}`);

            if (state.latestCallback !== null) {
                console.log('[本次生成前最后一个算法回调]');
                console.log(`    函数地址: ${state.latestCallback.address}`);
                console.log(`    具体位置: ${state.latestCallback.location}`);
                console.log(`    回调记录: ${state.latestCallback.record}`);
                console.log(`    回调上下文: ${state.latestCallback.context}`);
            } else {
                console.log('[本次生成前最后一个算法回调] 未捕获到');
            }

            if (state.callbackCandidates.length > 0) {
                console.log('[本线程经过的算法候选列表]');
                state.callbackCandidates.forEach((item, index) => {
                    console.log(`    ${index + 1}. ${item.location} address=${item.address} context=${item.context}`);
                });
            }

            printNativeBacktrace(this.context);
            console.log('================================================================\n');

            state.callbackCandidates = [];
            state.latestCallback = null;
        }
    });

    console.log(`[+] 已 Hook JNIEnv->NewStringUTF: ${newStringUTF}`);
    return true;
}

function install() {
    if (installed) {
        return;
    }

    targetModule = Process.findModuleByName(TARGET_SO);
    if (targetModule === null) {
        setTimeout(install, 500);
        return;
    }

    if (!installNewStringUTFHook()) {
        setTimeout(install, 500);
        return;
    }

    installed = true;
    console.log(`[+] ${TARGET_SO} base=${targetModule.base}, size=0x${targetModule.size.toString(16)}`);
    installCallbackLookupHook();
    console.log('[+] 安装完成，请刷新首页或打开文章触发请求');
}

setImmediate(function () {
    Java.perform(function () {
        install();
    });
});




