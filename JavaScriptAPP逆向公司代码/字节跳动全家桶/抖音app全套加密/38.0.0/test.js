const LIB_NAME = "libsscronet.so";

// 直接 HOOK 输出日志的函数：sub_1F713C
// 函数原型：sub_1F713C(int a1, const char* log)
function hookFinal() {
    console.log("[*] 等待 SO 加载...");

    let timer = setInterval(() => {
        try {
            const m = Process.getModuleByName(LIB_NAME);
            clearInterval(timer);
            console.log("[+] SO 已加载: " + m.base);

            // 直接获取 sub_1F713C 地址（导出符号）
            const funcAddr = m.findExportByName("sub_1F713C");
            if (!funcAddr) {
                console.log("[-] 找不到 sub_1F713C");
                return;
            }

            console.log("[+ 找到目标函数: " + funcAddr);
            console.log("[+] HOOK 成功！等待触发...\n");

            Interceptor.attach(funcAddr, {
                onEnter: function (args) {
                    const logStr = args[1].readCString();

                    // 只抓你要的这一行
                    if (logStr && logStr.indexOf("Client cert found without private key") !== -1) {
                        console.log("[✅✅✅ 命中目标日志！]");
                        console.log("日志: " + logStr);

                        // ------------------------------
                        // 你要的：v12 转 __int64
                        // args[0] 就是伪代码中的 v12 !!!
                        // ------------------------------
                        const v12_int64 = args[0].toInt64();

                        console.log("\n[+] v12 (__int64) 十进制: " + v12_int64);
                        console.log("[+] v12 (__int64) 十六进制: 0x" + v12_int64.toString(16));
                    }
                }
            });

        } catch (e) {}
    }, 300);
}

setImmediate(hookFinal);