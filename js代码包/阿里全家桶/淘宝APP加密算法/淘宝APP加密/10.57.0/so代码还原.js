const soName = "libsgmainso-6.7.260102.so";
const targetFuncAddrs = [
// 0xD3C08,
0xD3E74
];

function hookSelectedArgs() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.error(`未找到模块: ${soName}`);
        return;
    }
    const baseAddr = module.base;

    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                let logOutput = `\n[>>>] Hook Address: 0x${offset.toString(16)}`;
                let found = false;

                // 仅查看参数 12, 13, 14, 15
                [12, 13, 14, 15].forEach(i => {
                    const arg = args[i];
                    if (arg.isNull()) return;

                    try {
                        const str = arg.readCString();
                        // 简单的有效性过滤
                        if (str && str.length > 5) {
                            logOutput += `\n[参数 ${i}] ${str}`;
                            found = true;
                        }
                    } catch (e) {
                        // 忽略非字符串内存
                    }
                });

                if (found) {
                    console.log(logOutput);
                }
            },
            onLeave: function(retVal) {
                // 如果不需要返回值，保持为空即可
            }
        });
    });
    console.log("Hook 已就绪，等待触发...");
}

setTimeout(hookSelectedArgs, 6000);

// frida -Uf com.taobao.taobao  -l so代码还原.js


