const soName = "libkeyinfo.so";
const targetFuncAddrs = [
    // 0xE2EF4,
    0xE2EF4
];
// aee4c425dbb2288b80c71347cc37d04bf42144ace1dd05a5179b0369f36197bff2883178
// b7500b0d2588ff7e9fad6f39d94ecc314d2af40b
function hookMultipleFunctions() {
    const baseAddr = Process.findModuleByName(soName).base;
    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);
        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                // 安全起见，只检查前 20 个参数（ARM64 最多 8 个寄存器传参，其余在栈上，但一般不会用到几百个）
                for (let i = 0; i < 20; i++) {
                    try {
                        // 跳过空指针
                        if (args[i].isNull()) {
                            continue;
                        }

                        const str = args[i].readCString();
                        // 如果 readCString 返回 null（比如非字符串或不可读），跳过
                        if (str === null) {
                            // 可选：打印指针值
                            // console.log(`Arg ${i}: 0x${args[i].toString(16)}`);
                            continue;
                        }

                        // 只有是非空字符串才打印（避免 "null" 字样）
                        console.log(`Arg ${i}: "${str}"`);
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
                        if (retStr !== null && retStr.length === 40) {
                            console.log(`[+] 返回值 (len=40): "${retStr}"`);
                        }
                    }
                } catch (e) {
                }
            }
        });
    });
    console.log(`[*] 成功 Hook ${targetFuncAddrs.length} 个函数 from ${soName}`);
}

setTimeout(hookMultipleFunctions, 1000);


// frida -Uf com.achievo.vipshop -l so层还原.js




