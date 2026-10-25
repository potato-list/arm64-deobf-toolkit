// ==================== 配置区 ====================
// 【核心说明】所有偏移量 + SO 对应功能注释
// SO 说明：
//    libmetasec_ml.so  →  红果/小荷健康 核心加密算法 SO（metasec 加密层）
//    libsscronet.so    →  网络底层 SO（存放函数指针表，用于定位真实加密函数）

const soName = "libmetasec_ml.so";       // 主加密SO：metasec 加密核心库
const watchSoName = "libsscronet.so";    // 指针监控SO：网络层 + 函数指针表

// 批量Hook偏移
// 0x27d288  →  加密主控函数 / 签名计算入口（URL加密、参数签名总入口）
const targetFuncAddrs = [
    // ml.so里面获取7神·
    0x2c7148
    // 0x32a760
];

// 指针监控偏移
// 0x5F5458  →  加密函数指针存储地址（用于动态定位被隐藏的加密函数）
const watchOffsets = [
0x27FBF0,
0x27FC00,
0x27FC10,
0x27FC14,
0x27FC18,
0x27FC1C,
0x27FC20,
0x27FC28,
0x27FC30,
0x27FC34,
0x27FC38,
0x27FC3C,
0x27FC40,
0x27FC44,
0x27FC48,
0x27FC4C,
0x27FC50,
0x27FC54,
0x27FC58,
0x27FC60,
0x27FC68,
0x27FC78,
0x27FC79,
0x27FC7C,
0x27FC80,
0x27FC88,
0x27FC90,
0x27FCAC,
0x27FCC8,
0x27FCCC,
0x27FCD0,
0x27FCD4,
0x27FCD8,
0x27FCDC,
0x27FCE0,
0x27FCE4,
0x27FD28,
0x27FD2C,
0x27FD30,
0x27FD34,
0x27FD38,
0x27FD3C,
0x27FD40,
0x27FD44,
0x27FD48,
0x27FD4C,
0x27FD50,
0x27FD54,
0x27FD58,
0x27FD5C,
0x27FD60,
0x27FD64,
0x27FD68,
0x27FD6C,
0x27FD70,
0x27FD74,
0x27FD78,
0x27FD7C,
0x27FD80,
0x27FD84,
0x27FD88,
0x27FD8C,
0x27FD90,
0x27FD94,
0x27FD98,
0x27FD9C,
0x27FDA0,
0x27FDA4,
0x27FDA8,
0x27FDAC,
0x27FDB0,
0x27FDB4,
0x27FDB8,
0x27FDBC,
0x27FDC0,
0x27FDC4,
0x27FDC8,
0x27FDCC,
0x27FDD0,
0x27FDD4,
0x27FDD8,
0x27FDDC,
0x27FDE0,
0x27FDE4,
0x27FDE8,
0x27FDEC,
0x27FDF0,
0x27FDF4,
0x27FDF8,
0x27FDFC,
0x27FE00,
0x27FE04,
0x27FE08,
0x27FE0C,
0x27FE10,
0x27FE14,
0x27FE18,
0x27FE1C,
0x27FE20,
0x27FE24,
0x27FE28,
0x27FE2C,
0x27FE30,
0x27FE34,
0x27FE38,
0x27FE3C,
0x27FE40,
0x27FE44,
0x27FE48,
0x27FE4C,
0x27FE50,
0x27FE58,
0x27FE5C,
0x27FE60,
0x27FE70,
0x27FE74,
0x27FE78,
0x27FE7C,
0x27FE80,
0x27FE84,
0x27FE88,
0x27FE8C,
0x27FE90,
0x27FE94,
0x27FE98,
0x27FE9C,
0x27FEA0,
0x27FEA4,
0x27FEA8,
0x27FEAC,
0x27FEB0,
0x27FEB4,
0x27FEB8,
0x27FEBC,
0x27FEC0,
0x27FEC4,
0x27FEC8,
0x27FECC,
0x27FED0,
0x27FED4,
0x27FED8,
0x27FEDC,
0x27FEE0,
0x27FEE4,
0x27FEE8,
0x27FEEC,
0x27FEF0,
0x27FEF4,
0x27FEF8,
0x27FEFC,
0x27FF00,
0x27FF04,
0x27FF08,
0x27FF0C,
0x27FF10,
0x27FF14,
0x27FF18,
0x27FF1C,
0x27FF20,
0x27FF24,
0x27FF28,
0x27FF2C,
0x27FF30,
0x27FF34,
0x27FF38,
0x27FF3C,
0x27FF40,
0x27FF44,
0x27FF48,
0x27FF4C,
0x27FF50,
0x27FF54,
0x27FF58,
0x27FF5C,
0x27FF60,
0x27FF64,
0x27FF68,
0x27FF6C,
0x27FF70,
0x27FF74,
0x27FF78,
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
    const func_1569C4 = baseAddr.add(0x27d288);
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
    setTimeout(startPointerWatcher, 3000);     // 指针监控
    // setTimeout(hookMultipleFunctions, 4000);   // 批量Hook
    // setTimeout(hookEncryptionCore, 5000);      // 调用栈追踪
});

// frida -Uf com.ss.android.ugc.aweme -l 通用代码.js
// frida -Un 抖音 -l 通用代码.js
// 抖音              com.ss.android.ugc.aweme






