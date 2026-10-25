const soName = "libsscronet.so";
const targetFuncAddrs = [
    0x341FF4
];

// 定义需要过滤的关键字
const targetHeaders = ["X-Medusa", "X-Argus", "X-Helios", "X-Ladon", "X-Khronos", "X-Gorgon"];

function hookMultipleFunctions() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.log(`[-] 未找到模块: ${soName}`);
        return;
    }
    const baseAddr = module.base;

    targetFuncAddrs.forEach(offset => {
        try {
            const funcPtr = baseAddr.add(offset);
            Interceptor.attach(funcPtr, {
                onEnter: function (args) {
                    // 遍历前 20 个参数（通常前 4-8 个最有意义）
                    for (let i = 0; i < 20; i++) {
                        try {
                            if (args[i].isNull()) continue;

                            const str = args[i].readCString();
                            if (!str) continue;

                            // 检查字符串是否包含目标 Header
                            const foundHeader = targetHeaders.find(h => str.indexOf(h) !== -1);

                            if (foundHeader) {
                                console.log(`\n[!] 命中目标 - 偏移: 0x${offset.toString(16)} | 参数索引: ${i}`);
                                console.log(`[内容]: ${str}`);
                                console.log(`--------------------------------------------------`);
                            }
                        } catch (e) {
                            // 忽略非字符串指针导致的读取异常
                        }
                    }
                },
                onLeave: function (retVal) {
                    // 如果需要监控返回值中是否包含这些 Header，逻辑类似
                    try {
                        if (retVal.isNull()) return;
                        const retStr = retVal.readCString();
                        if (!retStr) return;

                        const foundHeader = targetHeaders.find(h => retStr.indexOf(h) !== -1);
                        if (foundHeader) {
                            console.log(`[+] 返回值命中: ${foundHeader} -> ${retStr}`);
                        }
                    } catch (e) {}
                }
            });
        } catch (e) {
            console.log(`[-] Hook 失败 (0x${offset.toString(16)}): ${e.message}`);
        }
    });
    console.log(`[*] 监听已启动，等待目标 Header 出现...`);
}

setTimeout(hookMultipleFunctions, 5000);