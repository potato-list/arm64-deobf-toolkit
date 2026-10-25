const soName = "libsscronet.so";
const targetFuncAddrs = [
    0x3DF2C8,
    // 0x2719BC
];

function hookMultipleFunctions() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.error("[!] 找不到模块：" + soName);
        return;
    }
    const baseAddr = module.base;
    console.log("[*] 模块基址：" + baseAddr);

    targetFuncAddrs.forEach(offset => {
        const funcAddr = baseAddr.add(offset);

        Interceptor.attach(funcAddr, {
            onEnter: function (args) {
                console.log(`\n[+] 进入函数 偏移: 0x${offset.toString(16)}`);
                console.log("  参数1(a1)：" + args[0]);
            },
            onLeave: function (retval) {
                console.log(`[+] 原返回值: ${retval.toString()} | 0x${retval.toString(16)}`);

                // ✅ 正确修改 ARM64 返回值（必须用这个！）
                this.context.x0 = 0;

                console.log(`[✅] 已强制返回 0 | 偏移: 0x${offset.toString(16)}`);
            }
        });

        console.log(`[*] Hook 成功：偏移 0x${offset.toString(16)} -> ${funcAddr}`);
    });
}

// 立即 Hook，不要延迟
hookMultipleFunctions();



// frida -Uf com.ss.android.ugc.aweme -l 上传日志.js
