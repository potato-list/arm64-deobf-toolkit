Java.perform(function() {
    console.log("[*] 开始分析 SignUtil.getSign0 所在的 so...");

    // Step 1: Hook getSign0 获取返回值（可选）
    var SignUtil = Java.use("com.anjuke.mobile.sign.SignUtil");
    SignUtil.getSign0.implementation = function(str, str2, map, str3, i) {
        console.log("\n[+] getSign0 被调用:");
        console.log("  path: " + str);
        console.log("  md5: " + str2);
        console.log("  uuid: " + str3);
        console.log("  body_len: " + i);

        // 尝试打印 map 内容（改进版）
        try {
            var Map = Java.use('java.util.Map');
            var mapCast = Java.cast(map, Map);
            var keys = mapCast.keySet().toArray();
            console.log("  map params:");
            for (var k = 0; k < keys.length; k++) {
                var key = keys[k].toString();
                var valBytes = mapCast.get(keys[k]);
                if (valBytes && valBytes.length > 0) {
                    var StringCls = Java.use('java.lang.String');
                    console.log("    " + key + " = " );
                } else {
                    console.log("    " + key + " = (empty)");
                }
            }
        } catch (e) {
            console.log("  [!] 解析 map 失败: " + e.message);
        }

        var result = this.getSign0(str, str2, map, str3, i);
        console.log("  => sign: " + result);
        return result;
    };

    // Step 2: 获取当前进程加载的所有 so 模块
    console.log("\n[*] 正在扫描已加载的 native 库...");
    var modules = Process.enumerateModules();
    var candidateSo = [];

    modules.forEach(function(mod) {
        if (mod.name.endsWith('.so') && 
            (mod.name.includes('sign') || mod.name.includes('security') || mod.name.includes('native') || mod.name.includes('libtool'))) {
            candidateSo.push(mod);
        }
    });

    if (candidateSo.length === 0) {
        // 如果没找到关键词，列出所有 so
        console.log("[*] 未发现明显相关的 so，列出所有 .so:");
        modules.forEach(function(mod) {
            if (mod.name.endsWith('.so')) {
                console.log("  - " + mod.name + " @ " + mod.base);
            }
        });
    } else {
        console.log("[*] 可能相关的 so 列表:");
        candidateSo.forEach(function(mod) {
            console.log("  - " + mod.name + " @ " + mod.base);
        });
    }

    // Step 3: 尝试在内存中搜索 JNI 函数符号（高级）
    console.log("\n[*] 尝试在内存中搜索 Java_com_anjuke_mobile_sign_SignUtil_getSign0 ...");
    var targetSymbol = "Java_com_anjuke_mobile_sign_SignUtil_getSign0";
    var foundIn = [];

    modules.forEach(function(mod) {
        if (!mod.name.endsWith('.so')) return;
        try {
            var symbols = mod.enumerateSymbols();
            for (var i = 0; i < symbols.length; i++) {
                if (symbols[i].name === targetSymbol) {
                    foundIn.push(mod.name);
                    console.log("[+] FOUND! " + targetSymbol + " in " + mod.name);
                    break;
                }
            }
        } catch (e) {
            // 忽略无法读取符号表的 so
        }
    });

    if (foundIn.length === 0) {
        console.log("[-] 未在符号表中找到目标函数。可能被 strip 或动态注册。");
        console.log("    建议：检查 lib/ 目录下 so 文件，用 readelf 静态分析。");
    }

    console.log("\n[+] 分析完成。请根据上述信息定位 so 文件。");
});



// frida -Uf com.anjuke.android.app -l java还原.js
