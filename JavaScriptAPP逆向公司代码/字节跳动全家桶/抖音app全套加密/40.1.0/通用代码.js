    // ==================== 配置区 ====================
// 【核心说明】所有偏移量 + SO 对应功能注释
// SO 说明：
//    libmetasec_ml.so  →  红果/小荷健康 核心加密算法 SO（metasec 加密层）
//    libsscronet.so    →  网络底层 SO（存放函数指针表，用于定位真实加密函数）
const soName = "libmetasec_ml.so";       // 主加密SO：metasec 加密核心库
const watchSoName = "libmetasec_ml.so";    // 指针监控SO：网络层 + 函数指针表

// 批量Hook偏移
// 0x27d288  →  加密主控函数 / 签名计算入口（URL加密、参数签名总入口）
const targetFuncAddrs = [
// 0x2DD870,
// 0xFE46C,
// 0x2E0120,
// 0x17700C,
// ===============base64=====================
0x2E7FE8
];

// 指针监控偏移
// 0x5F5458  →  加密函数指针存储地址（用于动态定位被隐藏的加密函数）g
const watchOffsets = [
    0x3FD898
    // 0x3589F0
];

// ==================== 1. 指针监控函数 ====================
function startPointerWatcher() {
    console.log("[*] 开始 Hook 小荷健康 metasec 函数指针...");

    try {
        const so = Process.findModuleByName(watchSoName);
        if (!so) {
            console.error("[-] 未找到 " + watchSoName);
            Process.enumerateModules().forEach(m => {
                console.log("    " + m.name);
            });
            return;
        }

        console.log("[+] 找到 " + watchSoName + "，基址：" + so.base);

        const pointerList = watchOffsets.map(offset => ({
            name: "qword_" + offset.toString(16).toUpperCase(),
            ptr: so.base.add(offset)
        }));

        console.log("[+] 总共加载监控指针数量：" + pointerList.length);

        setInterval(() => {
            pointerList.forEach(item => {
                try {
                    const func = item.ptr.readPointer();
                    if (func.isNull()) return;
                    const mod = Process.findModuleByAddress(func);
                    if (!mod) return;

                    console.log("\n[成功定位 " + item.name + " 对应的加密函数]");
                    console.log("SO 名称：", mod.name);
                    console.log("函数绝对地址：", func);
                    console.log("函数相对偏移：", "0x" + func.sub(mod.base).toString(16));
                } catch (e) {}
            });
        }, 1000);

    } catch (e) {
        console.error("[-] 指针监控初始化失败：", e);
    }
}



// ==================== 2. 批量Hook函数 ====================
function hookMultipleFunctions() {
    try {
        const soModule = Process.findModuleByName(soName);
        if (!soModule) {
            console.error("[-] 未找到模块：" + soName);
            return;
        }

        const baseAddr = soModule.base;
        targetFuncAddrs.forEach(offset => {
            const funcPtr = baseAddr.add(offset);
            console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);

            Interceptor.attach(funcPtr, {
                onEnter: function(args) {
                    this.currentOffset = offset;
                    for (let i = 0; i < 20; i++) {
                        try {
                            if (args[i].isNull()) {
                                console.log(`[偏移 0x${this.currentOffset.toString(16)}] args:`, args);
                                continue;
                            }
                            const str = args[i].readCString();
                            if (str === null) continue;
                            console.log(`[偏移 0x${this.currentOffset.toString(16)}] Arg ${i}: "${str}"`);
                        } catch (e) {
                            continue;
                        }
                    }
                },
                onLeave: function(retVal) {
                    try {
                        if (!retVal.isNull()) {
                            const retStr = retVal.readCString();
                            console.log(`[偏移 0x${this.currentOffset.toString(16)}] 返回值:`, retStr);
                            if (retStr !== null && retStr.length === 40) {
                                console.log(`[偏移 0x${this.currentOffset.toString(16)}] [+] 返回值 (len=40): "${retStr}"`);
                            }
                        }
                    } catch (e) {}
                }
            });
        });
        console.log(`[*] 成功 Hook ${targetFuncAddrs.length} 个函数 from ${soName}`);
    } catch (e) {
        console.error("[-] Hook 函数失败：", e);
    }
}

// ==================== 3. 调用栈 + 加密核心 + 动态Hook虚函数 ====================
var hookedVFuncs = new Set();
function hookEncryptionCore() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.log(`[-] 未找到模块: ${soName}`);
        return;
    }
    const baseAddr = module.base;

    // 加密主控 0x27D288 → 总加密入口
    const func_1569C4 = baseAddr.add(0x2DB62C);
    Interceptor.attach(func_1569C4, {
        onEnter: function(args) {
            console.log("\n==================================================");
            console.log("[!] 进入加密主控 sub_27D288", func_1569C4);
            // 打印完整调用栈（定位上层调用）
            console.log('[*] 调用栈:\n' + Thread.backtrace(this.context, Backtracer.ACCURATE)
                .map(DebugSymbol.fromAddress).join('\n'));

            this.a1 = args[0];

            try {
                console.log(`[*] 入参明文: ${args[0].readCString()}`);
            } catch(e) {}
        },
        onLeave: function(retval) {
            if (retval.isNull()) return;
            try {
                const urlResult = retval.readCString();
                console.log(`[*] 返回值(URL明文): ${urlResult}`);
                console.log()
                // 动态定位虚函数（真正的Hash计算处）
                const vtable = this.a1.readPointer();
                const vfuncAddr = vtable.add(224).readPointer();
                console.log(`[+] 发现隐藏Hash虚函数: ${vfuncAddr.subtract(baseAddr)} -> ${vfuncAddr}`);

                hookDynamicFunc(vfuncAddr);
            } catch(e) {}
        }
    });

    console.log("[*] 加密核心Hook + 调用栈追踪 已启动");
}

// 动态Hook虚函数
function hookDynamicFunc(addr) {
    if (hookedVFuncs.has(addr.toString())) return;
    hookedVFuncs.add(addr.toString());

    Interceptor.attach(addr, {
        onEnter: function(args) {
            console.log(`\n[>>>] 进入虚函数计算: ${addr}`);
            console.log(hexdump(args[1], { length: 64 }));
        },
        onLeave: function(ret) {
            console.log(`[<<<] 虚函数计算结束，结果: ${ret}`);
        }
    });
}

// ==================== 统一启动（延时执行） ====================
setImmediate(function () {
    // setTimeout(startPointerWatcher, 3000);     // 指针监控
    setTimeout(hookMultipleFunctions, 3000);   // 批量Hook
    // setTimeout(hookEncryptionCore, 5000);      // 调用栈追踪
});

// frida -Uf  com.ss.android.ugc.aweme -l 通用代码.js
// frida -Un 抖音 -l 通用代码.js
// frida -Uf  com.ss.android.ugc.aweme -l 通用代码.js > 通用代码.txt







