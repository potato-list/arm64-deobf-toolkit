// 1. 淘宝 APP 真实 SO 库名
const moduleName = "libsgmainso-6.7.260202.so";

// 2. 函数偏移量
const sub_15020C_offset = 0x15AD38;

// 3. 安全获取模块基地址（防报错）
function getModuleBase(name) {
    const module = Process.findModuleByName(name);
    if (!module) {
        console.log(`[-] 未找到库: ${name}，当前加载的 SO 库列表：`);
        Process.enumerateModules().forEach(m => {
            if (m.name.includes("sgmain") || m.name.includes("taobao") || m.name.includes("tb")) {
                console.log(`[*] ${m.name} - 基地址: ${m.base}`);
            }
        });
        return null;
    }
    console.log(`[+] 成功找到库: ${name}，基地址: ${module.base}`);
    return module.base;
}

// 4. 获取目标地址
const baseAddr = getModuleBase(moduleName);
if (!baseAddr) {
    console.log("[-] 退出：未找到目标 SO 库");
} else {
    const targetAddr = baseAddr.add(sub_15020C_offset);
    console.log(`[+] 目标 Hook 地址: ${targetAddr}`);

    // ==============================================
    // 三合一 HOOK：结构体 + 加密结果 + 核心偏移栈
    // ==============================================
    Interceptor.attach(targetAddr, {
        onEnter: function (args) {
            const ptr = args[12];
            
            // ========== 安全判断：空指针直接跳过 ==========
            if (ptr.isNull()) {
                return;
            }

            // ========== 第一段：安全读取结构体 ==========
            let dataBufferPtr = ptr.add(0).readPointer();
            let currentLen = 0;
            let capacity = 0;

            try {
                currentLen = ptr.add(8).readU32();
                capacity = ptr.add(12).readU32();
            } catch (e) {}

            // ========== 安全读取字符串 ==========
            let inputStr = "";
            try {
                if (!args[1].isNull()) {
                    inputStr = args[1].readCString();
                }
            } catch (e) {}

            // ========== 只在关键时候打印，避免高频刷屏 ==========
            const isKeyLog = inputStr.includes("SGTMAGIC") || inputStr.includes("009&2d");
            if (!isKeyLog) {
                return; // 非关键日志直接return，极大降低崩溃概率
            }

            // ========== 下面只打印关键日志 ==========
            console.log("\n" + "=".repeat(40));
            console.log(`[+] 命中 sub_15020C`);
            console.log(`[+] 结构体地址: ${ptr}`);
            console.log(`[+] 数据缓冲区: ${dataBufferPtr}`);
            console.log(`[+] 当前长度: ${currentLen} / 总容量: ${capacity}`);

            if (inputStr) {
                console.log(`[+] 追加内容: "${inputStr.substring(0, 80)}${inputStr.length > 80 ? '...' : ''}"`);
            }

            // ========== 安全打印 Hex ==========
            try {
                if (!dataBufferPtr.isNull() && currentLen > 0 && currentLen < 4096) {
                    console.log("[+] 缓冲区明文 (Hex):");
                    console.log(hexdump(dataBufferPtr, {
                        length: Math.min(currentLen, 64),
                        header: true,
                        ANSI: true
                    }));
                }
            } catch (e) {}

            // ========== 第二段：捕获加密结果 ==========
            if (inputStr.includes("009&2d") || inputStr.includes("SGTMAGIC")) {
                console.log("\n" + "=".repeat(50));
                console.log("[!] 捕获到【加密结果写入】关键数据！");
                console.log("[!] 加密串: " + inputStr.substring(0, 100) + "...");
            }

            // ========== 第三段：抓 SGTMAGIC + 偏移 ==========
            if (inputStr.includes("SGTMAGIC")) {
                console.log("\n" + "=".repeat(60));
                console.log("[!] 发现核心密文写入！");
                
                const backtrace = Thread.backtrace(this.context, Backtracer.FUZZY);
                for (let i = 0; i < backtrace.length; i++) {
                    const addr = backtrace[i];
                    const module = Process.findModuleByAddress(addr);
                    if (module && module.name.includes("sgmain")) {
                        const offset = addr.sub(module.base);
                        console.log(`[核心偏移] 层级 ${i}: ${module.name} + 0x${offset.toString(16)}`);
                    }
                }
                console.log("=".repeat(60));
            }
        }
    });

    console.log("[+] Hook 初始化完成，等待触发...");
}
// frida -Uf com.taobao.taobao -l 传入参数.js






