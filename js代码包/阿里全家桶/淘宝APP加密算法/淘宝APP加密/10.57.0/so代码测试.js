const soName = "libsgmainso-6.7.260102.so";

// 目标偏移地址
const targetFuncAddrs = [
    // 0x1569C4, // 核心分发/加密出口
    // 0xD3BEC,  // 拼接组装关键点
    // 0xD3BE8,  // 拼接组装关键点
    0xD3E74,
    // 0x148510  // 编码/压缩跳板
];
function hookMultipleFunctions() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.log(`[!] 无法找到模块: ${soName}`);
        return;
    }
    const baseAddr = module.base;

    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        console.log(`[*] 正在监听: 0x${offset.toString(16)} (绝对地址: ${funcPtr})`);

        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                this.offsetHex = "0x" + offset.toString(16);
                console.log(`\n\x1b[35m========== [Enter ${this.offsetHex}] ==========\x1b[0m`);

                // 检查前 16 个寄存器参数
                for (let i = 0; i < 16; i++) {
                    const argPtr = args[i];
                    if (argPtr.isNull()) continue;

                    try {
                        // 读取原始字符串
                        let rawStr = argPtr.readCString();
                        if (!rawStr || rawStr.length < 1) continue;

                        // 自动解码逻辑
                        let displayStr = rawStr;
                        let isEncoded = false;
                        if (rawStr.includes("%")) {
                            try {
                                displayStr = decodeURIComponent(rawStr);
                                isEncoded = true;
                            } catch (e) {
                            }
                        }

                        if (isEncoded) {
                            console.log(`[\x1b[32mArg ${i}\x1b[0m] \x1b[33m[已解码]\x1b[0m: ${displayStr}`);
                            console.log(`[\x1b[32mArg ${i}\x1b[0m] [原始码]: ${rawStr}`);
                        } else {
                            console.log(`[\x1b[32mArg ${i}\x1b[0m]: ${rawStr}`);
                        }

                        // 如果字符串非常长，可能是核心的 Environment Buffer 或 URL 拼接包
                        // 如果 readCString 读出来的长度远小于其在内存中的样子，则进行 Hexdump
                        if (rawStr.length > 100) {
                             console.log(`--- 大数据块预览 (Arg ${i}) ---`);
                             console.log(hexdump(argPtr, { length: 128, header: true, ansi: true }));
                        }

                    } catch (e) {
                        // 如果不是合法的字符串指针，不做处理
                    }
                }
            },
            onLeave: function(retVal) {
                if (retVal.isNull()) return;
                try {
                    let retStr = retVal.readCString();
                    if (retStr) {
                        // 返回值同样尝试解码
                        let decodedRet = retStr;
                        if (retStr.includes("%")) {
                            try { decodedRet = decodeURIComponent(retStr); } catch(e){}
                        }
                        console.log(`[\x1b[36m${this.offsetHex} 返回\x1b[0m]: ${decodedRet}`);
                    }
                } catch (e) {}
            }
        });
    });
    console.log(`[*] 成功 Hook ${targetFuncAddrs.length} 个核心位置。`);
}

// 延迟启动，确保 SO 已加载
setImmediate(() => {
    // 轮询检查模块是否加载
    let checkTimer = setInterval(() => {
        if (Process.findModuleByName(soName)) {
            clearInterval(checkTimer);
            hookMultipleFunctions();
        }
    }, 500);
});
// frida -Uf com.taobao.taobao -l so代码测试.js



































