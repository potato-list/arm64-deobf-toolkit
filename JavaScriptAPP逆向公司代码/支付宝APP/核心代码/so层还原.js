const soName = "libdatabase_sqlcrypto.so";
const targetFuncAddrs = [
    0xCC370
];

function hookMultipleFunctions() {
    const moduleInfo = Process.findModuleByName(soName);
    if (!moduleInfo) return;
    const baseAddr = moduleInfo.base;

    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);

        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                // 你的需求是看返回值，为了减少噪音，onEnter 此时什么都不打印
            },
            onLeave: function(retVal) {
                try {
                    if (retVal.isNull()) return;

                    const retStr = retVal.readCString();
                    console.log(retStr)
                    // 1. 核心过滤：只有包含 "md5" 和 "cloudId" 的字符串才处理
                    // 这样可以屏蔽掉 "CaptainY", "Service descriptions" 等无用日志
                    if (retStr && retStr.includes('"md5"') && retStr.includes('"cloudId"')) {
                        
                        // console.log(`\n[+] [偏移 0x${offset.toString(16)}] 捕获到目标 JSON 数据`);

                        // 2. 使用正则提取所有的 md5 值
                        // 匹配规则：找 "md5":" 后面跟着的32位十六进制字符串
                        const regex = /"md5"\s*:\s*"([a-fA-F0-9]{32})"/g;
                        let match;
                        let count = 0;

                        while ((match = regex.exec(retStr)) !== null) {
                            count++;
                            // match[1] 就是冒号后面的那个哈希值
                            console.log(`MD5: ${match[1]}`);
                        }

                        // 如果你想看完整的原始 JSON，把下面这行注释解开：
                        // console.log("    └─ 完整数据:", retStr);
                        console.log(""); // 空行分隔
                    }

                } catch (e) {
                    // 忽略读取异常
                }
            }
        });
    });
    console.log(`[*] 成功 Hook ${targetFuncAddrs.length} 个函数 from ${soName}`);
}

setTimeout(hookMultipleFunctions, 1000);

