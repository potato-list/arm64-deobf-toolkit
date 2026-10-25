const soName = "libjdbitmapkit.so";

Java.perform(function () {
    console.log("[+] Java Perform 已启动");

    const BitmapkitUtils = Java.use("com.jingdong.common.utils.BitmapkitUtils");

    BitmapkitUtils.getSignFromJni.implementation = function (ctx, funcId, body, uuid, client, cv) {
        console.log(`  body      : ${body}`);
        console.log(`  uuid      : ${uuid}`);
        console.log(`  client    : ${client}`);
        console.log(`  clientVer : ${cv}`);

        const result = this.getSignFromJni(ctx, funcId, body, uuid, client, cv);
        console.log(`  【最终返回】: ${result}`);
        return result;
    };
});

function hookNativeCore() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.log("[!] " + soName + " 未找到");
        return;
    }

    console.log(`[+] ${soName} Base: ${module.base}`);

    // ==================== 请在这里填入真实偏移 ====================
    const mainOffset    = 0x9a1a0;   // sub_5514 主函数偏移（必改）
    const encryptOffset = 0x52C4;    // sub_52C4 加密函数偏移（必改）
    const hashOffset    = 0x25D0;    // sub_25D0 Hash函数偏移（必改）
    // ============================================================

    // 主函数 Hook
    Interceptor.attach(module.base.add(mainOffset), {
        onEnter(args) {
            console.log("\n=== [sub_5514] 主函数 Enter ===");
            try { console.log("functionId:", args[2].readCString()); } catch(e){}
            try { console.log("body      :", args[3].readCString()?.substring(0, 200)); } catch(e){}
        }
    });

    // 核心加密函数 Hook
    Interceptor.attach(module.base.add(encryptOffset), {
        onEnter(args) {
            const mode1 = args[3].toInt32();
            const mode2 = args[4].toInt32();
            const len = args[2].toInt32();

            console.log(`\n=== [sub_52C4] 核心加密 ===  mode1=${mode1}  mode2=${mode2}  len=${len}`);

            try {
                const plain = args[1].readByteArray(Math.min(len, 512));
                if (plain) {
                    console.log("明文预览:", hexdump(plain, { length: Math.min(plain.byteLength, 128) }));
                }
            } catch (e) {}
        }
    });

    // Hash 函数 Hook
    Interceptor.attach(module.base.add(hashOffset), {
        onLeave(retval) {
            try {
                const hashBytes = retval.readByteArray(32);
                if (hashBytes) {
                    let hex = '';
                    for (let b of new Uint8Array(hashBytes)) {
                        hex += b.toString(16).padStart(2, '0');
                    }
                    console.log(`【最终 Hash (sign 来源)】 ${hex}`);
                }
            } catch (e) {}
        }
    });

    console.log("[*] Native Hook 安装完成！请修改上面三个偏移量");
}

// 启动 Hook
setTimeout(hookNativeCore, 2000);

// frida -Uf com.jingdong.app.mall -l so层还原.js
// frida -Uf com.jingdong.app.mall -l test.js
// frida -Un 京东 -l test.js


