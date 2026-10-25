// frida_hook_keyinfo_so.js
// 1. Hook Java层（确认调用）
Java.perform(function() {
    const KeyInfo = Java.use("com.vip.vcsp.KeyInfo");
    KeyInfo.gsNav.implementation = function(context, map, str, z10) {
        console.log("\n[Java层] 调用gsNav，准备进入so层");
        // 打印Map的具体内容（修复之前只显示类型的问题）
        if (map != null) {
            console.log("[Java层] Map具体内容:");
            const entrySet = map.entrySet();
            const iterator = entrySet.iterator();
            while (iterator.hasNext()) {
                const entry = iterator.next();
                console.log(`  ${entry.getKey()}: ${entry.getValue()}`);
            }
        }
        const result = this.gsNav(context, map, str, z10);
        console.log(`[Java层] so返回结果: ${result}`);
        return result;
    };
});

// 2. Hook so层（native实现）
Process.enumerateModules().forEach(function(module) {
    // 找到加载的libkeyinfo.so
    if (module.name.indexOf("keyinfo") !== -1) {
        console.log(`\n[+] 找到so库: ${module.name}, 基地址: ${module.base}`);
        
        // 方式1：按函数名Hook（如果符号未混淆）
        try {
            const gsNavPtr = Module.findExportByName(module.name, "Java_com_vip_vcsp_KeyInfo_gsNav");
            if (gsNavPtr) {
                console.log(`[+] 找到gsNav的so函数地址: ${gsNavPtr}`);
                Interceptor.attach(gsNavPtr, {
                    onEnter: function(args) {
                        console.log("\n[SO层] 进入gsNav函数");
                        // args[0] = JNIEnv*, args[1] = jclass, args[2] = Context, args[3] = Map, args[4] = String, args[5] = boolean
                        console.log(`[SO层] 参数1 (JNIEnv): ${args[0]}`);
                        console.log(`[SO层] 参数2 (jclass): ${args[1]}`);
                        console.log(`[SO层] 参数3 (Context): ${args[2]}`);
                        console.log(`[SO层] 参数4 (Map): ${args[3]}`);
                        console.log(`[SO层] 参数5 (String): ${args[4]}`);
                        console.log(`[SO层] 参数6 (boolean): ${args[5]}`);
                    },
                    onLeave: function(retval) {
                        // 转换返回值（jstring）为字符串
                        const result = Java.vm.getEnv().getStringUtfChars(retval, null).readCString();
                        console.log(`[SO层] 函数返回值: ${result}`);
                        // 可以修改返回值：
                        // const newResult = Java.vm.getEnv().newStringUtf("Modified from SO层");
                        // retval.replace(newResult);
                    }
                });
            } else {
                console.log("[-] 未找到gsNav的导出符号（可能被混淆/剥离）");
            }
        } catch (e) {
            console.log(`[-] Hook so函数失败: ${e}`);
        }
        
        // 方式2：如果符号被剥离，需要按偏移Hook（示例）
        // const offset = 0x1234; // 替换为实际偏移
        // const targetPtr = module.base.add(offset);
        // Interceptor.attach(targetPtr, { ... });
    }
});

// frida -Uf com.achievo.vipshop -l Java还原.js



