const soName = "libsecurebase.so";
const targetFuncAddrs = [
0xE51C
];


function hookMultipleFunctions() {
    const baseAddr = Process.findModuleByName(soName).base;
    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);
        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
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

setTimeout(hookMultipleFunctions, 2000);


// frida -Uf com.xingin.xhs -l test.js









