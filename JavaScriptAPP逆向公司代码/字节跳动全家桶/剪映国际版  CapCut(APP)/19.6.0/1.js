const soName = "libmetasec_ml.so";
const targetFuncAddrs = [
    0x14dbf4,
];

// ====================== 在这里填入你自己的URL ======================
const YOUR_CUSTOM_URL = 'https://commerce-api.faceu.mobi/commerce/v2/subscription/sign_and_pay?iid=555733793379243&device_id=555733793375147&ac=wifi&channel=pc_jianying_android&aid=1775&app_name=videocut&version_code=196001600&version_name=19.6.0&device_platform=android&os=android&ssmix=a&device_type=2206122SC&device_brand=Xiaomi&language=zh&os_api=32&os_version=12&openudid=ca46677b15440f5f&manifest_version_code=196001600&resolution=720*1280&dpi=320&update_version_code=196001600&_rticket=1778746239310&cdid=0e6107e0-834f-4d9e-873e-ddee0238dd23&uuid=ffffffff-dc24-029d-ffff-ffffef05ac4a&effect_sdk_version=21.3.0&first_launch=0';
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
                        // console.log(`[+] 原URL: ${originalPtr.readCString()}`);
                        // 直接覆盖原内存，寄存器/栈完全不变，算法100%正常
                        originalPtr.writeUtf8String(YOUR_CUSTOM_URL);
                        // console.log(`[+] 已替换为: ${originalPtr.readCString()}`);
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

setTimeout(hookMultipleFunctions, 4000);
// frida -Uf com.lemon.lv -l 调用堆栈.js
// frida -Un 剪映 -l 1.js


// frida -Uf com.lemon.lv -l 1.js
// frida -Un 剪映    -l 不能动核心代码.js
// frida -Un 剪映    -l 上一层调用堆栈.js

// 剪映      com.lemon.lv







