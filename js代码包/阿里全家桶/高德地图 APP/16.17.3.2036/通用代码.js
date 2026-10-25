// ==================== 配置区 ====================
const soKeyword = "libsgmainso-6.7.260202.so";

const targetFuncAddrs = [
    0x156ACC,
    0xD4628
];

function safeReadMemory(addr) {
    if (addr.isNull()) return "null";
    try {
        var range = Process.findRangeByAddress(addr);
        if (range !== null) {
            var str = addr.readCString();
            if (str && str.length > 0) return `[String] "${str}"`;

            var buf = addr.readByteArray(16);
            return `[HexDump] ${buf_to_hex(buf)}`;
        }
    } catch (e) {}
    return `[RawValue] ${addr}`;
}

function buf_to_hex(buffer) {
    return Array.prototype.map.call(new Uint8Array(buffer), function(x) {
        return ('00' + x.toString(16)).slice(-2);
    }).join(' ');
}

function hookMultipleFunctions(soModule) {
    const baseAddr = soModule.base;
    console.log(`[+] 成功锁定 ${soModule.name}，开始注入批量 Hook...`);

    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);

        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                this.currentOffset = offset;

                console.log(`\n==================== [触发 Hook: 0x${offset.toString(16)}] ====================`);

                if (offset === 0xD4628) {
                    console.log("[*] 检测到处于算法最终出口 (LDR X0, [SP, #0x180])：");
                    try {
                        // 【超级修复】：使用全局 ptr() 强制包裹寄存器，解决丢失函数对象的问题
                        var rawSp = this.context.sp;
                        var sp_180 = ptr(rawSp).add(0x180);
                        console.log(`    - 栈指针 SP 地址: ${rawSp} -> [SP + 0x180] 目标内存地址: ${sp_180}`);

                        // 直接拉取这个栈地址里的 8 字节数据看是什么
                        var resultPtr = Memory.readPointer(sp_180);
                        console.log(`    - 栈内存储的数据(十六进制): ${resultPtr}`);

                        // Dump 这一块的内存，直接肉眼看它算好的密文
                        console.log(`    - [SP + 0x180] 连续 64 字节内存视窗:`);
                        console.log(hexdump(sp_180, { length: 64, header: true, answers: true }));

                    } catch(e) {
                        console.log(`    - 读取栈指定偏移失败: ${e.message}`);
                    }
                } else {
                    // 内部拼接函数，打印 20 个参数
                    for (let i = 0; i < 20; i++) {
                        var argValue = args[i];
                        if (!argValue.isNull()) {
                            console.log(`    -> 参数 Arg ${i}: ${safeReadMemory(argValue)}`);
                        }
                    }
                }
            },
            onLeave: function(retVal) {
                if (this.currentOffset === 0xD4628) {
                    console.log(`[0xD4628 出口指令执行完毕]：`);
                    console.log(`    -> 此时 X0 寄存器已经被赋值。X0 寄存器原始值: ${retVal}`);

                    try {
                        if (!retVal.isNull()) {
                            // 1. 尝试当成纯文本指针读取（看是不是 32位 或 40位 的 Sign 字符串）
                            var checkRange = Process.findRangeByAddress(retVal);
                            if (checkRange !== null) {
                                console.log(`    -> 【大发现】X0 指向的字符串结果: "${retVal.readCString()}"`);
                                console.log(`    -> 对应内存 dump:\n${hexdump(retVal, { length: 48 })}`);
                            }
                        }
                    } catch(e){
                        console.log(`    -> 尝试将 X0 视作指针解析失败（可能此时 X0 里存的不是指针，而是纯数值结果）`);
                    }
                    console.log("==============================================================\n");
                    return;
                }

                try {
                    if (!retVal.isNull()) {
                        console.log(`[偏移 0x${this.currentOffset.toString(16)}] 函数离开，原始返回值: ${retVal}`);
                    }
                } catch (e) {}
            }
        });
    });
}

function init() {
    console.log("[*] 正在扫描内存中的加密组件...");
    var targetSo = null;
    Process.enumerateModules().forEach(function(m) {
        if (m.name.indexOf(soKeyword) !== -1) {
            targetSo = m;
        }
    });

    if (targetSo) {
        hookMultipleFunctions(targetSo);
    } else {
        var dlopenSymbols = ["dlopen", "android_dlopen_ext"];
        dlopenSymbols.forEach(function(symbol) {
            var funcPtr = Module.findExportByName(null, symbol);
            if (funcPtr) {
                Interceptor.attach(funcPtr, {
                    onEnter: function(args) { this.soPath = args[0].readCString(); },
                    onLeave: function(retval) {
                        if (this.soPath && this.soPath.indexOf(soKeyword) !== -1) {
                            setTimeout(function() {
                                var loadedSo = null;
                                Process.enumerateModules().forEach(function(m) {
                                    if (m.name.indexOf(soKeyword) !== -1) loadedSo = m;
                                });
                                if (loadedSo) hookMultipleFunctions(loadedSo);
                            }, 500);
                        }
                    }
                });
            }
        });
    }
}

setImmediate(init);



