Java.perform(function () {
    console.log("[*] Frida script started: Hooking GroupMatchInterceptor...");

    // 1. 定义类名字符串
    var TargetInterceptorClass = "cn.soulapp.android.component.group.interceptor.a$a";
    var BeanClassString = "cn.soulapp.android.chatroom.bean.MatchGroupResult";

    try {
        // 2. 获取类的引用
        var InterceptorCallback = Java.use(TargetInterceptorClass);
        var MatchGroupResult = Java.use(BeanClassString);
        var IntegerClass = Java.use("java.lang.Integer");

        // 3. Hook onNext 方法
        // 【关键修改】：这里必须使用 'java.lang.Object'，因为泛型被擦除了
        InterceptorCallback.onNext.overload('java.lang.Object').implementation = function (obj) {
            console.log("--------------------------------------------------");
            console.log("[+] Intercepted onNext(Object) callback!");

            if (obj != null) {
                // 【关键步骤】：将 Object 强转为 MatchGroupResult 类型
                // 这样我们才能安全地调用 getCode/setCode 等方法
                var resultObj = Java.cast(obj, MatchGroupResult);

                try {
                    // 1. 打印修改前的值
                    var oldCode = resultObj.getCode();
                    console.log("[*] Original Code: " + oldCode);

                    // 2. 核心逻辑：强制修改 Code 为 200
                    console.log("[*] Attempting to set Code to 200...");
                    
                    // 尝试调用 setCode
                    if (resultObj.setCode) {
                        // 这里的 200 是 JS 数字，Frida 会自动处理，
                        // 如果报错，可以尝试 IntegerClass.valueOf(200)
                        resultObj.setCode(200);
                        console.log("[+] setCode(200) called successfully.");
                    } else {
                        // 如果没有 setCode 方法，使用反射修改字段
                        console.log("[!] setCode method not found, trying reflection...");
                        var field = resultObj.class.getDeclaredField("code"); // 注意：混淆后可能不是 "code"
                        field.setAccessible(true);
                        field.set(resultObj, IntegerClass.valueOf(200));
                        console.log("[+] Field 'code' modified via reflection.");
                    }

                    // [可选] 为了保险起见，将 Success 也设为 true
                    // 根据代码逻辑：v.e(matchGroupResult.getSuccess(), Boolean.TRUE)
                    // 如果有 setSuccess 方法建议打开下面注释
                    /*
                    if (resultObj.setSuccess) {
                         resultObj.setSuccess(true); 
                         console.log("[+] Success set to true");
                    }
                    */

                    // 3. 验证修改
                    console.log("[*] New Code: " + resultObj.getCode());

                } catch (innerErr) {
                    console.error("[-] Error during modification logic: " + innerErr);
                }
            } else {
                console.log("[!] Received null object in onNext");
            }

            // 4. 执行原始方法，传入修改后的对象
            this.onNext(obj);
        };

    } catch (e) {
        console.error("[!] Error in Hooking Script: " + e);
    }
});