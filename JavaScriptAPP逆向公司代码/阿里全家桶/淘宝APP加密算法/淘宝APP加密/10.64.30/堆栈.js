// npm install @types/frida-gum --save-dev
'use strict';

const TARGET_SO = 'libsgmainso-6.8.260602.so';
const OFFSETS = {
    dispatch: 0xCC570,
    seed: 0x1068DC,
    blob: 0x107284,
    bundle: 0x10768C,
    xorByte: 0x1075C0,
    blobCall1: 0x107CBC,
    blobCall2: 0x107D0C,
    blobCall3: 0x107D5C,
    resultCall1: 0xCD234,
    resultCall2: 0xCD250,
    resultCall3: 0xCD26C,
    resultCall4: 0xCD288,
    resultCall5: 0xCD2D4,
    resultCall6: 0xCD3B0,
    resultCall7: 0xCD484,
    finalize: 0x1401AC
};

const installed = {};
const seenXorBuffers = {};
let xorLogCount = 0;
let sequence = 0;

function log(message) {
    console.log('[sgtrace] ' + message);
}

function isReadable(address) {
    try {
        if (!address || address.isNull()) {
            return false;
        }
        const range = Process.findRangeByAddress(address);
        return !!range && range.protection.indexOf('r') !== -1;
    } catch (_) {
        return false;
    }
}

function pointerValue(value) {
    try {
        return value || ptr(0);
    } catch (_) {
        return ptr(0);
    }
}

function readCStringSafe(address, maxLength) {
    try {
        address = pointerValue(address);
        if (!isReadable(address)) {
            return null;
        }
        return address.readCString(maxLength || 512);
    } catch (_) {
        return null;
    }
}

function readU32Safe(address) {
    try {
        address = pointerValue(address);
        return isReadable(address) ? address.readU32() : null;
    } catch (_) {
        return null;
    }
}

function readU64Safe(address) {
    try {
        address = pointerValue(address);
        return isReadable(address) ? address.readU64() : null;
    } catch (_) {
        return null;
    }
}

function dumpSafe(address, length) {
    try {
        address = pointerValue(address);
        if (!isReadable(address)) {
            return '<unreadable ' + address + '>';
        }
        return hexdump(address, {
            offset: 0,
            length: Math.min(length || 64, 128),
            header: false,
            ansi: false
        });
    } catch (error) {
        return '<dump failed: ' + error + '>';
    }
}

function describePointer(label, address) {
    address = pointerValue(address);
    const text = readCStringSafe(address, 256);
    if (text !== null && /^[\\x20-\\x7e]*$/.test(text)) {
        log(label + '=' + address + ' cstr="' + text + '"');
        return;
    }
    log(label + '=' + address + ' bytes=\\n' + dumpSafe(address, 48));
}

function printBacktrace(context) {
    try {
        const trace = Thread.backtrace(context, Backtracer.ACCURATE)
            .map(DebugSymbol.fromAddress)
            .join('\\n');
        log('backtrace:\\n' + trace);
    } catch (error) {
        log('backtrace unavailable: ' + error);
    }
}

function contextRegister(context, name) {
    try {
        return pointerValue(context[name]);
    } catch (_) {
        return ptr(0);
    }
}

function moduleOffset(module, address) {
    try {
        return address.sub(module.base);
    } catch (_) {
        return ptr(0);
    }
}

function hookOffset(module, offset, name, callbacks) {
    const address = module.base.add(offset);
    const key = offset.toString(16);

    if (installed[key]) {
        return address;
    }

    try {
        Interceptor.attach(address, callbacks);
        installed[key] = true;
        log('hook ' + name + ' @ ' + address + ' (offset 0x' + key + ')');
        return address;
    } catch (error) {
        log('failed to hook ' + name + ' @ 0x' + key + ': ' + error);
        return null;
    }
}

function logCoreArguments(context, count) {
    const registers = [];
    for (let i = 0; i < count; i++) {
        const value = contextRegister(context, 'x' + i);
        registers.push('x' + i + '=' + value);
    }
    log(registers.join(' '));
}

function installCoreHooks(module) {
    hookOffset(module, OFFSETS.dispatch, 'dispatch', {
        onEnter(context) {
            this.id = ++sequence;
            log('request #' + this.id + ' enter dispatch');
            logCoreArguments(context, 4);
            printBacktrace(context);
        },
        onLeave(retval) {
            log('request #' + this.id + ' leave dispatch retval=' + retval);
        }
    });

    hookOffset(module, OFFSETS.bundle, 'generate_signature_bundle', {
        onEnter(context) {
            this.id = ++sequence;
            log('bundle enter #' + this.id);
            logCoreArguments(context, 3);
            describePointer('bundle.x0', contextRegister(context, 'x0'));
            describePointer('bundle.x1', contextRegister(context, 'x1'));
            printBacktrace(context);
        },
        onLeave(retval) {
            log('bundle leave #' + this.id + ' retval=' + retval);
            describePointer('bundle.result', retval);
        }
    });

    hookOffset(module, OFFSETS.seed, 'build_signature_seed_buffer', {
        onEnter(context) {
            this.id = ++sequence;
            log('seed enter #' + this.id);
            logCoreArguments(context, 5);
            describePointer('seed.x0', contextRegister(context, 'x0'));
            describePointer('seed.x1', contextRegister(context, 'x1'));
            describePointer('seed.x2', contextRegister(context, 'x2'));
            describePointer('seed.x3', contextRegister(context, 'x3'));
        },
        onLeave(retval) {
            log('seed leave #' + this.id + ' retval=' + retval);
            describePointer('seed.result', retval);
        }
    });

    hookOffset(module, OFFSETS.blob, 'derive_signature_blob', {
        onEnter(context) {
            this.id = ++sequence;
            log('blob enter #' + this.id);
            logCoreArguments(context, 7);
            describePointer('blob.x0', contextRegister(context, 'x0'));
            describePointer('blob.x2', contextRegister(context, 'x2'));
            describePointer('blob.ctx1', contextRegister(context, 'x3'));
            describePointer('blob.ctx2', contextRegister(context, 'x4'));
            describePointer('blob.ctx3', contextRegister(context, 'x5'));
            describePointer('blob.ctx4', contextRegister(context, 'x6'));
        },
        onLeave(retval) {
            log('blob leave #' + this.id + ' retval=' + retval);
            describePointer('blob.result', retval);
            const resultData = pointerValue(retval);
            if (isReadable(resultData)) {
                const data = resultData.readPointer();
                const length = readU32Safe(resultData.add(8));
                if (data && length !== null) {
                    log('blob.result data=' + data + ' length=' + length + '\\n' + dumpSafe(data, Math.min(length, 128)));
                }
            }
        }
    });

    [OFFSETS.blobCall1, OFFSETS.blobCall2, OFFSETS.blobCall3].forEach((offset, index) => {
        hookOffset(module, offset, 'blob_call_' + (index + 1), {
            onEnter(context) {
                log('blob call #' + (index + 1) + ' target=' + contextRegister(context, 'x8'));
                logCoreArguments(context, 7);
            }
        });
    });

    [OFFSETS.resultCall1, OFFSETS.resultCall2, OFFSETS.resultCall3,
    OFFSETS.resultCall4, OFFSETS.resultCall5, OFFSETS.resultCall6,
    OFFSETS.resultCall7].forEach((offset, index) => {
        hookOffset(module, offset, 'result_write_' + (index + 1), {
            onEnter(context) {
                log('result write #' + (index + 1) + ' target=' + contextRegister(context, 'x8'));
                describePointer('result.key', contextRegister(context, 'x1'));
                describePointer('result.value', contextRegister(context, 'x2'));
                printBacktrace(context);
            }
        });
    });

    hookOffset(module, OFFSETS.xorByte, 'xor_loop_first_byte', {
        onEnter(context) {
            const buffer = contextRegister(context, 'x21');
            const key = contextRegister(context, 'x22').toUInt32() & 0xff;
            const bufferKey = buffer.toString();
            if (seenXorBuffers[bufferKey] || xorLogCount >= 12) {
                return;
            }
            seenXorBuffers[bufferKey] = true;
            xorLogCount++;
            log('xor stage buffer=' + buffer + ' xor_key=0x' + key.toString(16));
            const data = buffer.readPointer();
            const length = readU32Safe(buffer.add(8));
            log('xor stage data=' + data + ' length=' + length + '\\n' + dumpSafe(data, length || 64));
        }
    });

    hookOffset(module, OFFSETS.finalize, 'finalize_blob', {
        onEnter(context) {
            log('finalize_blob enter');
            logCoreArguments(context, 3);
            describePointer('finalize.x0', contextRegister(context, 'x0'));
            describePointer('finalize.x1', contextRegister(context, 'x1'));
            describePointer('finalize.x2', contextRegister(context, 'x2'));
        },
        onLeave(retval) {
            log('finalize_blob leave retval=' + retval);
            describePointer('finalize.result', retval);
        }
    });

    installCrcHook();
}

function installCrcHook() {
    const crc = Module.findExportByName(null, 'crc32');
    if (!crc || installed.crc32) {
        return;
    }

    try {
        Interceptor.attach(crc, {
            onEnter(args) {
                log('crc32 input=' + args[1] + ' length=' + args[2].toUInt32());
                log('crc32 bytes=\\n' + dumpSafe(args[1], Math.min(args[2].toUInt32(), 128)));
            },
            onLeave(retval) {
                log('crc32 result=0x' + retval.toUInt32().toString(16));
            }
        });
        installed.crc32 = true;
        log('hook crc32 @ ' + crc);
    } catch (error) {
        log('failed to hook crc32: ' + error);
    }
}

function installNewStringUTF(module) {
    let env;
    try {
        env = Java.vm.getEnv();
    } catch (error) {
        log('JNI environment unavailable: ' + error);
        return;
    }

    try {
        const table = env.handle.readPointer();
        const address = table.add(167 * Process.pointerSize).readPointer();
        if (installed.newStringUTF) {
            return;
        }

        Interceptor.attach(address, {
            onEnter(args) {
                const caller = this.returnAddress;
                const callerModule = Process.findModuleByAddress(caller);
                if (!callerModule || callerModule.name !== TARGET_SO) {
                    return;
                }

                const value = readCStringSafe(args[1], 4096);
                if (value === null) {
                    return;
                }

                if (value.indexOf('x-sign') !== -1 ||
                    value.indexOf('x-mini-wua') !== -1 ||
                    value.indexOf('x-sgext') !== -1 ||
                    value.indexOf('&sign=') !== -1) {
                    log('JNI NewStringUTF caller offset=' + moduleOffset(module, caller));
                    log('JNI value=' + value);
                    printBacktrace(this.context);
                }
            }
        });
        installed.newStringUTF = true;
        log('hook NewStringUTF @ ' + address);
    } catch (error) {
        log('failed to hook NewStringUTF: ' + error);
    }
}

function waitForTarget() {
    const module = Process.findModuleByName(TARGET_SO);
    if (!module) {
        setTimeout(waitForTarget, 100);
        return;
    }

    log('target loaded base=' + module.base + ' size=0x' + module.size.toString(16));
    installCoreHooks(module);

    Java.perform(function () {
        installNewStringUTF(module);
    });
}

setImmediate(waitForTarget);

// Spawn 模式：frida -U -f com.taobao.taobao -l 堆栈.js --no-pause
// 附加模式：frida -U -n com.taobao.taobao -l 堆栈.js

