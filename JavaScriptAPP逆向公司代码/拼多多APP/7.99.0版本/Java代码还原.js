Java.perform(function () {
    console.log("=====================================");
    console.log("  拼多多 SecureNative 全量 native Hook");
    console.log("=====================================\n");

    var SecureNative = Java.use("com.xunmeng.pinduoduo.secure.SecureNative");

    // 自动 Hook 所有 native 方法
    var allMethods = SecureNative.class.getDeclaredMethods();
    var count = 0;

    for (var i = 0; i < allMethods.length; i++) {
        var method = allMethods[i];
        var methodName = method.getName();

        // 只处理 native 方法
        if (method.toString().indexOf("native") !== -1) {
            hookMethod(SecureNative, methodName);
            count++;
        }
    }

    console.log("[+] 成功 Hook  native 方法数量：" + count);
    console.log("[+] 等待 APP 调用加密方法...\n\n");

    // 通用 Hook 逻辑
    function hookMethod(cls, methodName) {
        try {
            cls[methodName].implementation = function () {
                console.log("\n\n[🔴 触发 native 方法] => " + methodName);
                console.log("==================================================");

                // 打印所有入参
                console.log("[📥 入参列表]");
                for (var j = 0; j < arguments.length; j++) {
                    console.log("  参数 " + (j + 1) + "：" + arguments[j]);
                }

                // 执行原方法
                var result = this[methodName].apply(this, arguments);

                // 打印返回值（加密结果）
                console.log("\n[✅ 返回结果]");
                console.log("  " + result);

                return result;
            };
        } catch (e) {
            // console.log("[-] Hook 失败：" + methodName);
        }
    }
});