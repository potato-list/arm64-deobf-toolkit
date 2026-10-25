const soName = "libsgmainso-6.8.260403.so";

function hookWuaByStrictLength() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        setTimeout(hookWuaByStrictLength, 500);
        return;
    }
    const baseAddr = module.base;
    const targetAddr = baseAddr.add(0x1360CC);

    Interceptor.attach(targetAddr, {
        onEnter: function(args) {
            const sPtr = args[0];
            // const sPtr_1 = args[10];
            if (sPtr.isNull()) return;

            try {
                // 1. 获取字符串内容
                const sVal = sPtr.readCString();
                // console.log(sVal)
                if (!sVal) return;
                
                const sLen = sVal.length;

                // 2. 严格长度过滤：只要 290 到 297 之间的
                if (sLen >= 350 && sLen <= 400) {
                    
                    console.log("\n" + "=".repeat(60));
                    console.log(`[目标命中] 长度: ${sLen}`);
                    console.log(`[+] 字符串内容: ${sVal}`);
                    
                    // 3. 打印调用栈偏移（计算相对 SO 的偏移，方便 IDA 对照）
                    const bt = Thread.backtrace(this.context, Backtracer.ACCURATE);
                    console.log("[*] 调用来源回溯:");
                    for (let i = 0; i < bt.length; i++) {
                        const addr = bt[i];
                        if (addr >= baseAddr && addr <= baseAddr.add(module.size)) {
                            console.log(`    Rank ${i}: 0x${addr.sub(baseAddr).toString(16)}`);
                        }
                    }
                    console.log("=".repeat(60));
                }
            } catch (e) {
                // 忽略非字符串指针或读取错误
            }
        }
    });
    console.log("[系统] 长度过滤器已激活：仅监控 290-297 字节数据...");
}

hookWuaByStrictLength();

// frida -Uf com.taobao.taobao -l 扫描.js
// frida -Un 淘宝 -l 扫描.js
// frida -Uf com.taobao.taobao -l 测试代码.js > tb.txt