const soName = "libmetasec_ml.so";
const targetFuncAddrs = [
    0x2A6E38,
    // 0x2719BC
];
// 等待模块加载（解决找不到so的问题）
function waitForModule(moduleName) {
    return new Promise((resolve) => {
        const checkModule = () => {
            const module = Process.findModuleByName(moduleName);
            if (module) {
                resolve(module);
            } else {
                setTimeout(checkModule, 500); // 每500ms检查一次
            }
        };
        checkModule();
    });
}

async function hookMultipleFunctions() {
    try {
        // 等待库加载完成
        console.log(`[*] 等待库 ${soName} 加载中...`);
        const module = await waitForModule(soName);
        const baseAddr = module.base;
        console.log(`[+] 找到库 ${soName}，基址: ${baseAddr}`);

        targetFuncAddrs.forEach(offset => {
            const funcPtr = baseAddr.add(offset);
            console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);

            Interceptor.attach(funcPtr, {
                onEnter: function(args) {
                    this.currentOffset = offset;
                    for (let i = 0; i < 20; i++) {
                        try {
                            if (args[i].isNull()) {
                                continue;
                            }
                            const str = args[i].readCString();
                            if (str === null) {
                                continue;
                            }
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

        console.log(`[+] 成功 Hook ${targetFuncAddrs.length} 个函数 from ${soName}`);

    } catch (e) {
        console.error(`[-] Hook 失败:`, e);
    }
}

// 启动
setTimeout(hookMultipleFunctions, 1000);


// frida -Uf com.ss.android.ugc.aweme -l 不能动核心代码.js
// frida -Un 抖音 -l 不能动核心代码.js







