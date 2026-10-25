/**
 * 目标：监控 libsgmain 内部函数调用并回溯来源
 */

// const soName = "libmetasec_ml.so";
// const targetFuncAddrs = [0x27E874];
const soName = "libsscronet.so";
const targetFuncAddrs = [0x341FF4];


// 能得到完整算法和URL参数
// 0x3D1AFC
function hookWithBacktrace() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.error(`[!] 无法找到模块: ${soName}`);
        return;
    }
    const baseAddr = module.base;
    console.log(`[*] 模块基址: ${baseAddr}`);

    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        const offsetHex = "0x" + offset.toString(16).toUpperCase();

        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                this.currentOffset = offsetHex;
                console.log(`\n--- [Hit] Function ${this.currentOffset} ---`);

                // 1. 打印调用栈 (核心功能)
                const backtrace = Thread.backtrace(this.context, Backtracer.ACCURATE)
                    .map(addr => {
                        const symbol = DebugSymbol.fromAddress(addr);
                        // 计算相对于 SO 基址的偏移
                        if (addr.compare(baseAddr) >= 0 && addr.compare(baseAddr.add(module.size)) < 0) {
                            return `\t${soName} + 0x${addr.sub(baseAddr).toString(16).toUpperCase()}`;
                        }
                        return `\t${symbol.toString()}`;
                    }).join("\n");

                console.log(`[*] 调用栈回溯:\n${backtrace}`);

                // 2. 打印参数中的 CString (原有逻辑)
                for (let i = 0; i < 20; i++) {
                    try {
                        if (args[i].isNull()) continue;
                        const str = args[i].readCString();
                        if (str && str.length > 2) {
                            console.log(`[${this.currentOffset}] Arg ${i}: "${str}"`);
                        }
                    } catch (e) {
                        // 忽略非字符串参数
                    }
                }
            },
            onLeave: function(retVal) {
                try {
                    if (!retVal.isNull()) {
                        const retStr = retVal.readCString();
                        if (retStr) {
                            console.log(`[${this.currentOffset}] 返回值: "${retStr}"`);
                        }
                    }
                } catch (e) {}
            }
        });
    });

    console.log(`[*] Hook 已就绪，等待触发...`);
}

// 延迟执行确保模块已加载
setTimeout(hookWithBacktrace, 4000);





