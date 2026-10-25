const soName = "libsscronet.so";

function hookWuaByTargetContent() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        setTimeout(hookWuaByTargetContent, 500);
        return;
    }

    const baseAddr = module.base;
    const targetAddr = baseAddr.add(0x486938);

    Interceptor.attach(targetAddr, {
        onEnter: function(args) {
            const sPtr = args[0]; // 获取第二个参数
            if (sPtr.isNull()) return;

            try {
                // 1. 读取字符串
                const sVal = sPtr.readCString();
                if (!sVal) return;

                // 2. 精确特征过滤：只匹配以 "X-Gorgon" 开头的字符串
                // 或者使用 sVal.indexOf("X-Gorgon") !== -1 来进行包含匹配
                if (sVal.indexOf("X-Gorgon") === 0) {

                    console.log(`\n[找到目标] 地址: ${sPtr}`);
                    console.log(`[+] 内容: ${sVal}`);

                    // 3. 打印精简版回溯 (IDA 偏移)
                    const bt = Thread.backtrace(this.context, Backtracer.ACCURATE);
                    let trace = "";
                    for (let i = 0; i < bt.length; i++) {
                        const addr = bt[i];
                        if (addr >= baseAddr && addr <= baseAddr.add(module.size)) {
                            trace += `0x${addr.sub(baseAddr).toString(16)} -> `;
                        }
                    }
                    if(trace) console.log(`[*] IDA 偏移路径: ${trace}END`);
                }
            } catch (e) {
                // 忽略非字符串内存读取错误
            }
        }
    });
    console.log("[系统] 监控已启动：正在精确寻找 X-Gorgon 标志位...");
}

hookWuaByTargetContent();

// frida -Uf com.larus.nova -l 扫描.js







































