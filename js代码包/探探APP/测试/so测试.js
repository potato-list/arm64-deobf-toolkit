const soName = "libBaiduMapSDK_base_v7_6_2.so";
const targetFuncAddrs = [
// 0x6CA0,
0x44BF8,
];
function hookMultipleFunctions() {
    const module = Process.findModuleByName(soName);
    const baseAddr = module.base;

    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                this.currentOffset = offset;
                console.log(`\n[>>>] 进入函数: 0x${offset.toString(16)} --------------------`);
                
                // 1. 打印调用栈 (可选)
                console.log(Thread.backtrace(this.context, Backtrace.ACCURATE).map(DebugSymbol.fromAddress).join('\n'));

                // 2. 遍历参数 (通常前 4-8 个参数较有意义)
                for (let i = 0; i < 6; i++) {
                    const arg = args[i];
                    if (arg.isNull()) continue;

                    try {
                        // 尝试读取 C 字符串
                        const str = arg.readCString();
                        if (str && str.length > 1 && /[\x20-\x7E]/.test(str)) {
                            console.log(`[参数 ${i}] 字符串: "${str}"`);
                        } else {
                            // 如果不是纯文本字符串，显示内存 Hex
                            console.log(`[参数 ${i}] 原始内存:`);
                            console.log(hexdump(arg, { offset: 0, length: 32, header: false, ansi: true }));
                        }
                    } catch (e) {
                        console.log(`[参数 ${i}] 指针: ${arg}`);
                    }
                }
            },
            onLeave: function(retVal) {
                if (!retVal.isNull()) {
                    console.log(`[<<<] 0x${this.currentOffset.toString(16)} 返回值: ${retVal}`);
                    // 如果返回值看起来像指针，尝试 dump
                    try {
                        console.log(hexdump(retVal, { length: 16, header: false }));
                    } catch(e){}
                }
            }
        });
    });
}

setTimeout(hookMultipleFunctions, 3000);
// frida -Uf com.p1.mobile.putong  -l so测试.js




