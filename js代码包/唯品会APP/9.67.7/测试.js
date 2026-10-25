const config = {
    soName: "libsscronet.so",    
    // 函数偏移量
    targetFuncAddrs: [0xE51F8],
    // ARM寄存器设置
    maxArgs: 6,
    // 是否打印调用栈
    printBacktrace: false,
    // 是否打印内存
    printHexdump: false
};
function hookMultipleFunctions() {
    const module = Process.findModuleByName(config.soName);
    if (!module) {
        console.log(`${config.soName} so文件还未加载`);
        setTimeout(hookMultipleFunctions, 1000);
        return;
    }
    console.log(`[*] 发现模块: ${module.name} | Base: ${module.base}`);
    config.targetFuncAddrs.forEach(offset => {
        const funcPtr = module.base.add(offset);
        console.log(`[*] Hooking: 0x${offset.toString(16)} -> ${funcPtr}`);

        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                this.offset = offset.toString(16);
                this.logs = [];

                this.logs.push(`\n[========================================]`);
                this.logs.push(`[*] 进入函数 Offset: 0x${this.offset} | Thread: ${Process.getCurrentThreadId()}`);

                // 1. 打印调用栈 (知道是谁调用的)
                if (config.printBacktrace) {
                    this.logs.push(`\t[Call Stack]:\n\t` +
                        Thread.backtrace(this.context, Backtracer.ACCURATE)
                        .map(DebugSymbol.fromAddress).join('\n\t'));
                }
                for (let i = 0; i < config.maxArgs; i++) {
                    let argValue = args[i];
                    
                    // 打印寄存器原始值
                    let msg = `\tArg[${i}]: ${argValue}`;

                    // 尝试智能解析指针
                    try {
                        // 过滤掉小整数和空指针，避免非法内存访问
                        if (!argValue.isNull() && argValue.compare(0x1000) > 0) {
                            
                            // 尝试读取字符串
                            let str = null;
                            try {
                                // 限制读取长度，防止读到垃圾内存崩溃
                                str = argValue.readCString(64); 
                            } catch (e) {}

                            if (str && /^[ -~]+$/.test(str)) {
                                msg += ` => String: "${str}"`;
                            } 
                            // 尝试 Hexdump (如果是结构体或二进制buffer)
                            if (config.printHexdump) {
                                try {
                                    // 仅读取 64 字节预览
                                    let dump = hexdump(argValue, { length: 64, header: false, ansi: false });
                                    msg += `\n\t[Hexdump]:\n${dump}`;
                                } catch(e) {}
                            }
                        }
                    } catch (e) {}
                    this.logs.push(msg);
                }
                console.log(this.logs.join('\n'));
            },

            onLeave: function(retVal) {
                if (!retVal.isNull() && retVal.compare(0x100) > 0) {
                    try {
                        const retStr = retVal.readCString();
                        console.log(retStr)
                        // 你的逻辑：长度为40 (通常是 SHA1 或 类似 Hash)
                        if (retStr && retStr.length === 40) {
                            console.log(`[+] [Offset: 0x${this.offset}] 返回值 (len=40): "${retStr}"`);
                            return; 
                        }
                    } catch (e) {}
                }
                // 如果不是特定字符串，简单打印返回值
                console.log(`[<] [Offset: 0x${this.offset}] 离开函数，Ret: ${retVal}`);
            }
        });
    });
}
setImmediate(hookMultipleFunctions);

// frida -Uf com.achievo.vipshop -l 测试.js






