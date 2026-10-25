const soName = "libcore.so";

function solveAlgorithmAndFormat() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.error(`[-] 未找到 ${soName}`);
        return;
    }
    const baseAddr = module.base;
    console.log(`[+] 模块基址: ${baseAddr}`);

    // 1. 强制绕过环境检查 (Bypass sub_1778)
    const bypassAddr = baseAddr.add(0x1778);
    Interceptor.attach(bypassAddr, {
        onLeave: function(retval) {
            if (retval.toInt32() !== 0) {
                retval.replace(0);
            }
        }
    });

    // 辅助函数：将二进制内存转换为标准 Hex 字符串 (类似 Java 的 Integer.toHexString)
    function uint8ArrayToHex(ptr, len) {
        const buffer = ptr.readByteArray(len);
        const uint8Array = new Uint8Array(buffer);
        return Array.prototype.map.call(uint8Array, function(bit) {
            return ('00' + bit.toString(16)).slice(-2);
        }).join('');
    }

    // 2. 捕获并格式化最终结果
    const finalAddr = baseAddr.add(0x2840);
    Interceptor.attach(finalAddr, {
        onLeave: function(retVal) {
            if (!retVal.isNull()) {
                console.log("\n" + "=".repeat(60));
                // console.log("[*] 正在还原 Java 层看到的最终 String...");

                // --- 核心逻辑 ---
                // A. 前 16 字节是计算出的哈希值 (二进制)，将其转为 32 位 Hex 字符串
                const hashPartHex = uint8ArrayToHex(retVal, 16);

                // B. 从第 17 字节开始（偏移 16），是明文后缀字符串
                // 我们直接读取后续内容，直到遇到字符串结束符
                const suffixPart = retVal.add(16).readCString();

                // C. 模拟 Java 层拼接
                const finalJavaString = hashPartHex + suffixPart;

                console.log(`[+] 哈希部分 (Hex): ${hashPartHex}`);
                console.log(`[+] 拼接后缀部分: ${suffixPart}`);
                console.log(`\n[>>>] 最终 Java 层输出结果: \n${finalJavaString}`);
                console.log("=".repeat(60));
            }
        }
    });

    console.log(`[*] 还原脚本已就绪，等待加密触发...`);
}

// 6秒延迟，确保SO加载
setTimeout(solveAlgorithmAndFormat, 6000);

// frida -Uf com.smile.gifmaker -l so层代码还原.js
