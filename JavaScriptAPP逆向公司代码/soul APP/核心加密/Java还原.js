Java.perform(function () {
    // 1. 定位目标类
    var className = "cn.soulapp.android.soulpower.SoulPowerful";
    var SoulPowerful = Java.use(className);

    // 2. 定位目标方法 h
    // 签名: public static native String h(Context context, int i11, String str, String str2);
    // 需要使用 overload 指明参数类型，因为 Java 支持重载
    var targetMethod = SoulPowerful.h.overload(
        'android.content.Context', 
        'int', 
        'java.lang.String', 
        'java.lang.String'
    );

    // 3. 实现 Hook 逻辑
    targetMethod.implementation = function (context, i11, str1, str2) {
        console.log("========================================");
        console.log("[+] 发现调用: SoulPowerful.h()");
        
        // 打印入参
        // context 通常打印出来是对象哈希，如果需要包名可以 context.getPackageName()
        console.log("    [-] 参数1 (Context): " + context); 
        console.log("    [-] 参数2 (int):     " + i11);
        console.log("    [-] 参数3 (String):  " + str1);
        console.log("    [-] 参数4 (String):  " + str2);

        // 4. 执行原始方法（调用 Native 层）
        var result = this.h(context, i11, str1, str2);

        // 打印返回值
        console.log("    [-] 返回值 (String): " + result);
        console.log("========================================");

        // 5. 返回结果给 App
        return result;
    };
});
// frida -Uf cn.soulapp.android -l Java还原.js
// frida -Un soul -l Java还原.js
