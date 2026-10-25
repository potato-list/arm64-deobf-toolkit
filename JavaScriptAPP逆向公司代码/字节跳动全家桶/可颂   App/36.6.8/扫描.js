const soName = "libsscronet.so";

function hookWuaByTargetContent() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        setTimeout(hookWuaByTargetContent, 500);
        return;
    }

    const baseAddr = module.base;
    const targetAddr = baseAddr.add(0x1E96A0);

    Interceptor.attach(targetAddr, {
        onEnter: function(args) {
            // -------------- 修复点 1：遍历所有参数，不要写死 15 ----------------
            for (let i = 0; i < 20; i++) {
                try {
                    const ptr = args[i];
                    if (ptr.isNull()) continue;

                    // -------------- 修复点 2：统一读取字符串方式 ----------------
                    let str;
                    if (ptr.readByteArray(1024)) {
                        str = ptr.readCString();
                    }
                    if (!str) continue;

                    // -------------- 修复点 3：包含匹配，不是开头匹配 ----------------
                    if (str.includes("X-Gorgon") || str.includes("X-Argus")) {
                        console.log(`\n[✅ 找到目标] 参数索引: ${i}`);
                        console.log(`[地址] ${ptr}`);
                        console.log(`[内容]\n${str}`);

                        // 回溯
                        const bt = Thread.backtrace(this.context, Backtracer.ACCURATE);
                        let trace = "";
                        for (let addr of bt) {
                            if (addr >= baseAddr && addr <= baseAddr.add(module.size)) {
                                trace += `0x${addr.sub(baseAddr).toString(16)} -> `;
                            }
                        }
                        if (trace) console.log(`[回溯] ${trace}END`);
                    }
                } catch (e) {}
            }
        }
    });
    console.log("[✅ 监控已启动]");
}

hookWuaByTargetContent();
// frida -Un 小荷健康 -l 扫描.js