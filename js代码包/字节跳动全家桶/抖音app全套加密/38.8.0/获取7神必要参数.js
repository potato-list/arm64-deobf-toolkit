const soName = "libmetasec_ml.so";
const targetFuncAddrs = [
// 获取webstk算法
// 0x27D8E4,
// 0x2C6858,
// 0x357b48,
// 0x367B0C,
0x2c7148
];
function hookMultipleFunctions() {
    const baseAddr = Process.findModuleByName(soName).base;
    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);
        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                // 保存当前函数的偏移量到 this 上下文
                this.currentOffset = offset;
                // 安全起见，只检查前 20 个参数（ARM64 最多 8 个寄存器传参，其余在栈上，但一般不会用到几百个）
                for (let i = 0; i < 20; i++) {
                    try {
                        // 跳过空指针
                        if (args[i].isNull()) {
                            console.log(`[偏移 0x${this.currentOffset.toString(16)}] args:`, args)
                            continue;
                        }
                        const str = args[i].readCString();
                        // 如果 readCString 返回 null（比如非字符串或不可读），跳过
                        if (str === null) {
                            // 可选：打印指针值
                            // console.log(`[偏移 0x${this.currentOffset.toString(16)}] Arg ${i}: 0x${args[i].toString(16)}`);
                            continue;
                        }
                        // 只有是非空字符串才打印（避免 "null" 字样）
                        console.log(`[偏移 0x${this.currentOffset.toString(16)}] Arg ${i}: "${str}"`);
                    } catch (e) {
                        // 忽略所有异常，不打印无效参数
                        continue;
                    }
                }
            },
            onLeave: function(retVal) {
                try {
                    if (!retVal.isNull()) {
                        const retStr = retVal.readCString();
                        console.log(`[偏移 0x${this.currentOffset.toString(16)}] 返回值:`, retStr)
                        if (retStr !== null && retStr.length === 40) {
                            console.log(`[偏移 0x${this.currentOffset.toString(16)}] [+] 返回值 (len=40): "${retStr}"`);
                        }
                    }
                } catch (e) {
                }
            }
        });
    });
    console.log(`[*] 成功 Hook ${targetFuncAddrs.length} 个函数 from ${soName}`);
}

setTimeout(hookMultipleFunctions, 5000);

// frida -Uf com.ss.android.ugc.aweme -l 获取7神必要参数.js
// frida -Un 抖音 -l 获取7神必要参数.js
// > dy.txt
// frida -Un 抖音 -l 不能动核心代码.js
























