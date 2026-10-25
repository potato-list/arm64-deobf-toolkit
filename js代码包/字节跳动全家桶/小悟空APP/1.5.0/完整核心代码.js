const soName = "libmetasec_ml.so";
const targetFuncAddrs = [
    0x6F570,
];

// ====================== 在这里填入你自己的URL ======================
const YOUR_CUSTOM_URL = "https://api.wukong.com/wukong/aigc/tools/feed?scene=4&count=0&device_platform=android&os=android&ssmix=a&_rticket=1777542183242&cdid=62b6b45e-7e4f-458a-8240-01883e4c2b6c&channel=xiaomi_298454_64_new&aid=298454&app_name=wukong_search&version_code=111500&version_name=1.5.0&manifest_version_code=111500&update_version_code=1115005&resolution=1080*2267&dpi=480&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&ac=wifi&iid=485362154103065&device_id=2825063062062503";
// =================================================================

function hookMultipleFunctions() {
    const baseAddr = Process.findModuleByName(soName).base;

    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);

        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                this.currentOffset = offset;

                // ====================== 安全替换URL（不破坏算法） ======================
                try {
                    const originalPtr = args[0];
                    if (!originalPtr.isNull()) {
                        console.log(`[+] 原URL: ${originalPtr.readCString()}`);
                        // 直接覆盖原内存，寄存器/栈完全不变，算法100%正常
                        originalPtr.writeUtf8String(YOUR_CUSTOM_URL);
                        console.log(`[+] 已替换为: ${originalPtr.readCString()}`);
                    }
                } catch (e) {}
                // ====================================================================

                // ====================== 原样打印所有参数（和你原来完全一样） ======================
                for (let i = 0; i < 20; i++) {
                    try {
                        if (args[i].isNull()) {
                            console.log(`[偏移 0x${this.currentOffset.toString(16)}] args:`, args)
                            continue;
                        }
                        const str = args[i].readCString();
                        if (str === null) {
                            continue;
                        }
                        console.log(`[偏移 0x${this.currentOffset.toString(16)}] Arg ${i}: "${str}"`);
                    } catch (e) {
                        continue;
                    }
                }
            },

            onLeave: function(retVal) {
                try {
                    if (!retVal.isNull()) {
                        const retStr = retVal.readCString();
                        console.log(`[偏移 0x${this.currentOffset.toString(16)}] 返回值: ${retStr}`)
                    }
                } catch (e) {}
            }
        });
    });

    console.log(`[*] 成功 Hook ${targetFuncAddrs.length} 个函数 from ${soName}`);
}

setTimeout(hookMultipleFunctions, 1000);
// frida -Uf com.wukong.search -l 不能动核心代码.js


